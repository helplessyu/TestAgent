import json
from dataclasses import replace
from unittest import TestCase
from unittest.mock import patch

from exceptions import IntegrationError
from tests import test_opencode_browser as browser_tests

events = browser_tests.events


class BrowserPhaseTests(TestCase):
    setUp = browser_tests.NativeBrowserTests.setUp
    ready = browser_tests.NativeBrowserTests.ready
    check = browser_tests.NativeBrowserTests.check

    def test_ready_starts_fresh_task_with_same_browser_and_target_handoff(self):
        calls = []
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            calls.append((prompt, self.tools.browser, self.tools.browser.deadline))
            if len(calls) == 1:
                self.adapter.data = {'resources': {'card_id': '71'}}
                self.ready()
            else:
                self.assertIn('71', prompt)
                self.assertIn('已登录并确认前置条件', prompt)
                self.check(1)
                self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run), patch.object(self.tools, 'close', wraps=self.tools.close) as close:
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'PASS')
        self.assertEqual(len(calls), 2)
        self.assertIs(calls[0][1], calls[1][1])
        self.assertGreater(calls[1][2], calls[0][2])
        close.assert_called_once_with(self.context)
        for phase in ('preparation', 'execution'):
            directory = self.directory / 'opencode-browser' / phase
            self.assertTrue((directory / 'events.json').is_file())
            saved = json.loads((directory / 'execution.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['max_turns'], self.adapter.budget.max_turns)

    def test_preparation_failure_does_not_launch_execution(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            self.adapter._dispatch('record_preparation', {'status': 'FAIL', 'observed': 'missing prerequisite'})
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run) as runner:
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'FAIL')
        runner.assert_called_once()
        self.assertIn('missing prerequisite', result.observation)

    def test_missing_target_can_fail_without_starting_or_observing_browser(self):
        from unittest.mock import Mock
        self.tools.observe = Mock(side_effect=AssertionError('No page was opened'))
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            self.adapter._dispatch('record_preparation', {'status': 'FAIL', 'observed': 'missing target'})
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'FAIL')
        self.assertFalse(self.tools.browser.started)
        self.tools.observe.assert_not_called()
        record = json.loads((self.directory / 'preparation-failure.json').read_text(encoding='utf-8'))
        self.assertEqual(record['observed'], 'missing target')

    def test_phase_tools_are_enforced_at_ready_boundary(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            if self.adapter.phase == 'preparation':
                with self.assertRaises(ValueError):
                    self.check(1)
                self.ready()
                with self.assertRaises(ValueError):
                    self.adapter._dispatch('browser_cli', {'args': ['click', '@button']})
            else:
                with self.assertRaises(ValueError):
                    self.adapter._dispatch('record_preparation', {'status': 'READY', 'observed': 'again'})
                with self.assertRaises(ValueError):
                    self.adapter._dispatch('prepare_data', {'requirements': 'more'})
                self.check(1)
                self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            self.assertEqual(self.adapter.execute(self.case, self.context).status, 'PASS')

    def test_preparation_timeout_stops_without_second_task(self):
        with patch.object(self.adapter, '_run', side_effect=IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')) as runner:
            with self.assertRaises(IntegrationError):
                self.adapter.execute(self.case, self.context)
        runner.assert_called_once()
        self.assertTrue(self.adapter.stop(self.context))

    def test_missing_preparation_record_does_not_start_execution(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run) as runner:
            result = self.adapter.execute(self.case, self.context)
        runner.assert_called_once()
        self.assertEqual(result.status, 'FAIL')
        self.assertIn('未记录前置', result.observation)

    def test_phase_permissions_and_turn_budgets_are_separate(self):
        self.adapter.bridge = type('Bridge', (), {'url': 'http://localhost/tool', 'token': 'local-test-token'})()
        with patch.object(self.adapter, '_execute', return_value=('', '', 0)) as execute:
            for phase in ('preparation', 'execution'):
                self.adapter.phase = phase
                self.adapter._run('phase prompt', self.directory)
                permission, config = execute.call_args.args[2:4]
                self.assertEqual(config['agent'][self.adapter.agent_name]['steps'], self.adapter.budget.max_turns)
                self.assertEqual(permission['*'], 'deny')
                self.assertEqual(permission['doom_loop'], 'allow')
                self.assertEqual('record_check' in permission, phase == 'execution')
                self.assertNotIn('prepare_data', permission)
                self.assertEqual('record_preparation' in permission, phase == 'preparation')

    def test_execution_limit_keeps_preparation_and_partial_checks_with_separate_usage(self):
        from runtime.metrics import collect_metrics
        self.adapter.budget = replace(self.adapter.budget, max_turns=2)
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            if self.adapter.phase == 'preparation':
                self.ready()
                return events(directory)
            self.check(1)
            stdout, stderr, code = events(directory, answer='Turn limit reached')
            records = [json.loads(line) for line in stdout.splitlines()]
            finish = {**records[-1], 'part': {**records[-1]['part'], 'reason': 'tool-calls'}}
            records[2:2] = [finish, records[0]]
            return '\n'.join(json.dumps(record) for record in records), stderr, code
        with collect_metrics() as metrics, patch.object(self.adapter, '_run', side_effect=run):
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'FAIL')
        self.assertIn('正式执行达到浏览器轮数上限', result.observation)
        self.assertEqual([c['status'] for c in result.checks], ['PASS', 'FAIL'])
        self.assertEqual(metrics.snapshot()['model_usage']['requests'], 3)
        self.assertEqual(metrics.snapshot()['model_usage']['total_tokens'], 360)
        self.assertEqual(self.adapter.preparation['status'], 'READY')
        self.assertTrue(self.adapter.stop(self.context))

    def test_preparation_callback_must_stop_before_handoff(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            self.ready()
            return events(directory)
        bridge = type('Bridge', (), {'close': lambda self: False})()
        with patch('tools.opencode_browser.OpenCodeToolBridge', return_value=bridge), \
             patch.object(self.adapter, '_run', side_effect=run) as runner, \
             patch.object(self.tools, 'close') as close:
            with self.assertRaisesRegex(IntegrationError, 'TOOL_STOP_NOT_CONFIRMED'):
                self.adapter.execute(self.case, self.context)
        runner.assert_called_once()
        close.assert_not_called()
        self.assertFalse(self.adapter.stop(self.context))

    def test_execution_timeout_keeps_both_phase_evidence_and_closes_browser(self):
        def run(prompt, directory):
            if self.adapter.phase == 'preparation':
                self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
                self.ready()
                return events(directory)
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        with patch.object(self.adapter, '_run', side_effect=run) as runner:
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                self.adapter.execute(self.case, self.context)
        self.assertEqual(runner.call_count, 2)
        self.assertTrue(self.adapter.stop(self.context))
        root = self.directory / 'opencode-browser'
        for phase, status in [('preparation', 'READY'), ('execution', 'FAIL')]:
            saved = json.loads((root / phase / 'execution.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['status'], status)

    def test_resource_and_host_login_information_is_preserved_in_handoff(self):
        from unittest.mock import Mock
        state = {'browser_started': True, 'browser_initialized': True, 'host_login_user_id': '71'}
        self.tools.set_session = Mock(return_value=state)
        self.tools.status = Mock(return_value=state)
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            if self.adapter.phase == 'preparation':
                self.adapter._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
                self.adapter.data = {'resources': {'card_id': '81'}}
                self.ready()
            else:
                handoff = json.loads((self.directory / 'opencode-browser/handoff.json').read_text(encoding='utf-8'))
                self.assertEqual(handoff['browser_state'], state)
                self.assertNotIn('authentication', handoff['browser_state'])
                self.assertEqual(handoff['test_data']['resources']['card_id'], '81')
                self.check(1)
                self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            self.assertEqual(self.adapter.execute(self.case, self.context).status, 'PASS')

    def test_handoff_does_not_query_browser_after_preparation_deadline(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            if self.adapter.phase == 'preparation':
                self.ready()
                self.tools.browser.deadline = 0
                command = self.tools.browser.command
                def guarded_command(*args):
                    if self.adapter.phase == 'preparation':
                        raise AssertionError('Preparation budget is exhausted')
                    return command(*args)
                self.tools.browser.command = guarded_command
            else:
                self.assertGreater(self.tools.browser.deadline, 0)
                handoff = json.loads((self.directory / 'opencode-browser/handoff.json').read_text(encoding='utf-8'))
                self.assertEqual(handoff['current_url'], 'http://127.0.0.1:1337/settings/users')
                self.check(1)
                self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            self.assertEqual(self.adapter.execute(self.case, self.context).status, 'PASS')
