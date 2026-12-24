import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from config import OpenCodeConfig
from exceptions import IntegrationError, PlanningOutputError
from schemas import RunContext
from tests.test_opencode_sql import events
from tools.opencode_sql import OpenCodeSQLGenerator, PLANNING_TOOL_CALL_LIMIT


def need_browser(**changes):
    return {'status': 'NEED_BROWSER', 'reason': '结构和样本没有分页阈值',
            'missing_fact': '活动每页条数，决定需要多少条 INSERT',
            'browser_goal': '观察活动分页的实际请求响应', 'inspected_tables': ['action'], **changes}


def reply(plan, directory):
    output = '\n'.join(json.dumps(item) for item in events(plan))
    return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli')
                          .replace('\\', '\\\\')), '', 0


class PlanningEscalationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', Path(self.tmp.name))
        self.generator = OpenCodeSQLGenerator(OpenCodeConfig(timeout=180))

    def test_first_stage_has_no_browser_files_or_dispatch(self):
        def run(prompt, directory):
            self.assertFalse((directory / '.opencode/tools/browser_cli.ts').exists())
            self.assertFalse((directory / '.opencode/skills/agent-browser').exists())
            with self.assertRaisesRegex(IntegrationError, 'BROWSER_NOT_ENABLED'):
                self.generator._dispatch('browser_cli', {'args': ['snapshot']})
            return reply({'status': 'FAIL', 'reason': '没有需要创建的数据'}, directory)
        with patch('tools.opencode_sql.PlanningBrowserProbe') as browser, \
                patch.object(self.generator, '_run', side_effect=run):
            self.generator.prepare('case input', self.context)
        browser.assert_not_called()

    def test_database_stage_allows_doom_loop_without_browser(self):
        with patch.object(self.generator, '_execute', return_value=('', '', 0)) as execute:
            self.generator._run('database stage', Path(self.tmp.name))
        permission = execute.call_args.args[2]
        self.assertEqual(permission['doom_loop'], 'allow')
        self.assertEqual(permission['*'], 'deny')
        self.assertNotIn('browser_cli', permission)

    def test_browser_stage_allows_doom_loop_while_keeping_default_deny(self):
        self.generator.browser_enabled = True
        with patch.object(self.generator, '_execute', return_value=('', '', 0)) as execute:
            self.generator._run('browser stage prompt', Path(self.tmp.name))
        permission = execute.call_args.args[2]
        self.assertEqual(permission['*'], 'deny')
        self.assertEqual(permission['doom_loop'], 'allow')
        self.assertEqual(permission['browser_cli'], 'allow')

    def test_verified_upgrade_keeps_evidence_probe_and_remaining_budget(self):
        clock = [100.0]
        calls, probes = [], []
        def run(prompt, directory):
            calls.append(directory)
            probes.append(self.generator.probe)
            if len(calls) == 1:
                self.generator.cli.inspected_tables.add('action')
                with patch.object(self.generator.cli, 'run', return_value={
                        'ok': True, 'data': {'columns': [{'name': 'specific_enum'}]}}):
                    self.generator._dispatch('chat2db_cli', {'args': ['db', 'table']})
                clock[0] = 130.0
                return reply(need_browser(), directory)
            self.assertTrue((directory / '.opencode/tools/browser_cli.ts').is_file())
            self.assertIn('specific_enum', prompt)
            self.assertIn('活动每页条数', prompt)
            self.assertEqual(self.generator.cli.inspected_tables, {'action'})
            self.assertEqual(self.generator.tool_calls, 1)
            self.assertAlmostEqual(self.generator.config.timeout, 150.0)
            return reply({'status': 'FAIL', 'reason': '页面也未提供分页依据'}, directory)
        with patch('tools.opencode_sql.time.monotonic', side_effect=lambda: clock[0]), patch.object(self.generator, '_run', side_effect=run):
            result = self.generator.describe(self.generator.prepare('case input', self.context))
        self.assertEqual(len(calls), 2)
        self.assertIs(probes[0], probes[1])
        self.assertEqual(result['status'], 'FAIL')
        self.assertEqual(self.generator.config.timeout, 180)

    def test_browser_evidence_drops_only_preloaded_static_fields(self):
        from tools.opencode_sql import _browser_evidence
        data = dict(columns=['id'], samples=[{'id': 1}], observed_values={'id': [1]}, sample_scope='current_case')
        def event(table):
            return dict(tool='chat2db_cli', arguments=dict(args=['db', 'table', '--table', table]),
                        result=dict(ok=True, data=data))
        original = [event('a'), event('b'), dict(tool='api-probe', result=data)]
        sent = list(_browser_evidence(original, ('a',)))
        self.assertEqual(sent[0]['result']['data'], {k: v for k, v in data.items() if k != 'columns'})
        self.assertIn('columns', original[0]['result']['data'])
        self.assertEqual(sent[1:], original[1:])

    def test_uninspected_table_cannot_trigger_upgrade(self):
        with patch.object(self.generator, '_run', side_effect=lambda p, d: reply(need_browser(), d)) as run:
            with self.assertRaisesRegex(IntegrationError, 'BROWSER_ESCALATION_UNVERIFIED'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(run.call_count, 1)

    def test_empty_fact_or_goal_is_rejected(self):
        for key in ('missing_fact', 'browser_goal', 'reason'):
            with self.subTest(key=key), self.assertRaises(PlanningOutputError):
                self.generator._parse_answer(json.dumps(need_browser(**{key: ' '})))

    def test_second_upgrade_is_rejected(self):
        def run(prompt, directory):
            self.generator.cli.inspected_tables.add('action')
            return reply(need_browser(), directory)
        with patch.object(self.generator, '_run', side_effect=run) as mocked:
            with self.assertRaisesRegex(IntegrationError, 'BROWSER_ESCALATION_REPEATED'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(mocked.call_count, 2)

    def test_unsettled_probe_cannot_upgrade(self):
        from adapters import load_platform
        from unittest.mock import Mock
        self.generator.environment = Mock(chat2db_config=None)
        self.generator.environment.platform = load_platform('4gaboards')
        def run(prompt, directory):
            self.generator.cli.inspected_tables.add('action')
            self.generator.probe.record['requests'].append({'status': 'UNCERTAIN'})
            return reply(need_browser(), directory)
        with patch.object(self.generator, '_run', side_effect=run) as mocked:
            with self.assertRaisesRegex(IntegrationError, 'UNSETTLED_WRITE'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(mocked.call_count, 1)

    def test_upgrade_does_not_reset_tool_budget(self):
        def run(prompt, directory):
            if not self.generator.browser_enabled:
                self.generator.cli.inspected_tables.add('action')
                self.generator.tool_calls = PLANNING_TOOL_CALL_LIMIT
                return reply(need_browser(), directory)
            with self.assertRaisesRegex(ValueError, 'budget exhausted'):
                self.generator._dispatch('chat2db_cli', {'args': ['db', 'tables']})
            return reply({'status': 'FAIL', 'reason': '工具预算已用尽'}, directory)
        with patch.object(self.generator, '_run', side_effect=run):
            self.generator.prepare('case input', self.context)

    def test_expired_first_stage_cannot_start_another_model_request(self):
        clock = [100.0]
        def run(prompt, directory):
            self.generator.cli.inspected_tables.add('action')
            clock[0] = 281.0
            return reply(need_browser(), directory)
        with patch('tools.opencode_sql.time.monotonic', side_effect=lambda: clock[0]), \
                patch.object(self.generator, '_run', side_effect=run) as mocked:
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(mocked.call_count, 1)

    def test_native_model_step_budget_is_shared(self):
        def run(prompt, directory):
            self.generator.cli.inspected_tables.add('action')
            self.generator.model_steps = 22
            return reply(need_browser(), directory)
        with patch.object(self.generator, '_run', side_effect=run) as mocked:
            with self.assertRaisesRegex(IntegrationError, 'PLANNING_STEPS_EXHAUSTED'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(mocked.call_count, 1)

    def test_cumulative_two_stage_step_exhaustion_is_not_misclassified_as_json_error(self):
        calls = 0
        def run(prompt, directory):
            nonlocal calls
            calls += 1
            if calls == 1:
                self.generator.cli.inspected_tables.add('action')
                self.generator.model_steps = 20  # +2 from stage 1 = 22 total
                return reply(need_browser(), directory)
            # Stage 2 uses the remaining 2 steps (22 + 2 = 24) and ends with prose apology.
            items = events()
            items[-2]['part']['text'] = '已达到本代理的最大步骤上限，工具已停用。'
            output = '\n'.join(json.dumps(item) for item in items)
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli')
                                  .replace('\\', '\\\\')), '', 0
        with patch('tools.opencode_sql.PlanningBrowserProbe') as browser, \
                patch.object(self.generator, '_run', side_effect=run):
            browser.return_value.close.return_value = True
            browser.return_value.provenance = {}
            with self.assertRaisesRegex(IntegrationError, 'PLANNING_STEPS_EXHAUSTED'):
                self.generator.prepare('case input', self.context)
        self.assertEqual(calls, 2)
