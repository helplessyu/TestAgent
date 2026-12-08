import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tools.direct_environment import DirectEnvironment
from tools.direct_data import DirectDataAgent
from exceptions import IntegrationNotConfigured
from schemas import PreparedData, RunContext


class DirectModeTests(unittest.TestCase):
    def test_model_json_insert_is_validated_frozen_and_executed_unchanged(self):
        from tools.sql_policy import data_control_teardown_sql

        run = '11111111-1111-4111-8111-111111111111'
        sql = "INSERT INTO public.action (id,type,data) VALUES (101,'customEvent',E'{\"nested\":{\"value\":true}}'::jsonb);"
        env, generator = Mock(), Mock()
        env.state = {'id': 'direct'}
        env.connect.return_value.config.data_source_id = 1
        env.stats.side_effect = [{'ownedRows': 0}, {'ownedRows': 1}]
        env.resources.execute_setup.return_value = {'status': 'PASS'}
        env.resources.dry_run_setup.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 1}
        generator.prepare.return_value = PreparedData('json-plan')
        generator.describe.return_value = {'status': 'GENERATED', 'reason': 'model authored',
            'setupSql': sql, 'teardownSql': data_control_teardown_sql(run),
            'expectedSetupRows': 1, 'inspectedTables': ['action']}
        with TemporaryDirectory() as tmp:
            context = RunContext(run, 'case', Path(tmp))
            agent = DirectDataAgent(env, generator)
            prepared = agent.prepare('original scenario', context)
            self.assertEqual(agent.describe(prepared)['setupSql'], sql)
            agent.setup(prepared, context)
        env.resources.execute_setup.assert_called_once_with(sql, context)

    def test_ui_environment_uses_original_app_without_accessing_docker(self):
        settings = {'E2E_USERNAME': 'original-user', 'E2E_PASSWORD': 'original-password'}
        with patch('tools.direct_environment._settings', return_value=settings), \
             patch('tools.direct_environment.Chat2DBClient', side_effect=AssertionError('UI requires no database')):
            state = DirectEnvironment().ensure()
        self.assertEqual(state['app']['baseUrl'], 'http://127.0.0.1:1337')
        self.assertEqual(state['mode'], 'direct')
        self.assertFalse(hasattr(DirectEnvironment, 'capture_browser_state'))
        self.assertFalse(hasattr(DirectEnvironment, 'restore_browser_state'))

    def test_clone_runtime_is_rejected_instead_of_reused(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'runtime.json'
            path.write_text(json.dumps({'id': 'old-clone', 'app': {'baseUrl': 'http://127.0.0.1:1338'}}))
            with self.assertRaises(IntegrationNotConfigured):
                DirectEnvironment(path).ensure()

    def test_missing_original_credentials_are_explicit(self):
        with patch('tools.direct_environment._settings', return_value={}):
            with self.assertRaisesRegex(IntegrationNotConfigured, 'E2E_USERNAME'):
                DirectEnvironment().ensure()

    def test_cleanup_checks_only_this_run_without_global_snapshot(self):
        env = Mock(spec=['stats'])
        env.stats.return_value = {'ownedRows': 0}
        agent = DirectDataAgent(env, Mock())
        with TemporaryDirectory() as tmp:
            context = RunContext('run-id', 'case#1', Path(tmp), 'source')
            prepared = PreparedData('plan')
            agent.plans['plan'] = {'plan': {'execution': {'environment_id': 'direct', 'data_source_id': 1}},
                                   'context': context, 'tables': ['card'], 'frozen': {}, 'setup_started': True}
            self.assertTrue(agent.verify_cleanup(prepared, context))
            env.stats.return_value = {'ownedRows': 1}
            self.assertFalse(agent.verify_cleanup(prepared, context))
        self.assertEqual(agent.plans['plan']['plan']['execution']['verification_scope'], 'registered_rows_only')

    def test_scalar_query_uses_existing_chat2db_api_and_rejects_truncation(self):
        env = DirectEnvironment()
        env.client = Mock()
        env.client.config = SimpleNamespace(data_source_id=12, database_name='4gaBoards', schema_name='public')
        envelope = {'success': True, 'data': [{'success': True, 'hasNextPage': False,
                    'dataList': [[{'value': '2', 'truncated': False, 'largeValue': False}]]}]}
        env.client.http.json.return_value = envelope
        self.assertEqual(env.query('SELECT count(*) FROM public.card;'), '2')
        self.assertEqual(env.client.http.json.call_args.args[0], '/api/rdb/dml/execute')
        envelope['data'][0]['dataList'][0][0]['truncated'] = True
        with self.assertRaises(Exception):
            env.query('SELECT count(*) FROM public.card;')
        env.client.http.json.reset_mock()
        with self.assertRaises(ValueError):
            env.query('DELETE FROM public.card;')
        env.client.http.json.assert_not_called()


    def test_chat2db_row_number_column_is_not_part_of_the_scalar(self):
        env = DirectEnvironment()
        env.client = Mock()
        env.client.config = SimpleNamespace(data_source_id=12, database_name='4gaBoards', schema_name='public')
        env.client.http.json.return_value = {'success': True, 'data': [{
            'success': True, 'hasNextPage': False,
            'headerList': [{'dataType': 'CHAT2DB_ROW_NUMBER'}, {'dataType': 'NUMERIC'}],
            'dataList': [[{'value': '1'}, {'value': '30'}]],
        }]}
        self.assertEqual(env.query('SELECT 30;'), '30')

    def test_user_context_returns_only_public_identity_without_pagination_or_global_counts(self):
        env = DirectEnvironment()
        env.ensure = Mock(return_value={'app': {'username': 'e2ec-user'}})
        env.query = Mock(return_value=json.dumps({
            'id': '12', 'username': 'e2ec-user', 'is_admin': False,
            'has_logged_in': True, 'preferences_id': '12',
        }))
        result = env.test_user_context()
        self.assertEqual(result['id'], '12')
        sql = env.query.call_args.args[0]
        self.assertNotIn('users_settings_items_per_page', sql)
        self.assertNotIn('active_user_count', sql)
        self.assertNotIn('count(*)', sql)


if __name__ == '__main__':
    unittest.main()
