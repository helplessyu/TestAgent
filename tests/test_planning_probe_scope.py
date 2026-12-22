import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from adapters import load_platform
from config import OpenCodeConfig, _settings
from exceptions import IntegrationError
from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.opencode_sql import OpenCodeSQLGenerator


OWNER = '11111111-1111-4111-8111-111111111111'


class PlanningProbeScopeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.context = RunContext(OWNER, 'document', Path(self.temp.name))
        self.env = DirectEnvironment(runtime_state={'platform': '4gaboards', 'mode': 'direct', 'id': 'test',
            'app': {'baseUrl': 'http://localhost:1337', 'username': 'original', 'password': 'secret'}})
        self.env.ensure()
        self.env.relation_snapshot = {}
        self.env.resources.lease_run = OWNER
        self.env.resources.signing_key = 'ab' * 32
        self.env.resources.data_control = Mock(record={'scope': 'tagged_database_writes'})
        self.env.resources.verify_parallel_target = Mock()

    def test_child_identity_is_lazy_and_parent_release_is_blocked_until_clean(self):
        from tools.planning_probe_scope import PlanningProbeScope
        scope = PlanningProbeScope(self.env, self.context, Path(self.temp.name) / 'probe')
        self.assertIsNone(self.env.resources.pending_probe)
        events = []

        def open_case(context):
            self.assertEqual(context.lease_id, OWNER)
            self.assertNotEqual(context.run_id, OWNER)
            events.append('created')
            return {'board_id': '15', 'list_id': '16', 'user_id': '17', 'project_id': '14'}

        with patch('adapters.fourgaboards.sandbox.DocumentSandbox.open_case', side_effect=open_case), \
             patch('adapters.fourgaboards.sandbox.DocumentSandbox.close', side_effect=lambda: events.append('cleaned')):
            scope.start()
            scope.start()
            with self.assertRaisesRegex(RuntimeError, 'PROBE'):
                self.env.resources.release(self.context)
            scope.close(stopped=True)
        self.assertEqual(events, ['created', 'cleaned'])
        self.assertIsNone(self.env.resources.pending_probe)
        self.assertEqual(scope.record['status'], 'CLEAN')
        self.assertEqual(self.env.resources.lease_run, OWNER)

    def test_unconfirmed_browser_stop_keeps_probe_and_parent_blocked(self):
        from tools.planning_probe_scope import PlanningProbeScope
        scope = PlanningProbeScope(self.env, self.context, Path(self.temp.name) / 'probe')
        with patch('adapters.fourgaboards.sandbox.DocumentSandbox.open_case', return_value={'board_id': '15'}), \
             patch('adapters.fourgaboards.sandbox.DocumentSandbox.close', side_effect=AssertionError('must not clean')):
            scope.start()
            with self.assertRaisesRegex(IntegrationError, 'PROBE_STOP_NOT_CONFIRMED'):
                scope.close(stopped=False)
        self.assertEqual(scope.record['status'], 'DIRTY')
        with self.assertRaisesRegex(RuntimeError, 'PROBE'):
            self.env.resources.release(self.context)

    def test_inflight_callback_blocks_parent_even_before_sandbox_initialization_finishes(self):
        from tools.planning_probe_scope import PlanningProbeScope
        scope = PlanningProbeScope(self.env, self.context, Path(self.temp.name) / 'probe')
        with self.assertRaisesRegex(IntegrationError, 'PROBE_STOP_NOT_CONFIRMED'):
            scope.close(stopped=False)
        with self.assertRaisesRegex(RuntimeError, 'PROBE'):
            self.env.resources.release(self.context)

    def test_cleanup_failure_is_durable_and_never_releases_parent(self):
        from tools.planning_probe_scope import PlanningProbeScope
        scope = PlanningProbeScope(self.env, self.context, Path(self.temp.name) / 'probe')
        with patch('adapters.fourgaboards.sandbox.DocumentSandbox.open_case', return_value={'board_id': '15'}), \
             patch('adapters.fourgaboards.sandbox.DocumentSandbox.close', side_effect=RuntimeError('cleanup failed')):
            scope.start()
            with self.assertRaisesRegex(IntegrationError, 'PROBE_CLEANUP_NOT_VERIFIED'):
                scope.close(stopped=True)
        record = json.loads((Path(self.temp.name) / 'probe/probe-scope.json').read_text(encoding='utf-8'))
        self.assertEqual(record['status'], 'DIRTY')
        self.assertIn('cleanup failed', record['error'])
        self.assertIsNotNone(self.env.resources.pending_probe)

    def test_missing_identity_cannot_create_probe_rows(self):
        from tools.planning_probe_scope import PlanningProbeScope
        from exceptions import IntegrationNotConfigured
        self.env.resources.signing_key = None
        scope = PlanningProbeScope(self.env, self.context, Path(self.temp.name) / 'probe')
        with self.assertRaises(IntegrationNotConfigured):
            scope.start()
        self.assertIsNone(scope.sandbox)
        self.assertIsNone(self.env.resources.pending_probe)

    def test_formal_candidate_rejects_probe_parent_even_after_environment_is_restored(self):
        self.env.foreign_keys = Mock(return_value=[{
            'column': 'list_id', 'table': 'list', 'schema': 'public', 'key': 'id', 'keys': 1}])
        self.env.named_parents = Mock(return_value={})
        self.env.query = Mock(return_value='false')
        with self.assertRaisesRegex(ValueError, '关联记录不是本用例创建的数据'):
            self.env.validate_worker_row('card', {'list_id': '16'}, context=self.context)
        self.assertIn("creator_run_id='" + OWNER, self.env.query.call_args.args[0])


