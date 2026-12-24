from tests.support import cleanup_sql
import json
import os
import subprocess
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from adapters import load_platform
from config import OpenCodeConfig
from exceptions import IntegrationError, PlanningOutputError
from schemas import RunContext
from tools.opencode_sql import OpenCodeSQLGenerator, PLANNING_STEP_LIMIT


RUN_ID = 'd0c78f1b-6e24-4c88-a799-e3c25ed6260a'


def candidate(**changes):
    result = {'status': 'READY', 'reason': 'only required row',
              'setupSql': "INSERT INTO public.card (name) VALUES ('%s');" % RUN_ID,
              'teardownSql': cleanup_sql(),
              'expectedSetupRows': 1, 'dataSummary': 'one card', 'testData': {'name': RUN_ID}}
    result.update(changes)
    return result


def events(plan=None):
    result = [
        {'type': 'step_start', 'sessionID': 'session-test', 'part': {}},
        {'type': 'tool_use', 'sessionID': 'session-test', 'part': {'tool': 'skill',
         'state': {'status': 'completed', 'input': {'name': 'chat2db-cli'},
                   'output': '<skill_content name="chat2db-cli">project skill</skill_content>',
                   'metadata': {'name': 'chat2db-cli', 'dir': '__STAGED_SKILL__', 'truncated': False}}}},
        {'type': 'step_finish', 'sessionID': 'session-test', 'part': {'reason': 'tool-calls',
         'tokens': {'input': 100, 'output': 20, 'reasoning': 5, 'cache': {'read': 30, 'write': 0}}}},
        {'type': 'step_start', 'sessionID': 'session-test', 'part': {}},
        {'type': 'text', 'sessionID': 'session-test', 'part': {'text': json.dumps(plan or candidate())}},
        {'type': 'step_finish', 'sessionID': 'session-test', 'part': {'reason': 'stop',
         'tokens': {'input': 120, 'output': 40, 'reasoning': 8, 'cache': {'read': 50, 'write': 0}}}},
    ]
    for i, event in enumerate(result):
        event['part']['messageID'] = 'message-1' if i < 3 else 'message-2'
    return result


