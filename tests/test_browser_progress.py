from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from exceptions import IntegrationError
from schemas import RunContext, ScenarioCase
from tools.opencode_browser import OpenCodeBrowser

class BrowserProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tools = Mock()
        self.a = OpenCodeBrowser(SimpleNamespace(), tools=self.tools)
        self.a.phase = 'execution'
        self.a.case = ScenarioCase('case#1', 'case', 'test', '', 'click', '1. first\n2. second')
        self.a.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', Path(self.tmp.name))
        self.a.budget = replace(self.a.budget, timeout=100)
        self.a.preparation = {'status': 'READY'}
        self.a.checks, self.a.data = {}, {}
        self.cli = patch.object(self.a, '_cli', return_value={'output': 'unchanged', 'truncated': False}).start()
        self.addCleanup(patch.stopall)

    def observe(self, *args):
        return self.a._dispatch('browser_cli', {'args': list(args or ('snapshot', '-c'))})

    def test_real_rounds_warn_at_28_and_35_without_counting_tool_calls(self):
        self.a.budget = replace(self.a.budget, max_turns=40)
        for _ in range(27): self.a._on_worker_event({'type': 'step_start'})
        for i in range(4):
            self.assertNotIn('host_hint', self.observe('get', 'attr', '@' + str(i), 'class'))
        self.a._on_worker_event({'type': 'step_start'})
        hint = self.observe('get', 'attr', '@next', 'class')['host_hint']
        self.assertIn('28', hint)
        self.assertIn('12', hint)
        self.assertIn('record_check', hint)
        self.assertNotIn('本阶段已用', self.observe('get', 'attr', '@another', 'class').get('host_hint', ''))
        for _ in range(7): self.a._on_worker_event({'type': 'step_start'})
        self.assertIn('35', self.observe('get', 'attr', '@last', 'class')['host_hint'])

    def test_all_actions_warn_once_at_six_and_ten_calls_without_recorded_progress(self):
        for i in range(12):
            self.cli.return_value = {'output': 'different ' + str(i)}
            result = self.observe(('click', 'press', 'get', 'snapshot')[i % 4], '@' + str(i))
            if i + 1 in (6, 10):
                self.assertIn(str(i + 1), result['host_hint'])
                self.assertIn('强提醒' if i + 1 == 6 else '最后提醒', result['host_hint'])
                self.assertIn('record_check', result['host_hint'])
            else:
                self.assertNotIn('host_hint', result)
        self.assertEqual(self.a.checks, {})

    def test_session_and_secret_tools_count_without_resetting_progress(self):
        for _ in range(4): self.observe('click', '@button')
        self.tools.set_session.return_value = {'authenticated': True}
        self.a._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
        self.tools.fill_identity_secret.return_value = {'filled': True}
        result = self.a._dispatch('fill_identity_secret', {'selector': '@password', 'user_id': '71', 'field': 'password'})
        self.assertIn('6', result['host_hint'])

    def test_failed_record_and_rejected_calls_count_without_resetting_progress(self):
        for _ in range(5): self.observe('click', '@button')
        with patch.object(self.a, '_capture', side_effect=RuntimeError('capture failed')):
            with self.assertRaisesRegex(RuntimeError, '强提醒'):
                self.a._dispatch('record_check', {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'})
        self.assertEqual(self.a.checks, {})
        self.cli.side_effect = ValueError('rejected')
        for _ in range(3):
            with self.assertRaises(ValueError): self.observe('click', '@button')
        with self.assertRaisesRegex(ValueError, '最后提醒'):
            self.observe('click', '@button')

    def test_rejected_tools_receive_real_round_budget_hint(self):
        for _ in range(28): self.a._on_worker_event({'type': 'step_start'})
        self.cli.side_effect = ValueError('unsupported command')
        with self.assertRaisesRegex(ValueError, 'record_check'):
            self.observe('click', '--at', '700,700')

    def test_failed_evidence_capture_receives_budget_hint_without_recording_a_check(self):
        for _ in range(28): self.a._on_worker_event({'type': 'step_start'})
        with patch.object(self.a, '_capture', side_effect=RuntimeError('screenshot unavailable')):
            with self.assertRaisesRegex(RuntimeError, 'record_check'):
                self.a._dispatch('record_check', {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'})
        self.assertEqual(self.a.checks, {})

    def test_unexpected_tool_error_gets_hint_without_exposing_private_details(self):
        for _ in range(28): self.a._on_worker_event({'type': 'step_start'})
        self.cli.side_effect = OSError('private-host-detail')
        with self.assertRaises(RuntimeError) as caught:
            self.observe('snapshot')
        self.assertIn('record_check', str(caught.exception))
        self.assertNotIn('private-host-detail', str(caught.exception))

    def test_download_timeout_keeps_action_warning_with_round_or_time_hint(self):
        import time
        from tools.browser_download import capture_download, download_directory
        browser = self.tools.browser
        browser.download_directory = download_directory(self.a.context.evidence_dir)
        browser.command_timeout, browser.deadline = .01, None
        self.cli.side_effect = lambda args: capture_download(
            browser, args[1], self.a.context.evidence_dir, self.a.budget.snapshot_chars)
        for hint in ('round', 'time'):
            with self.subTest(hint=hint):
                self.a._phase_turns = 28 if hint == 'round' else 0
                self.a._turn_notices.clear()
                self.a._phase_deadline = time.monotonic() + 1 if hint == 'time' else None
                browser.command.reset_mock()
                with self.assertRaises(RuntimeError) as caught:
                    self.observe('download', '@export')
                self.assertIn('触发动作已执行', str(caught.exception))
                self.assertIn('record_check', str(caught.exception))
                browser.command.assert_called_once_with('click', '@export')

    def test_expired_download_budget_keeps_reason_and_does_not_click_with_hint(self):
        from tools.browser_download import capture_download, download_directory
        browser = self.tools.browser
        browser.download_directory = download_directory(self.a.context.evidence_dir)
        browser.command_timeout, browser.deadline = 1, 0
        self.a._phase_turns = 28
        self.cli.side_effect = lambda args: capture_download(
            browser, args[1], self.a.context.evidence_dir, self.a.budget.snapshot_chars)
        with self.assertRaises(RuntimeError) as caught:
            self.observe('download', '@export')
        self.assertIn('下载时间预算已耗尽', str(caught.exception))
        self.assertNotIn('触发动作已执行', str(caught.exception))
        self.assertIn('record_check', str(caught.exception))
        browser.command.assert_not_called()

    def test_rejected_session_change_counts_and_delivers_last_hint_on_error(self):
        for i in range(9): self.observe('get', 'count', '@' + str(i))
        self.tools.set_session.side_effect = ValueError('identity rejected')
        with self.assertRaisesRegex(ValueError, '最后提醒'):
            self.a._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
        self.assertNotIn('host_hint', self.observe('get', 'count', '@last'))

    def test_recorded_evidence_resets_stagnation_and_all_checks_stop_budget_hints(self):
        for i in range(9): self.observe('get', 'html', '@' + str(i))
        with patch.object(self.a, '_capture', return_value=(
                {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'}, [])):
            self.a._dispatch('record_check', {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'})
        for _ in range(5): self.assertNotIn('host_hint', self.observe('get', 'html', '@new'))
        self.assertIn('6', self.observe('get', 'html', '@new')['host_hint'])
        for _ in range(35): self.a._on_worker_event({'type': 'step_start'})
        self.a.checks = {1: {}, 2: {}}
        self.assertNotIn('host_hint', self.observe('get', 'html', '@done'))

    def test_time_hint_is_throttled_and_stops_after_all_checks(self):
        self.a._phase_deadline = 100.0
        with patch('tools.opencode_browser.time.monotonic', return_value=81.0):
            hint = self.observe()['host_hint']
            self.assertIn('19', hint)
            self.assertIn('record_check', hint)
            self.assertNotIn('轮', hint)
            self.assertNotIn('host_hint', self.observe('get', 'text', '@e2'))
        self.a.checks = {1: {}, 2: {}}
        with patch('tools.opencode_browser.time.monotonic', return_value=90.0):
            self.assertNotIn('host_hint', self.observe('get', 'text', '@e3'))

    def test_preparation_time_hint_names_the_correct_recording_tool(self):
        self.a.phase, self.a.preparation, self.a._phase_deadline = 'preparation', None, 100.0
        with patch('tools.opencode_browser.time.monotonic', return_value=81.0):
            hint = self.observe()['host_hint']
        self.assertIn('record_preparation', hint)
        self.assertNotIn('record_check', hint)

    def test_each_phase_resets_progress(self):
        for i in range(10): self.observe('get', 'html', '@' + str(i))
        for _ in range(28): self.a._on_worker_event({'type': 'step_start'})
        self.a.directory = Path(self.tmp.name)
        self.a.provenance = {'core_guide_sha256': 'previous-core', 'model_guide_sha256': 'previous-model'}
        self.a.events = []
        self.a.preparation = None
        self.a.tools.browser = SimpleNamespace()
        def run(prompt, directory):
            self.assertNotIn('host_hint', self.observe())
            self.assertNotIn('core_guide_sha256', self.a.provenance)
            self.assertNotIn('model_guide_sha256', self.a.provenance)
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        bridge = Mock()
        bridge.close.return_value = True
        with patch('tools.opencode_browser.OpenCodeToolBridge', return_value=bridge), \
                patch.object(self.a, '_run', side_effect=run):
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                self.a._run_phase('preparation', 'test')