class TemporaryProbeGeneratorTests(unittest.TestCase):
    def test_catalog_and_metadata_need_no_sandbox_but_target_lookup_creates_one(self):
        with TemporaryDirectory() as directory:
            context = RunContext(OWNER, 'document', Path(directory))
            env = Mock()
            env.platform = load_platform('4gaboards')
            env.chat2db_config = None
            generator = OpenCodeSQLGenerator(OpenCodeConfig(), env, temporary_probes=True)
            calls = []

            def run(prompt, path, provenance):
                self.assertIsNone(generator.probe_scope.target)
                result = generator._dispatch('api-probe', {'action': 'catalog'})
                self.assertTrue(result['ok'])
                self.assertIsNone(generator.probe_scope.target)
                with patch.object(generator.cli, 'run', return_value={'ok': True}):
                    generator._dispatch('chat2db_cli', {'args': ['board-list', '--json']})
                self.assertNotEqual(generator.cli.context.run_id, OWNER)
                self.assertEqual(generator.probe.context.run_id, generator.cli.context.run_id)
                calls.append('planned')
                return {'status': 'FAIL', 'reason': 'test finished'}

            def start(scope):
                scope.target = {'board_id': '15', 'user_id': '17'}
                scope.context = RunContext('22222222-2222-4222-8222-222222222222', 'probe',
                                           Path(directory) / 'probe', lease_id=OWNER)

            def close(scope, *, stopped):
                self.assertTrue(stopped)
                calls.append('cleaned')
                scope.record['status'] = 'CLEAN'

            with patch('tools.planning_probe_scope.PlanningProbeScope.start', start), \
                 patch('tools.planning_probe_scope.PlanningProbeScope.close', close), \
                 patch.object(generator, '_run_stage', side_effect=run):
                prepared = generator.prepare('document', context)
            self.assertEqual(calls, ['planned', 'cleaned'])
            self.assertEqual(generator.describe(prepared)['probe_scope']['status'], 'CLEAN')

    def test_browser_uses_child_identity_and_stops_before_probe_cleanup(self):
        with TemporaryDirectory() as directory:
            context = RunContext(OWNER, 'document', Path(directory))
            env = Mock()
            env.platform = load_platform('4gaboards')
            env.chat2db_config = None
            generator = OpenCodeSQLGenerator(OpenCodeConfig(), env, temporary_probes=True)
            events = []
            browser = Mock()
            browser.directory = Path(directory) / 'browser'
            browser.run.side_effect = lambda args: events.append('observe') or {'output': 'page'}
            browser.close.side_effect = lambda: events.append('stop') or True

            def run(prompt, path, provenance):
                if not generator.browser_enabled:
                    generator.cli.inspected_tables.add('card')
                    return {'status': 'NEED_BROWSER', 'reason': 'missing threshold',
                            'inspected_tables': ['card']}
                self.assertIsNone(generator.probe_scope.target)
                generator._dispatch('browser_cli', {'args': ['snapshot', '-i']})
                self.assertNotEqual(browser.context.run_id, OWNER)
                self.assertEqual(browser.context.lease_id, OWNER)
                self.assertEqual(browser.board_target['board_id'], '15')
                return {'status': 'GENERATED', 'reason': 'observed threshold'}

            def start(scope):
                events.append('provision')
                scope.target = {'board_id': '15', 'list_id': '16'}

            def close(scope, *, stopped):
                self.assertTrue(stopped)
                events.append('cleanup')
                scope.record['status'] = 'CLEAN'

            with patch('tools.planning_probe_scope.PlanningProbeScope.start', start), \
                 patch('tools.planning_probe_scope.PlanningProbeScope.close', close), \
                 patch('tools.opencode_sql.PlanningBrowserProbe', return_value=browser), \
                 patch.object(generator, '_run_stage', side_effect=run):
                prepared = generator.prepare('document', context)
                events.append('delivered')
            self.assertEqual(events, ['provision', 'observe', 'stop', 'cleanup', 'delivered'])
            self.assertEqual(generator.describe(prepared)['status'], 'GENERATED')

    def test_cleanup_failure_prevents_returning_a_successful_candidate(self):
        with TemporaryDirectory() as directory:
            context = RunContext(OWNER, 'document', Path(directory))
            env = Mock()
            env.platform = load_platform('4gaboards')
            env.chat2db_config = None
            generator = OpenCodeSQLGenerator(OpenCodeConfig(), env, temporary_probes=True)
            with patch.object(generator, '_run_stage', return_value={'status': 'GENERATED', 'reason': 'candidate'}), \
                 patch('tools.planning_probe_scope.PlanningProbeScope.close', side_effect=
                       IntegrationError('Planning probe', 'PROBE_CLEANUP_NOT_VERIFIED')):
                with self.assertRaisesRegex(IntegrationError, 'PROBE_CLEANUP_NOT_VERIFIED'):
                    generator.prepare('document', context)


