import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from schemas import BrowserResult, RunContext, ScenarioCase
from tools.testerarmy_browser import TesterArmyBrowser


class DirectBrowserTests(unittest.TestCase):
    def test_closing_direct_run_never_copies_or_restores_database(self):
        import tools.testerarmy_browser as module
        env = Mock()
        env.ensure.return_value = {'app': {'baseUrl': 'http://127.0.0.1:1337',
                                           'username': 'test-user', 'password': 'test-pass'}}
        browser = TesterArmyBrowser(env, headed=True)
        process = Mock()
        process.wait.return_value = 0
        process.poll.return_value = 0
        model = SimpleNamespace(api_key='test-model-key', base_url='https://model.invalid', model='test')
        with TemporaryDirectory() as tmp:
            context = RunContext('direct-run', 'case#1', Path(tmp), 'source')
            case = ScenarioCase('case#1', 'case', 'sample', 'ready', '1. click', '1. visible')
            with patch.object(browser, '_runtime', return_value=(Path(tmp), Path(tmp)/'cli.js', 'node', model)), \
                 patch.object(module, 'OriginProxy'), \
                 patch.object(module.subprocess, 'Popen', return_value=process) as spawn, \
                 patch.object(module, 'result_from_run', return_value=BrowserResult('FAIL', 'test')):
                browser.execute(case, context)
            self.assertEqual(spawn.call_args.kwargs['env']['TESTERARMY_HEADED'], '1')
            env.resources.acquire.assert_called_once_with(context)
            env.capture_browser_state.assert_not_called()
            env.restore_browser_state.assert_not_called()
            cleanup = json.loads((Path(tmp)/'browser-cleanup.json').read_text())
            self.assertEqual(cleanup['data_rollback'], 'NOT_PERFORMED_DIRECT_MODE')
            self.assertEqual(cleanup['cleanup_scope'], 'browser_process_and_proxy')



class HeadedBrowserTests(unittest.TestCase):
    def test_cli_can_enable_visible_windows_and_defaults_to_headless(self):
        from cli import parse_options
        scenario = Path(__file__).resolve().parents[1] / 'data/scenarios/admin/fc-admin-users-filter.md'
        for flags, expected in (([], False), (['--headed'], True), (['--head'], True)):
            with self.subTest(flags=flags):
                self.assertEqual(parse_options([str(scenario), *flags]).headed, expected)

    def test_agent_browser_launch_receives_headed_flag(self):
        from tools.browser_evidence import AgentBrowserEvidence
        for headed in (False, True):
            with self.subTest(headed=headed), patch('tools.browser_evidence.shutil.which', return_value='agent-browser'), \
                 patch('tools.browser_evidence.BrowserProcessTree.run', return_value=SimpleNamespace(returncode=0)) as run:
                browser = AgentBrowserEvidence({}, headed=headed)
                browser._command('open', 'about:blank')
                self.assertEqual('--headed' in run.call_args.args[0], headed)

    def test_pipeline_forwards_headed_to_both_backends(self):
        from runtime.assembly import build_pipeline
        options = SimpleNamespace(runtime=None, headed=True, debug=False)
        with patch('runtime.assembly.ScenarioEvaluator'), patch('tools.model_client.ModelClient'):
            options.browser_backend = 'agent-browser'
            self.assertTrue(build_pipeline(options).browser.tools.headed)
            options.browser_backend = 'testerarmy'
            self.assertTrue(build_pipeline(options).browser.headed)