class OpenCodeSQLTests(unittest.TestCase):
    def test_project_skill_provenance_records_custom_variant_and_actual_content_hash(self):
        import hashlib
        self.run_events(events())
        directory = next(self.context.evidence_dir.glob('opencode-*'))
        provenance = json.loads((directory / 'skill-provenance.json').read_text(encoding='utf-8'))
        skill = directory / '.opencode/skills/chat2db-cli/SKILL.md'
        self.assertEqual(provenance['variant'], 'project')
        self.assertEqual(provenance['upstream_version'], '0.2.1')
        self.assertEqual(provenance['sha256'], hashlib.sha256(skill.read_bytes()).hexdigest())
        self.assertTrue(provenance['loaded'])
        self.assertLess(len(skill.read_text(encoding='utf-8')), 2500)
        self.assertFalse((skill.parent / 'references').exists())

    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        # Process-ownership tests replace the CLI with Python; dependency behavior has its own real filesystem tests.
        dependency_patch = patch('tools.opencode_process.prepare_dependencies')
        dependency_patch.start()
        self.addCleanup(dependency_patch.stop)
        self.context = RunContext(RUN_ID, 'case#1', Path(self.tmp.name), 'source-hash')
        env = Mock(chat2db_config=None)
        env.platform = load_platform('4gaboards')
        self.generator = OpenCodeSQLGenerator(OpenCodeConfig(), environment=env)

    def run_events(self, items, returncode=0):
        def run(prompt, directory):
            output = '\n'.join(json.dumps(e) for e in items)
            output = output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\'))
            return output, '', returncode
        with patch.object(self.generator, '_run', side_effect=run):
            prepared = self.generator.prepare('case input', self.context)
        return self.generator.describe(prepared)

    def test_planning_failures_are_classified_before_format_repair(self):
        def multi_step(count, text, reason='stop'):
            items = events()[:3]
            for index in range(2, count):
                mid = f'message-{index}'
                items.extend([
                    {'type': 'step_start', 'sessionID': 'session-test', 'part': {'messageID': mid}},
                    {'type': 'step_finish', 'sessionID': 'session-test', 'part': {'messageID': mid, 'reason': 'tool-calls'}},
                ])
            final_id = f'message-{count}'
            items.append({'type': 'step_start', 'sessionID': 'session-test', 'part': {'messageID': final_id}})
            if text is not None:
                items.append({'type': 'text', 'sessionID': 'session-test', 'part': {'messageID': final_id, 'text': text}})
            items.append({'type': 'step_finish', 'sessionID': 'session-test', 'part': {'messageID': final_id, 'reason': reason}})
            return items

        for reply in (
            '已达到本代理的最大步骤上限，工具已禁用，无法继续。',
            '抱歉，我已经达到当前代理允许的最大步数，已完成工作：调用了 ["skills","get","core"]。',
            '已达到本智能体允许的最大步骤数，工具已停用。参考字段 {"id": 1} 尚未验证。',
            '',
        ):
            with self.subTest(reply=reply), self.assertRaisesRegex(IntegrationError, 'PLANNING_STEPS_EXHAUSTED'):
                self.run_events(multi_step(PLANNING_STEP_LIMIT, reply))
        with self.assertRaisesRegex(IntegrationError, 'PLANNING_STEPS_EXHAUSTED'):
            self.run_events(multi_step(PLANNING_STEP_LIMIT, None, reason='tool-calls'))
        for count in (2, PLANNING_STEP_LIMIT):
            with self.assertRaisesRegex(IntegrationError, 'OUTPUT_TRUNCATED'):
                self.run_events(multi_step(count, '{"status":', reason='length'))
        # A valid FAIL JSON emitted right on the final step is preserved rather than discarded.
        final_fail = self.run_events(multi_step(PLANNING_STEP_LIMIT, json.dumps({'status': 'FAIL', 'reason': '步数上限前已定位缺失事实'})))
        self.assertEqual(final_fail['status'], 'FAIL')
        # Non-JSON prose before reaching the step limit remains a repairable format error.
        with self.assertRaises(PlanningOutputError):
            self.run_events(multi_step(2, '抱歉，我忘了按 JSON 输出。'))
        with self.assertRaisesRegex(IntegrationError, 'DOOM_LOOP'):
            self.run_events([{'type': 'error', 'error': {'message': 'permission doom_loop denied'}}])
        with patch.object(self.generator, '_run', return_value=('', 'permission doom_loop denied', 1)):
            with self.assertRaisesRegex(IntegrationError, 'DOOM_LOOP'):
                self.generator.prepare('case input', self.context)
        with patch.object(self.generator, '_run', return_value=('truncated', '', 1)):
            with self.assertRaisesRegex(IntegrationError, 'PROCESS_FAILED'):
                self.generator.prepare('case input', self.context)

    def test_ready_and_failed_plans_preserve_plan_contract(self):
        plan = self.run_events(events())
        self.assertEqual(plan['status'], 'GENERATED')
        self.assertEqual(plan['setupSql'], candidate()['setupSql'])
        self.assertEqual(plan['validation_status'], 'NOT_RUN')
        self.assertEqual(self.run_events(events({'status': 'FAIL', 'reason': 'missing relation'}))['status'], 'FAIL')

    def test_sql_and_ui_scope_are_returned_by_one_generator_call(self):
        ui = {'reads': ['card'], 'writes': ['comment'], 'unknown': [], 'targets': {}}
        def run(prompt, directory):
            output = '\n'.join(json.dumps(e) for e in events(candidate(uiAccess=ui)))
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run) as model_run:
            plan = self.generator.describe(self.generator.prepare('same document', self.context))
        self.assertEqual(plan['uiAccess'], ui)
        model_run.assert_called_once()

    def test_auxiliary_ids_are_available_in_the_same_model_tool_session(self):
        from tools.planning_ids import PlanningIDs
        env = Mock()
        env.table_structure.return_value = {'columns': [{'name': 'id'}]}
        env.occupied_ids.return_value = set()
        counts = dict(user_account=3, project=1, project_manager=3, board=2, board_membership=6, list=4, card=12)
        catalog = {table: dict(primary_key=['id'], id_type='int8') for table in counts}
        allocator = PlanningIDs(env, RUN_ID, catalog, set(), [])

        def run(prompt, directory):
            self.generator.cli.inspected_tables.update(counts)
            result = self.generator._dispatch('chat2db_cli', {'args': ['allocate-ids', json.dumps(counts), '--json']})
            issued = {table: entry['ids'] for table, entry in result['data'].items()}
            self.assertEqual(issued, allocator.snapshot())
            self.assertEqual({table: len(ids) for table, ids in issued.items()}, counts)
            self.assertEqual(len({i for ids in issued.values() for i in ids}), sum(counts.values()))
            output = '\n'.join(json.dumps(e) for e in events())
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run) as model_run:
            self.generator.prepare('allocate in this session', self.context, id_allocator=allocator)
        self.assertEqual(self.generator.tool_calls, 1)
        model_run.assert_called_once()

    def test_no_setup_still_preserves_final_ui_scope(self):
        ui = {'reads': [], 'writes': [], 'unknown': [], 'targets': {}}
        plan = self.run_events(events(candidate(setupSql='', teardownSql='', expectedSetupRows=0, uiAccess=ui)))
        self.assertEqual(plan['expectedSetupRows'], 0)
        self.assertEqual(plan['uiAccess'], ui)

    def test_model_written_json_sql_survives_opencode_parsing(self):
        sql = "INSERT INTO public.action (type,data) VALUES ('customEvent',E'{\"nested\":{\"value\":true}}'::jsonb);"
        plan = self.run_events(events(candidate(setupSql=sql)))
        self.assertEqual(plan['setupSql'], sql)

    def test_session_does_not_query_schema_before_agent_tool_calls(self):
        env = Mock()
        env.chat2db_config = None
        env.table_structure.side_effect = AssertionError('Unexpected host schema preload')
        self.generator.environment = env
        captured = []
        def run(prompt, directory):
            captured.append(prompt)
            output = '\n'.join(json.dumps(e) for e in events())
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run):
            plan = self.generator.describe(self.generator.prepare('case input', self.context))
        payload = json.loads(captured[0].split('\n')[-1])
        self.assertNotIn('preloaded_schema', payload)
        self.assertEqual(plan['inspectedTables'], [])
        env.table_structure.assert_not_called()
        env.foreign_keys.assert_not_called()

    def test_actual_table_tool_dispatch_registers_only_selected_table_in_both_modes(self):
        from config import Chat2DBConfig
        from tools.direct_environment import DirectEnvironment

        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        for mode in ('basic', 'enriched'):
            with self.subTest(mode=mode):
                env = DirectEnvironment(chat2db_config=config)
                env.relation_snapshot = {}
                env.connect = Mock(return_value=Mock(config=config))
                env.table_structure = Mock(return_value={'columns': [{'name': 'id', 'type': 'int8'}], 'constraints': []})
                env.foreign_keys = Mock(return_value=[])
                env.named_parents = Mock(return_value={})
                env.table_enum_values = Mock(return_value={})
                env.query = Mock(return_value='[]')
                self.generator.environment = env
                args = ['db', 'table', '--data-source-id', '7', '--database', 'boards',
                        '--schema', 'public', '--table', 'card', '--json']
                def run(prompt, directory):
                    env.table_structure.assert_not_called()
                    result = self.generator._dispatch('chat2db_cli', {'args': args})
                    self.assertTrue(result['ok'])
                    self.assertEqual('samples' in result['data'], mode == 'enriched')
                    items = events()
                    items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                        'messageID': 'message-1', 'tool': 'chat2db_cli', 'state': {
                            'status': 'completed', 'input': {'args': args}, 'output': json.dumps(result)}}})
                    output = '\n'.join(json.dumps(item) for item in items)
                    return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
                with patch('tools.chat2db_cli._settings', return_value={'CHAT2DB_SCHEMA_MODE': mode}), \
                     patch.object(self.generator, '_run', side_effect=run):
                    prepared = self.generator.prepare('case input', self.context)
                self.assertEqual(self.generator.describe(prepared)['inspectedTables'], ['card'])
                env.table_structure.assert_called_once_with('card')

    def test_model_output_does_not_supply_scheduler_resources(self):
        claims = {'reads': [], 'writes': [{'table': 'public.card', 'where': {'board_id': '101'}}]}
        plan = self.run_events(events(candidate(instructions='打开指定看板', resources=claims)))
        self.assertNotIn('resources', plan)
        self.assertEqual(plan['setupSql'], candidate()['setupSql'])

    def test_api_probe_is_staged_dispatched_and_accepted_without_automatic_writes(self):
        def run(prompt, directory):
            self.assertTrue((directory / '.opencode/tools/api-probe.ts').is_file())
            self.assertIn('api-probe', prompt)
            result = self.generator._dispatch('api-probe', {'action': 'catalog', 'resource': 'card'})
            self.assertIn('card', result['data'])
            self.assertNotIn('list', result['data'])
            items = events()
            items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                'messageID': 'message-1', 'tool': 'api-probe', 'state': {
                    'status': 'completed', 'input': {'action': 'catalog', 'resource': 'card'}, 'output': json.dumps(result)}}})
            output = '\n'.join(json.dumps(item) for item in items)
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run):
            self.assertEqual(self.generator.describe(self.generator.prepare('case input', self.context))['status'], 'GENERATED')

    def test_browser_probe_supplies_page_parameters_only_after_verified_upgrade(self):
        from tests.test_planning_escalation import need_browser, reply
        browser = Mock()
        browser.provenance = {}
        browser.run.return_value = {'output': '{"pageSize":25}', 'truncated': False}
        browser.close.return_value = True
        calls = []
        def run(prompt, directory):
            calls.append(directory)
            if len(calls) == 1:
                self.assertFalse((directory / '.opencode/tools/browser_cli.ts').exists())
                self.generator.cli.inspected_tables.add('action')
                return reply(need_browser(), directory)
            self.assertTrue((directory / '.opencode/tools/browser_cli.ts').is_file())
            result = self.generator._dispatch('browser_cli', {'args': ['network', 'request', 'request-1']})
            self.assertIn('25', result['output'])
            items = events()
            skill = directory / '.opencode/skills/agent-browser'
            items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                'messageID': 'message-1', 'tool': 'skill', 'state': {'status': 'completed',
                    'input': {'name': 'agent-browser'},
                    'output': '<skill_content name="agent-browser">existing skill</skill_content>',
                    'metadata': {'name': 'agent-browser', 'dir': str(skill), 'truncated': False}}}})
            items.insert(3, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                'messageID': 'message-1', 'tool': 'browser_cli', 'state': {'status': 'completed',
                    'input': {'args': ['network', 'request', 'request-1']}, 'output': json.dumps(result)}}})
            output = '\n'.join(json.dumps(item) for item in items)
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli')
                                  .replace('\\', '\\\\')), '', 0
        with patch('tools.opencode_sql.PlanningBrowserProbe', return_value=browser), \
                patch.object(self.generator, '_run', side_effect=run):
            plan = self.generator.describe(self.generator.prepare('case input', self.context))
        self.assertEqual(plan['status'], 'GENERATED')
        self.assertEqual(len(calls), 2)
        browser.run.assert_called_once()
        browser.close.assert_called_once()

    def test_browser_stop_is_required_even_after_upgraded_planning_timeout(self):
        from tests.test_planning_escalation import need_browser, reply
        browser = Mock()
        browser.provenance = {}
        browser.close.return_value = False
        def run(prompt, directory):
            if not self.generator.browser_enabled:
                self.generator.cli.inspected_tables.add('action')
                return reply(need_browser(), directory)
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        with patch('tools.opencode_sql.PlanningBrowserProbe', return_value=browser), \
                patch.object(self.generator, '_run', side_effect=run):
            with self.assertRaisesRegex(IntegrationError, 'BROWSER_STOP_NOT_CONFIRMED'):
                self.generator.prepare('case input', self.context)
        browser.close.assert_called_once()

    def test_browser_tool_or_skill_in_first_phase_is_rejected(self):
        items = events()
        items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
            'messageID': 'message-1', 'tool': 'browser_cli', 'state': {'status': 'error',
                'input': {'args': ['click', '@stale']}, 'error': 'not enabled'}}})
        with self.assertRaisesRegex(IntegrationError, 'BROWSER_NOT_ENABLED'):
            self.run_events(items)

    def test_uncertain_api_probe_blocks_browser_and_database_calls(self):
        def run(prompt, directory):
            self.generator.probe.record['requests'].append({'status': 'UNCERTAIN'})
            for name, args in [('browser_cli', {'args': ['snapshot']}),
                               ('chat2db_cli', {'args': ['db', 'tables']})]:
                with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'PROBE_UNCERTAIN'):
                    self.generator._dispatch(name, args)
            output = '\n'.join(json.dumps(e) for e in events({'status': 'FAIL', 'reason': 'uncertain write'}))
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run):
            self.assertEqual(self.generator.describe(self.generator.prepare('case input', self.context))['status'], 'FAIL')

    def test_unsettled_application_write_cannot_be_followed_by_a_ready_sql_plan(self):
        (self.context.evidence_dir / 'api-probe.json').write_text(json.dumps({
            'owner': RUN_ID, 'creator': RUN_ID, 'requests': [{'status': 'STARTED',
                'arguments': {'action': 'create', 'resource': 'card', 'id': '42', 'values': {'name': 'x', 'position': 1}}}]
        }), encoding='utf-8')
        with self.assertRaisesRegex(IntegrationError, 'UNSETTLED_WRITE'):
            self.run_events(events())
        self.assertEqual(self.run_events(events({'status': 'FAIL', 'reason': 'probe not settled'}))['status'], 'FAIL')

    def test_invalid_application_arguments_can_be_corrected_in_same_agent_session(self):
        items = events()
        items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
            'messageID': 'message-1', 'tool': 'api-probe', 'state': {'status': 'error',
                'input': {'action': 'create', 'resource': 'card', 'id': '42', 'values': {'invalidField': 1}},
                'error': 'Unsupported field'}}})
        self.assertEqual(self.run_events(items)['status'], 'GENERATED')

    def test_last_step_text_keeps_the_final_plan(self):
        items = events()
        items.insert(1, {'type': 'text', 'sessionID': 'session-test',
                        'part': {'messageID': 'message-1', 'text': 'I will load the skill.'}})
        self.assertEqual(self.run_events(items)['status'], 'GENERATED')

    def test_real_cli_error_can_be_recorded_without_rejecting_a_context_based_plan(self):
        items = events()
        items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test',
                     'part': {'messageID': 'message-1', 'tool': 'chat2db_cli',
                     'state': {'status': 'completed', 'input': {'args': ['status', '--json']},
                               'output': '{"ok":false,"error":{"code":"app_not_installed"}}'}}})
        self.assertEqual(self.run_events(items)['status'], 'GENERATED')

    def test_rejected_reference_ids_arguments_do_not_discard_a_later_plan(self):
        from tools.direct_environment import DirectEnvironment
        self.generator.environment = DirectEnvironment()
        self.generator.environment.table_structure = Mock(return_value={'columns': [], 'constraints': []})
        items = events()
        for args in (['reference-ids', 'board_membership', '--limit', '50', '--json'],
                     ['reference-ids', '--help']):
            items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test',
                             'part': {'messageID': 'message-1', 'tool': 'chat2db_cli',
                                      'state': {'status': 'error', 'input': {'args': args},
                                                'error': 'Planning permits version/status/help and target metadata only; no SQL or lifecycle commands'}}})
        self.assertEqual(self.run_events(items)['status'], 'GENERATED')

        items[2]['part']['state'].update(status='completed', output='{"ok":true,"data":[]}')
        with self.assertRaisesRegex(IntegrationError, 'INVALID_OUTPUT'):
            self.run_events(items)

    def test_unknown_sample_column_can_be_corrected_in_the_same_session(self):
        from config import Chat2DBConfig
        from tools.direct_environment import DirectEnvironment

        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        env = DirectEnvironment(chat2db_config=config)
        env.relation_snapshot = {}
        env.connect = Mock(return_value=Mock(config=config))
        env.table_structure = Mock(return_value={'columns': [{'name': 'id', 'type': 'int8'}], 'constraints': []})
        env.foreign_keys = Mock(return_value=[])
        env.named_parents = Mock(return_value={})
        env.table_enum_values = Mock(return_value={})
        env.query = Mock(return_value='[]')
        self.generator.environment = env
        args = ['db', 'table', '--data-source-id', '7', '--database', 'boards',
                '--schema', 'public', '--table', 'card', '--json']
        def run(prompt, directory):
            items = events()
            for index, arguments in enumerate((args + ['--sample-column', 'wrong', '--sample-value', 'x'], args)):
                result = self.generator._dispatch('chat2db_cli', {'args': arguments})
                if index == 0:
                    self.assertEqual(result['error']['code'], 'UNKNOWN_SAMPLE_COLUMN')
                items.insert(2 + index, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                    'messageID': 'message-1', 'tool': 'chat2db_cli', 'state': {
                        'status': 'completed', 'input': {'args': arguments}, 'output': json.dumps(result)}}})
            output = '\n'.join(json.dumps(item) for item in items)
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0
        with patch('tools.chat2db_cli._settings', return_value={'CHAT2DB_SCHEMA_MODE': 'enriched'}), \
             patch.object(self.generator, '_run', side_effect=run):
            prepared = self.generator.prepare('case input', self.context)
        self.assertEqual(self.generator.describe(prepared)['inspectedTables'], ['card'])

    def test_rejected_metadata_command_can_be_corrected_after_an_early_read(self):
        from tools.direct_environment import DirectEnvironment
        self.generator.environment = DirectEnvironment()
        self.generator.environment.table_structure = Mock(return_value={'columns': [], 'constraints': []})
        items = events()
        for index, args, state in (
            (1, ['board-list', '--json'], {'status': 'completed', 'output': '{}'}),
            (3, ['tables', '--json'], {'status': 'error', 'error': 'Unsupported command'}),
        ):
            items.insert(index, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                'messageID': 'message-1', 'tool': 'chat2db_cli', 'state': {'input': {'args': args}, **state},
            }})
        self.assertEqual(self.run_events(items)['status'], 'GENERATED')
        items[3]['part']['state'].update(status='completed', output='{"ok":true,"data":[]}')
        with self.assertRaisesRegex(IntegrationError, 'INVALID_OUTPUT'):
            self.run_events(items)

    def test_denied_directory_read_is_rejected(self):
        items = events()
        items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test',
                         'part': {'messageID': 'message-1', 'tool': 'read',
                                  'state': {'status': 'error', 'input': {'filePath': str(self.context.evidence_dir)},
                                            'error': 'The user has specified a rule which prevents you from using this specific tool call.'}}})
        with self.assertRaisesRegex(IntegrationError, 'UNEXPECTED_TOOL'):
            self.run_events(items)

    def test_bridge_stop_failure_preserves_failure_evidence(self):
        bridge = Mock()
        bridge.close.return_value = False
        with patch('tools.opencode_sql.OpenCodeToolBridge', return_value=bridge):
            with self.assertRaisesRegex(IntegrationError, 'TOOL_STOP_NOT_CONFIRMED'):
                self.run_events(events())
        record = next(self.context.evidence_dir.glob('opencode-*/execution.json'))
        self.assertEqual(json.loads(record.read_text())['status'], 'FAIL')

    def test_missing_skill_error_incomplete_stream_and_failed_process_are_rejected(self):
        variants = [events()[2:], events()[:-1],
                    events() + [{'type': 'error', 'error': {'message': 'private server detail'}}],
                    events() + [{'type': 'unknown-event'}],
                    events() + [{'type': 'tool_use', 'part': {'tool': 'bash', 'state': {'status': 'completed'}}}]]
        for items in variants:
            with self.subTest(items=items[-1]), self.assertRaises(IntegrationError):
                self.run_events(items)
        with self.assertRaises(IntegrationError):
            self.run_events(events(), 1)

    def test_single_json_code_block_preserves_sql_plan(self):
        items = events()
        answer = items[-2]['part']['text']
        items[-2]['part']['text'] = '```json\n' + answer + '\n```'
        self.assertEqual(self.run_events(items)['setupSql'], candidate()['setupSql'])
        items[-2]['part']['text'] += '\n```json\n{}\n```'
        with self.assertRaises(IntegrationError):
            self.run_events(items)

    def test_repair_accepts_prose_and_minor_json_errors_without_changing_sql(self):
        answer = json.dumps(candidate())
        for text in ('Here is the plan:\n```json\n' + answer + '\n```',
                     answer[:-1] + ',}'):
            with self.subTest(text=text):
                items = events()
                items[-2]['part']['text'] = text
                plan = self.run_events(items)
                self.assertEqual(plan['setupSql'], candidate()['setupSql'])
                self.assertEqual(plan['teardownSql'], candidate()['teardownSql'])

    def test_repair_does_not_hide_duplicate_sql_fields(self):
        answer = json.dumps(candidate())
        duplicate = answer[:-1] + ',"setupSql":"INSERT INTO public.other (id) VALUES (1);"}'
        for text in (duplicate, 'Plan:\n```json\n' + duplicate + '\n```'):
            items = events()
            items[-2]['part']['text'] = text
            with self.subTest(text=text), self.assertRaises(IntegrationError):
                self.run_events(items)

    def test_invalid_plan_fields_and_duplicate_keys_are_rejected(self):
        invalid = [candidate(setupSql=''), candidate(teardownSql=123), candidate(expectedSetupRows=True),
                   candidate(expectedSetupRows=None), candidate(expectedSetupRows=0), candidate(testData=[])]
        for plan in invalid:
            with self.subTest(plan=plan), self.assertRaises(IntegrationError):
                self.run_events(events(plan))
        omitted = candidate()
        omitted.pop('teardownSql')
        self.assertEqual(self.run_events(events(omitted))['teardownSql'], '')
        accepted = self.run_events(events(candidate(expectedSetupRows=101)))
        self.assertEqual(accepted['expectedSetupRows'], 101)
        items = events()
        items[-2]['part']['text'] = '{"status":"FAIL","status":"READY","reason":"x"}'
        with self.assertRaises(IntegrationError):
            self.run_events(items)

    def test_config_denies_execution_and_uses_stdin_with_new_session(self):
        process = Mock()
        process.communicate.return_value = ('', '')
        process.returncode = 0
        with patch('tools.opencode_process.subprocess.Popen', return_value=process) as spawn, \
             patch.object(self.generator, '_command', return_value=['opencode-test']):
            with patch('tools.opencode_process.create_job', return_value=None):
                self.generator._run('private case input', Path(self.tmp.name))
        args, kwargs = spawn.call_args
        self.assertEqual(kwargs['env'].get('OPENCODE_DISABLE_MODELS_FETCH'), 'true')
        self.assertFalse(kwargs.get('shell', False))
        self.assertNotIn('private case input', args[0])
        self.assertNotIn('--continue', args[0])
        self.assertNotIn('--session', args[0])
        permission = json.loads(kwargs['env']['OPENCODE_CONFIG_CONTENT'])['permission']
        self.assertEqual(permission['*'], 'deny')
        self.assertEqual(permission['skill'], {'*': 'deny', 'chat2db-cli': 'allow'})
        self.assertNotIn('browser_cli', permission)
        self.assertEqual(permission['read'], 'deny')
        self.assertEqual(permission['external_directory'], 'deny')
        agent = json.loads(kwargs['env']['OPENCODE_CONFIG_CONTENT'])['agent']['sql-generator']
        self.assertEqual(agent['permission'], permission)
        self.assertIn('禁止行为', agent['prompt'])
        self.assertEqual(process.communicate.call_args.kwargs['input'], 'private case input')

    def test_timeout_stops_real_child_process(self):
        self.generator.config = replace(self.generator.config, timeout=0.2)
        child = None
        real_spawn = subprocess.Popen

        def spawn(*args, **kwargs):
            nonlocal child
            child = real_spawn(*args, **kwargs)
            return child

        with patch.object(self.generator, '_command', return_value=[sys.executable, '-c', 'import time;time.sleep(60)']), \
             patch('tools.opencode_process.subprocess.Popen', side_effect=spawn):
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT'):
                self.generator._run('input', Path(self.tmp.name))
        self.assertIsNotNone(child.poll())

    def test_failed_and_unfinished_runs_are_rejected(self):
        for items, code in [([events()[0], {'type': 'error'}], 0), (events()[:3], 1), (events(), 1)]:
            with self.subTest(code=code, length=len(items)):
                with self.assertRaises(IntegrationError):
                    self.run_events(items, code)

    def test_missing_session_step_or_skill_evidence_is_rejected(self):
        for transform in ('session', 'step', 'skill', 'directory', 'message', 'root'):
            items = events()
            if transform == 'session':
                for event in items:
                    event.pop('sessionID', None)
            elif transform == 'step':
                items.pop(0)
            elif transform == 'skill':
                items[1]['part']['state'].pop('output')
            elif transform == 'directory':
                items[1]['part']['state']['metadata']['dir'] = '/another/skill'
            elif transform == 'message':
                items[-2]['part']['messageID'] = 'another-message'
            else:
                items[-2]['part']['text'] = '[]'
            with self.subTest(transform=transform), self.assertRaises(IntegrationError):
                self.run_events(items)

    def test_file_and_search_tools_are_rejected(self):
        for tool in ('read', 'glob', 'grep', 'bash'):
            with self.subTest(tool=tool):
                items = events()
                items.insert(2, {'type': 'tool_use', 'sessionID': 'session-test', 'part': {
                    'messageID': 'message-1', 'tool': tool,
                    'state': {'status': 'completed', 'input': {'filePath': 'source.py'}, 'output': 'content'}}})
                with self.assertRaisesRegex(IntegrationError, 'UNEXPECTED_TOOL'):
                    self.run_events(items)

    def test_project_skill_path_is_rejected_when_its_content_differs(self):
        items = events()
        project_skill = Path(__file__).resolve().parents[1] / '.opencode/skills/chat2db-cli'
        items[1]['part']['state']['metadata']['dir'] = str(project_skill)

        def run(prompt, directory):
            staged = directory / '.opencode/skills/chat2db-cli/SKILL.md'
            staged.write_text('a different skill revision', encoding='utf-8')
            return '\n'.join(json.dumps(item) for item in items), '', 0

        with patch.object(self.generator, '_run', side_effect=run):
            with self.assertRaises(IntegrationError):
                self.generator.prepare('case input', self.context)

    def test_staged_skill_must_match_the_hash_recorded_before_execution(self):
        def run(prompt, directory):
            staged = directory / '.opencode/skills/chat2db-cli/SKILL.md'
            staged.write_text('modified staged skill', encoding='utf-8')
            output = '\n'.join(json.dumps(item) for item in events())
            return output.replace('__STAGED_SKILL__', str(staged.parent).replace('\\', '\\\\')), '', 0
        with patch.object(self.generator, '_run', side_effect=run):
            with self.assertRaisesRegex(IntegrationError, 'SKILL_CHANGED'):
                self.generator.prepare('case input', self.context)

    def test_summary_and_evidence_preserve_password_fields(self):
        summary = 'password=NULL、无 SSO 绑定'
        plan = candidate(reason='password=NULL', dataSummary=summary,
                         testData={'password': 'synthetic-test-value'})
        self.assertEqual(self.run_events(events(plan))['status'], 'GENERATED')
        evidence = next(Path(self.tmp.name).rglob('plan.json'))
        saved = json.loads(evidence.read_text(encoding='utf-8'))
        self.assertEqual(saved['reason'], plan['reason'])
        self.assertEqual(saved['dataSummary'], summary)
        self.assertEqual(saved['testData'], plan['testData'])

    def test_timeout_stops_descendant_after_parent_exits(self):
        import os
        self.generator.config = replace(self.generator.config, timeout=0.4)
        pid_path = Path(self.tmp.name) / 'child.pid'
        script = ('import subprocess,sys,pathlib; '
                  'p=subprocess.Popen([sys.executable,"-c","import time;time.sleep(60)"]); '
                  'pathlib.Path(sys.argv[1]).write_text(str(p.pid))')
        with patch.object(self.generator, '_command', return_value=[sys.executable, '-c', script, str(pid_path)]):
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT'):
                self.generator._run('input', Path(self.tmp.name))
        pid = int(pid_path.read_text())
        if os.name == 'nt':
            import ctypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.OpenProcess.restype = ctypes.c_void_p
            handle = kernel.OpenProcess(0x1000, False, pid)
            if handle:
                code = ctypes.c_ulong()
                kernel.GetExitCodeProcess(ctypes.c_void_p(handle), ctypes.byref(code))
                kernel.CloseHandle(ctypes.c_void_p(handle))
                self.assertNotEqual(code.value, 259)
        else:
            with self.assertRaises(ProcessLookupError):
                os.kill(pid, 0)

    @unittest.skipUnless(sys.platform == 'win32', 'Windows suspended launch')
    def test_windows_process_does_not_start_before_job_assignment(self):
        marker = Path(self.tmp.name) / 'started'
        from runtime.process_ownership import create_job

        def assign(process):
            import time
            time.sleep(0.2)
            self.assertFalse(marker.exists(), 'CLI started before being assigned to its job')
            return create_job(process)

        script = 'import pathlib,sys;pathlib.Path(sys.argv[1]).write_text("started")'
        with patch('tools.opencode_process.create_job', side_effect=assign), \
             patch.object(self.generator, '_command', return_value=[sys.executable, '-c', script, str(marker)]):
            self.assertEqual(self.generator._run('input', Path(self.tmp.name))[2], 0)
        self.assertTrue(marker.exists())

    def test_cancellation_during_process_ownership_still_reaps_process(self):
        process = Mock()
        process.communicate.return_value = ('', '')
        with patch('tools.opencode_process.subprocess.Popen', return_value=process), \
             patch.object(self.generator, '_command', return_value=['opencode-test']), \
             patch('tools.opencode_process.create_job', side_effect=KeyboardInterrupt):
            with self.assertRaises(IntegrationError):
                self.generator._run('input', Path(self.tmp.name))
        process.kill.assert_called_once()
        process.communicate.assert_called_once_with(timeout=10)