@unittest.skipUnless(os.environ.get('E2E_API_PROBE_INTEGRATION') == '1', 'Opt-in real API, no models')
class LivePlanningProbeScopeTests(unittest.TestCase):
    def test_api_created_data_is_registered_to_probe_and_cleaned_without_closing_parent(self):
        from adapters.fourgaboards.api_probe import APIProbe
        from tools.data_control import signing_secret
        from tools.planning_probe_scope import PlanningProbeScope
        from uuid import uuid4
        key = _settings().get('DATA_CONTROL_SIGNING_KEY')
        signing_secret(key)
        env = DirectEnvironment(signing_key=key)
        with TemporaryDirectory() as directory:
            context = RunContext(str(uuid4()), 'probe-integration', Path(directory))
            scope = PlanningProbeScope(env, context, Path(directory) / 'probe')
            try:
                env.resources.acquire(context)
                scope.start()
                result = APIProbe(env, scope.context).run({'action': 'create', 'resource': 'card',
                    'id': scope.target['list_id'], 'values': {'name': 'Planning probe', 'position': 65535}})
                self.assertTrue(result['ok'], result)
                card_id = result['data']['target']['id']
                self.assertTrue(any(row['table'] == 'card' and row['id'] == card_id
                                    for row in result['data']['new_records']))
            finally:
                scope.close(stopped=True)
                env.resources.release(context)
            self.assertEqual(scope.record['status'], 'CLEAN')
            self.assertEqual(env.stats(scope.context.run_id, lease_id=context.run_id)['ownedRows'], 0)


if __name__ == '__main__':
    unittest.main()
