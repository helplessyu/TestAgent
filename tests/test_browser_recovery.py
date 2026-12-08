import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from exceptions import IntegrationError
from tools.browser_evidence import AgentBrowserEvidence, BrowserCommandError
from tools.opencode_process import OpenCodeProcess


class BrowserRecoveryTests(TestCase):
    def browser(self):
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'):
            browser = AgentBrowserEvidence({})
        browser.started = True
        browser.processes = Mock()
        return browser

    def test_close_timeout_uses_owned_force_stop_before_reporting_stopped(self):
        browser = self.browser()
        browser.command = Mock(side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT'))
        browser.close()
        self.assertFalse(browser.started)
        browser.processes.stop.assert_called_once()

    def test_unverified_force_stop_keeps_browser_marked_started(self):
        browser = self.browser()
        browser.command = Mock(side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT'))
        browser.processes.stop.side_effect = RuntimeError('not stopped')
        with self.assertRaises(RuntimeError):
            browser.close()
        self.assertTrue(browser.started)

    def test_recovered_session_cannot_use_a_new_cli_job_as_shutdown_proof(self):
        browser = self.browser()
        browser.session = 'previous-process-session'
        browser.command = Mock(side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT'))
        browser.processes.stop.return_value = True
        with self.assertRaises(IntegrationError) as caught:
            browser.close()
        self.assertEqual(caught.exception.code, 'BROWSER_STOP_NOT_CONFIRMED')
        self.assertTrue(browser.started)

    def test_failed_close_without_owned_job_cannot_report_stopped(self):
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'):
            browser = AgentBrowserEvidence({})
        browser.started = True
        browser.command = Mock(side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT'))
        with self.assertRaises(IntegrationError) as caught:
            browser.close()
        self.assertEqual(caught.exception.code, 'BROWSER_STOP_NOT_CONFIRMED')
        self.assertTrue(browser.started)

    def test_recovered_session_accepts_a_successful_graceful_close(self):
        browser = self.browser()
        browser.session = 'previous-process-session'
        browser.command = Mock(return_value='Browser closed')
        browser.processes.stop.return_value = False
        browser.close()
        self.assertFalse(browser.started)

    def test_fatal_browser_callback_signals_stage_cancellation(self):
        from tools.opencode_browser import OpenCodeBrowser
        adapter = OpenCodeBrowser(Mock())
        with patch.object(adapter, '_dispatch_tool', side_effect=IntegrationError(
                'agent-browser', 'BROWSER_SESSION_ABORTED', cause='INITIALIZATION_FAILED')):
            with self.assertRaises(IntegrationError):
                adapter._dispatch('browser_session', {'mode': 'anonymous'})
        self.assertTrue(adapter._abort_event.is_set())
        self.assertEqual(adapter._abort_cause, 'INITIALIZATION_FAILED')

    def test_fatal_planning_browser_callback_signals_stage_cancellation(self):
        from tools.opencode_sql import OpenCodeSQLGenerator
        with tempfile.TemporaryDirectory() as directory:
            generator = OpenCodeSQLGenerator(environment=Mock())
            generator.probe = SimpleNamespace(unsettled=False)
            generator.browser_enabled, generator.deadline, generator.tool_calls = True, time.monotonic() + 30, 0
            generator.planning_context = SimpleNamespace(run_id='run', case_id='case', evidence_dir=Path(directory))
            generator.browser_probe = Mock(directory=directory)
            generator.browser_probe.run.side_effect = IntegrationError(
                'agent-browser', 'BROWSER_SESSION_ABORTED', cause='HOST_LOGIN_FAILED')
            with self.assertRaises(IntegrationError):
                generator._dispatch('browser_cli', {'args': ['open', '/login']})
            self.assertTrue(generator._abort_event.is_set())
            self.assertEqual(generator._abort_cause, 'HOST_LOGIN_FAILED')

    def test_cancelled_stage_stops_the_process_without_waiting_for_full_budget(self):
        runner = OpenCodeProcess()
        runner.config = SimpleNamespace(timeout=3)
        runner._abort_event = threading.Event()
        runner._abort_cause = 'BROWSER_STOP_NOT_CONFIRMED'
        timer = threading.Timer(.5, runner._abort_event.set)
        self.addCleanup(timer.cancel)
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runner, '_command', return_value=[sys.executable, '-c', 'import time; time.sleep(60)']), \
                patch('tools.opencode_process.prepare_dependencies'):
            started = time.monotonic()
            timer.start()
            with self.assertRaises(IntegrationError) as caught:
                runner._execute('private input', Path(directory), {}, {})
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        self.assertEqual(caught.exception.cause, 'BROWSER_STOP_NOT_CONFIRMED')
        self.assertLess(time.monotonic() - started, 2.5)

    def test_fatal_callback_wins_over_simultaneous_successful_worker_exit(self):
        runner = OpenCodeProcess()
        runner.config = SimpleNamespace(timeout=3)
        runner._abort_event = threading.Event()
        runner._abort_cause = 'INITIALIZATION_FAILED'
        process = Mock(returncode=0)
        process.poll.return_value = 0
        def completed(**kwargs):
            runner._abort_event.set()
            return ('', '')
        process.communicate.side_effect = completed
        with tempfile.TemporaryDirectory() as directory, \
                patch.object(runner, '_command', return_value=['worker']), \
                patch('tools.opencode_process.prepare_dependencies'), \
                patch('tools.opencode_process.subprocess.Popen', return_value=process), \
                patch('tools.opencode_process.create_job', return_value=None), \
                patch.object(runner, '_stop', return_value=('', '')):
            with self.assertRaises(IntegrationError) as caught:
                runner._execute('input', Path(directory), {}, {})
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        self.assertEqual(caught.exception.cause, 'INITIALIZATION_FAILED')


@skipUnless(os.name == 'nt', 'Windows Job Object ownership')
class BrowserProcessOwnershipTests(TestCase):
    def test_stdin_is_closed_when_ownership_setup_fails(self):
        from runtime.process_ownership import BrowserProcessTree
        real_spawn = subprocess.Popen
        captured = []
        def spawn(*args, **kwargs):
            process = real_spawn(*args, **kwargs)
            captured.append(process)
            self.addCleanup(process.stdin.close)
            return process
        for phase in ('create_job', 'resume_process'):
            tree = BrowserProcessTree()
            self.addCleanup(tree.stop)
            with self.subTest(phase=phase), tempfile.TemporaryFile() as output, \
                    patch('runtime.process_ownership.subprocess.Popen', side_effect=spawn), \
                    patch('runtime.process_ownership.' + phase, side_effect=OSError('ownership setup failed')):
                with self.assertRaises(OSError):
                    tree.run([sys.executable, '-c', 'pass'], input=None, stdout=output, stderr=output,
                             encoding='utf-8', timeout=5)
                self.assertIsNotNone(captured[-1].poll())
                self.assertTrue(captured[-1].stdin.closed)

    def test_unowned_job_does_not_confirm_shutdown(self):
        from runtime.process_ownership import BrowserProcessTree
        self.assertFalse(BrowserProcessTree().stop())

    def test_force_stop_includes_detached_children_but_not_another_session(self):
        from runtime.process_ownership import BrowserProcessTree
        first, other = BrowserProcessTree(), BrowserProcessTree()
        self.addCleanup(other.stop)
        self.addCleanup(first.stop)
        script = ('import subprocess,sys; subprocess.Popen([sys.executable,"-c",'
                  '"import time; time.sleep(60)"],creationflags=0x8)')
        with tempfile.TemporaryFile() as output:
            for tree in (first, other):
                tree.run([sys.executable, '-c', script], input=None, stdout=output, stderr=output,
                         encoding='utf-8', timeout=10)
        self.assertGreater(first.active_count(), 0)
        self.assertGreater(other.active_count(), 0)
        first.stop()
        self.assertEqual(first.active_count(), 0)
        self.assertGreater(other.active_count(), 0)

    def test_cli_timeout_retains_ownership_of_its_surviving_children(self):
        from runtime.process_ownership import BrowserProcessTree
        tree = BrowserProcessTree()
        self.addCleanup(tree.stop)
        script = ('import subprocess,sys,time; subprocess.Popen([sys.executable,"-c",'
                  '"import time; time.sleep(60)"]); time.sleep(60)')
        with tempfile.TemporaryFile() as output, self.assertRaises(subprocess.TimeoutExpired):
            tree.run([sys.executable, '-c', script], input=None, stdout=output, stderr=output,
                     encoding='utf-8', timeout=1)
        self.assertGreater(tree.active_count(), 0)
        tree.stop()
        self.assertEqual(tree.active_count(), 0)


@skipUnless(os.name == 'nt' and os.environ.get('E2E_LOCAL_BROWSER') == '1',
            'Opt-in local Chrome initialization and owned force-stop; no database/models')
class LocalBrowserRecoveryTests(TestCase):
    def test_real_chrome_can_be_force_stopped_and_replaced_after_close_timeout(self):
        browser = AgentBrowserEvidence({'app': {'baseUrl': 'http://127.0.0.1:1337'}})
        self.addCleanup(browser.processes.stop)
        browser.start(owner_token='local-test-owner')
        self.assertGreater(browser.processes.active_count(), 0)
        with patch.object(browser, 'command', side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT')):
            browser.close()
        self.assertFalse(browser.started)
        self.assertEqual(browser.processes.active_count(), 0)
        replacement = AgentBrowserEvidence({'app': {'baseUrl': 'http://127.0.0.1:1337'}})
        self.addCleanup(replacement.processes.stop)
        self.addCleanup(replacement.close)
        replacement.start(owner_token='local-test-owner')
        self.assertNotEqual(replacement.session, browser.session)
        self.assertIn('about:blank', replacement.command('get', 'url'))
