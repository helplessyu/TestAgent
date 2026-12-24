from config import Chat2DBConfig
from tools.chat2db_client import Chat2DBClient
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from tools.direct_environment import DirectEnvironment
from exceptions import IntegrationNotConfigured


class DirectModeTests(unittest.TestCase):

    def test_metadata_is_assembled_from_small_cells_in_one_query(self):
        env = DirectEnvironment()
        env.client = Mock()
        env.client.config.data_source_id = 1
        env.client.config.database_name = 'test'
        env.client.config.schema_name = 'public'
        env.client.http.json.return_value = {'success': True, 'data': [{'success': True, 'hasNextPage': False,
            'headerList': [{'dataType': 'CHAT2DB_ROW_NUMBER'}, {'dataType': 'TEXT'}],
            'dataList': [[{'value': 1}, {'value': '{"one":'}], [{'value': 2}, {'value': '123}'}]]}]}
        self.assertEqual(env.query('SELECT json_build_object(\'one\',123);', metadata=True), '{"one":123}')
        request = env.client.http.json.call_args.args[1]
        self.assertIn('generate_series', request['sql'])
        self.assertIn('FOR 160', request['sql'])
        self.assertEqual(request['pageSize'], 1000)

    def test_planning_catalog_is_one_metadata_only_query(self):
        env = DirectEnvironment()
        catalog = {'orders': {'primary_key': ['id'], 'id_type': 'int8', 'foreign_keys': []}}
        env.query = Mock(return_value=json.dumps(catalog))
        self.assertEqual(env.planning_catalog(), catalog)
        env.query.assert_called_once()
        query = env.query.call_args.args[0]
        self.assertIn('pg_constraint', query)
        self.assertNotIn('public.user_account', query)
        self.assertNotIn('FROM public.', query)

    def test_target_allocation_queries_only_existence_and_rejects_unconfirmed_results(self):
        env = DirectEnvironment()
        env.query = Mock(side_effect=['true', 'false', ''])
        self.assertTrue(env.target_occupied('orders', '42'))
        self.assertFalse(env.target_occupied('orders', '43'))
        with self.assertRaisesRegex(ValueError, '确认'):
            env.target_occupied('orders', '44')
        self.assertIn('SELECT EXISTS', env.query.call_args.args[0])
        env.query.reset_mock()
        with self.assertRaises(ValueError):
            env.target_occupied('orders;DELETE', '42')
        env.query.assert_not_called()

    def test_ui_environment_uses_original_app_without_accessing_docker(self):
        settings = {'E2E_PLATFORM': '4gaboards', 'E2E_USERNAME': 'original-user', 'E2E_PASSWORD': 'original-password'}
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
        with patch('tools.direct_environment._settings', return_value={'E2E_PLATFORM': '4gaboards'}):
            with self.assertRaisesRegex(IntegrationNotConfigured, 'E2E_USERNAME'):
                DirectEnvironment().ensure()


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
        env.ensure = Mock(return_value={'platform': '4gaboards', 'app': {'username': 'e2ec-user'}})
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

    def test_query_distinguishes_sql_execution_failure_with_safe_sqlstate_cause(self):
        from exceptions import IntegrationError
        env = DirectEnvironment()
        env.client = Mock()
        env.client.config = SimpleNamespace(data_source_id=12, database_name='app', schema_name='public')
        env.client.http.json.return_value = {'success': True, 'data': [{
            'success': False, 'message': 'ERROR: duplicate key value violates unique constraint (23505) secret=tok',
        }]}
        with self.assertRaises(IntegrationError) as err:
            env.query('SELECT 1;')
        self.assertEqual(err.exception.code, 'SQL_EXECUTION_FAILED')
        self.assertEqual(err.exception.cause, 'sqlstate=23505')
        self.assertNotIn('secret=tok', str(err.exception))
        env.client.http.json.return_value = {'success': True, 'data': [{
            'success': True, 'hasNextPage': True, 'dataList': [['x']],
        }]}
        with self.assertRaises(IntegrationError) as err:
            env.query('SELECT 1;', metadata=True)
        self.assertEqual(err.exception.code, 'INVALID_METADATA_RESULT')
        self.assertEqual(err.exception.cause, 'has_next_page')


if __name__ == '__main__':
    unittest.main()


class DatabaseTransportTests(unittest.TestCase):
    def test_chat2db_connection_retains_database_http_without_ai_methods(self):
        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        client = Chat2DBClient(config)
        for method in ('prepare', 'chat', 'describe', 'execute_sql', '_repair_plan_format'):
            self.assertFalse(hasattr(client, method), method)
        client.http.json = Mock(return_value={'success': True, 'data': [{'id': 7, 'port': 5432}]})
        env = DirectEnvironment(chat2db_config=config)
        with patch('tools.direct_environment.Chat2DBClient', return_value=client) as create:
            self.assertIs(env.connect(), client)
        create.assert_called_once_with(config)
        client.http.json.assert_called_once_with('/api/connection/datasource/list?pageNo=1&pageSize=100')