class BrowserStartupFailureTests(unittest.TestCase):
    def browser(self):
        from tools.browser_evidence import AgentBrowserEvidence
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'):
            return AgentBrowserEvidence({'app': {'baseUrl': 'http://127.0.0.1:1337',
                                                 'username': 'private-user', 'password': 'private-password'}})

    def test_failed_auth_command_keeps_safe_operation_and_exit_code_without_debug(self):
        from exceptions import IntegrationError
        browser = self.browser()
        with patch('tools.browser_evidence.BrowserProcessTree.run', return_value=SimpleNamespace(returncode=7)):
            with self.assertRaises(IntegrationError) as caught:
                browser.command('auth', 'login', 'private-profile')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_FAILED')
        self.assertIn('auth.login', str(caught.exception))
        self.assertIn('7', str(caught.exception))
        self.assertNotIn('private-profile', str(caught.exception))
        self.assertNotIn('private-user', str(caught.exception))
        self.assertNotIn('private-password', str(caught.exception))

    def test_auth_timeout_does_not_expose_command_or_stdin(self):
        import subprocess
        from exceptions import IntegrationError
        browser = self.browser()
        timeout = subprocess.TimeoutExpired(['auth', 'save', 'private-user', 'private-password'], 1)
        with patch('tools.browser_evidence.BrowserProcessTree.run', side_effect=timeout):
            with self.assertRaises(IntegrationError) as caught:
                browser.command('auth', 'save', 'private-profile', stdin='private-password')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_TIMEOUT')
        self.assertIn('auth.save', str(caught.exception))
        self.assertNotIn('private-', str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)

    def test_expired_budget_is_timeout_and_does_not_launch_a_command(self):
        import time
        from exceptions import IntegrationError
        browser = self.browser()
        browser.deadline = time.monotonic() - 1
        with patch('tools.browser_evidence.BrowserProcessTree.run') as run:
            with self.assertRaises(IntegrationError) as caught:
                browser.command('snapshot')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_TIMEOUT')
        run.assert_not_called()

    def test_vault_cleanup_failure_does_not_replace_original_login_failure(self):
        browser = self.browser()
        browser.started = True
        original = RuntimeError('original login failure')
        cleanup = RuntimeError('vault cleanup failure')
        browser.command = Mock(side_effect=[None, original, cleanup])
        with self.assertRaisesRegex(RuntimeError, 'original login failure'):
            browser.login()
        self.assertEqual(browser.command.call_args.args[:2], ('auth', 'delete'))

    def test_vault_cleanup_failure_after_success_still_fails(self):
        browser = self.browser()
        browser.started = True
        browser.command = Mock(side_effect=[None, None, None, RuntimeError('vault cleanup failure')])
        with self.assertRaisesRegex(RuntimeError, 'vault cleanup failure'):
            browser.login()

    def test_workflow_report_retains_startup_failure_without_debug(self):
        from schemas import Assessment, Decision
        from workflow.runner import GraphOrchestrator
        assessor = Mock()
        assessor.assess.return_value = Assessment(Decision.YES, Decision.NO, 'startup probe', '')
        driver = Mock()
        driver.supports.return_value = True
        driver.stop.return_value = True
        browser = self.browser()
        driver.execute.side_effect = lambda *args, **kwargs: browser.command('auth', 'login', 'private-profile')
        with TemporaryDirectory() as tmp, \
                patch('tools.browser_evidence.BrowserProcessTree.run', return_value=SimpleNamespace(returncode=7)):
            source = Path(tmp) / 'case.md'
            source.write_text('# Test\n功能点编码: startup\n## 用例列表\n### case\n步骤:\n1. read\n预期:\n1. visible\n', encoding='utf-8')
            output = Path(tmp) / 'evidence'
            state = GraphOrchestrator(assessor, None, driver, debug=False).run(source, 1, output)
            self.assertEqual(state['final_result']['status'], 'FAIL')
            issue = next(item for item in state['issues'] if item['stage'] == 'TEST')
            self.assertEqual(issue['code'], 'BROWSER_COMMAND_FAILED')
            self.assertIn('auth.login', issue['message'])
            self.assertIn('7', issue['message'])
            self.assertNotIn('private-profile', issue['message'])
            self.assertFalse((output / 'debug-trace.jsonl').exists())


if __name__ == '__main__':
    unittest.main()