class OpenCodeDataIntegrationTests(unittest.TestCase):
    def test_selected_platform_account_guidance_is_present_for_board_and_multiple_actor_cases(self):
        self.generator.describe.return_value = {'status': 'FAIL', 'reason': 'offline prompt check'}
        for goal in ('查看看板活动', '由多个操作人产生不同活动'):
            self.agent.prepare(goal, self.context)
            request = self.generator.prepare.call_args.args[0]
            account = request.split('【显式 4gaBoards 平台规则】', 1)[1]
            for rule in ('多操作人', 'user_prefs', 'password=NULL', 'user_id', '成员关系',
                         'username', '3–16', '宿主凭据工具'):
                self.assertIn(rule, account)

    def setUp(self):
        from tools.direct_data import DirectDataAgent
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = RunContext(RUN_ID, 'case#1', Path(self.tmp.name), 'source-hash')
        self.env = Mock()
        self.env.platform = load_platform('4gaboards')
        self.env.table_names.return_value = ['card']
        self.env.state = {'id': 'direct-test'}
        self.env.client.config.data_source_id = 1
        self.env.connect.return_value = self.env.client
        self.env.resources.execute_setup.return_value = {'status': 'PASS'}
        self.env.registered_tables = Mock(return_value=[])
        self.env.resources.dry_run_pair.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 1}
        self.env.resources.execute_teardown.return_value = {'status': 'CLEAN', 'remaining': 0}
        self.generator = Mock()
        from schemas import PreparedData
        self.generator.prepare.return_value = PreparedData('generated-by-opencode')
        self.generator.describe.return_value = dict(candidate(), status='GENERATED', inspectedTables=['card'])
        self.agent = DirectDataAgent(self.env, generator=self.generator)


    def test_failed_policy_and_generator_never_submit_sql(self):
        self.generator.describe.return_value = dict(candidate(setupSql='DELETE FROM public.card;'), status='GENERATED')
        from exceptions import DataPlanRejected
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('case', self.context)
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.env.resources.execute_setup.assert_not_called()
        self.generator.prepare.side_effect = IntegrationError('OpenCode', 'SKILL_NOT_LOADED')
        with self.assertRaises(IntegrationError):
            self.agent.prepare('case', self.context)
        self.env.resources.execute_setup.assert_not_called()

    def test_current_board_hint_does_not_restrict_owned_insert_targets(self):
        from exceptions import DataPlanRejected

        board_id, list_id = '1900889641570010236', '1900889641570010237'
        self.env.boards.list_context.return_value = {'board_id': board_id, 'list_id': list_id}
        for wrong_board, wrong_list in (('1865984669535700175', list_id), (board_id, '1865984699734688977')):
            with self.subTest(board=wrong_board, list=wrong_list):
                self.generator.describe.return_value = candidate(
                    setupSql="INSERT INTO public.card (board_id, list_id, name) VALUES (%s, %s, '%s');"
                             % (wrong_board, wrong_list, RUN_ID),
                    status='GENERATED', inspectedTables=['card'],
                )
                self.agent.prepare('case', self.context, board_id=board_id)
                self.env.validate_worker_row.assert_called()
        self.env.resources.execute_setup.assert_not_called()


    def test_failed_plan_skips_validation_and_creation(self):
        self.generator.describe.return_value = {'status': 'FAIL', 'reason': 'missing metadata'}
        prepared = self.agent.prepare('case', self.context)
        self.assertEqual(self.agent.describe(prepared)['status'], 'FAIL')
        self.env.resources.execute_setup.assert_not_called()
        self.env.table_names.assert_not_called()

    def test_generated_pair_cannot_write_to_uninspected_table(self):
        from exceptions import DataPlanRejected
        self.generator.describe.return_value = dict(candidate(), status='GENERATED', inspectedTables=[])
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('case', self.context)
        self.env.resources.execute_setup.assert_not_called()

    def test_table_structure_queries_one_table_without_business_rows(self):
        from tools.direct_environment import DirectEnvironment
        env = DirectEnvironment()
        schema = {'columns': [{'name': 'name', 'type': 'text'}], 'constraints': []}
        env.query = Mock(return_value=json.dumps(schema))
        self.assertEqual(env.table_structure("odd'table"), schema)
        self.assertEqual(env.query.call_count, 1)
        for call in env.query.call_args_list:
            sql = call.args[0]
            self.assertIn('information_schema.columns', sql)
            self.assertIn('pg_constraint', sql)
            self.assertNotIn('FROM public.', sql)
        self.assertIn("odd''table", env.query.call_args.args[0])


if __name__ == '__main__':
    unittest.main()
