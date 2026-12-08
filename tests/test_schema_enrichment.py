import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from config import Chat2DBConfig
from exceptions import IntegrationNotConfigured
from schemas import RunContext
from tools.chat2db_cli import Chat2DBCLI
from tools.direct_environment import DirectEnvironment


OWNER = '11111111-1111-4111-8111-111111111111'
CASE = '22222222-2222-4222-8222-222222222222'


class SchemaEnrichmentTests(unittest.TestCase):
    def test_column_compression_is_reversible_and_does_not_change_other_metadata(self):
        defaults = {'default': None, 'identity': 'NO', 'generated': 'NEVER',
                    'max_length': None, 'precision': None, 'scale': None, 'domain': None}
        columns = [
            dict(defaults, name='id', type='int8', nullable='NO', identity='YES', precision=64, scale=0),
            dict(defaults, name='amount', type='numeric', nullable='YES', default='0', precision=10, scale=0),
            dict(defaults, name='computed', type='text', nullable='YES', generated='ALWAYS', default='NULL::text', max_length=0),
        ]
        self.structure['columns'] = columns
        self.rows[0].update(optional=None, data={'nested': {'value': None}})
        constraints = [{'type': 'f', 'definition': 'FOREIGN KEY (board_id) REFERENCES board(id)'}]
        self.structure['constraints'] = constraints
        for mode in ('basic', 'enriched'):
            with self.subTest(mode=mode):
                result = Chat2DBCLI(self.config, environment=self.env, context=self.context, schema_mode=mode).run(self.args)
                compact = result['data']['columns']
                self.assertNotIn('domain', compact[0])
                self.assertNotIn('generated', compact[0])
                self.assertNotIn('identity', compact[1])
                self.assertEqual([{**defaults, **column} for column in compact], columns)
                self.assertEqual(result['data']['constraints'], constraints)
                self.assertEqual(self.structure['columns'], columns)
                if mode == 'enriched':
                    self.assertEqual(result['data']['samples'], self.rows)

    def test_table_discovery_preserves_system_table_names(self):
        self.env.table_names = Mock(return_value=['core', 'migration', 'migration_lock', 'user_prefs'])
        args = self.args.copy()
        index = args.index('--table')
        del args[index:index + 2]
        args[1] = 'tables'
        data = Chat2DBCLI(self.config, environment=self.env).run(args)['data']
        self.assertEqual(data, ['core', 'migration', 'migration_lock', 'user_prefs'])

    def setUp(self):
        self.context = RunContext(CASE, 'case', Path('.'), lease_id=OWNER)
        self.config = Chat2DBConfig(data_source_id=7, database_name='boards')
        self.env = DirectEnvironment()
        self.env.connect = Mock(return_value=Mock(config=self.config))
        self.structure = {'columns': [{'name': 'id', 'type': 'int8'},
                                     {'name': 'board_id', 'type': 'int8'},
                                     {'name': 'type', 'type': 'text'},
                                     {'name': 'data', 'type': 'jsonb'}],
                          'constraints': [{'type': 'c', 'definition': "CHECK (type <> '')"}]}
        self.env.table_structure = Mock(return_value=self.structure)
        self.env.foreign_keys = Mock(return_value=[])
        parent = {'column': 'board_id', 'table': 'board', 'schema': 'public', 'key': 'id', 'keys': 1}
        self.env.named_parents = Mock(return_value={'board_id': [parent]})
        self.rows = [{'id': '9007199254740993', 'board_id': '31', 'type': 'cardCreate',
                      'data': {'cardName': '本用例卡片', 'nested': {'flag': False}}}]
        # Only the database transport is replaced; CLI routing, enrichment and scoped SQL are real.
        self.env.query = Mock(side_effect=lambda sql: json.dumps(
            {'state': ['open', 'closed']} if 'pg_enum' in sql else self.rows))
        self.args = ['db', 'table', '--data-source-id', '7', '--database', 'boards',
                     '--schema', 'public', '--table', 'action', '--json']

    def test_enriched_probe_separates_inference_allowed_and_observed_values(self):
        result = Chat2DBCLI(self.config, environment=self.env, context=self.context,
                           schema_mode='enriched').run(self.args)
        self.assertTrue(result['ok'])
        data = result['data']
        self.assertEqual(data['foreign_keys'], [])
        relation = data['logical_foreign_keys'][0]
        self.assertEqual(relation['column'], 'board_id')
        self.assertEqual(relation['candidates'][0]['table'], 'board')
        self.assertFalse(relation['ambiguous'])
        self.assertIn('unique', relation['evidence'])
        self.assertEqual(data['enum_values'], {'state': ['open', 'closed']})
        self.assertEqual(data['observed_values']['type'], ['cardCreate'])
        self.assertNotIn('type', data['enum_values'])
        self.assertEqual(data['constraints'], self.structure['constraints'])
        self.assertEqual(data['samples'], self.rows)
        self.assertEqual(data['sample_scope'], 'current_case')
        sql = next(call.args[0] for call in self.env.query.call_args_list if 'data_control.resources' in call.args[0])
        for fragment in (OWNER, CASE, 'creator_run_id', 'NOT r.retired', 'LIMIT 2',
                         't."id"::text', "r.table_name=E'action'"):
            self.assertIn(fragment, sql)

    def test_ambiguous_logical_candidates_are_preserved_and_physical_columns_are_separate(self):
        first = self.env.named_parents.return_value['board_id'][0]
        self.env.named_parents.return_value['board_id'].append(dict(first, table='other_board'))
        cli = Chat2DBCLI(self.config, environment=self.env, context=self.context, schema_mode='enriched')
        relation = cli.run(self.args)['data']['logical_foreign_keys'][0]
        self.assertTrue(relation['ambiguous'])
        self.assertEqual([r['table'] for r in relation['candidates']], ['board', 'other_board'])
        self.env.foreign_keys.return_value = [first]
        data = cli.run(self.args)['data']
        self.assertEqual(data['foreign_keys'], [first])
        self.assertEqual(data['logical_foreign_keys'], [])

    def test_basic_mode_keeps_metadata_without_enrichment_or_sample_queries(self):
        cli = Chat2DBCLI(self.config, environment=self.env, context=self.context, schema_mode='basic')
        data = cli.run(self.args)['data']
        self.assertEqual(data['columns'], self.structure['columns'])
        self.assertNotIn('samples', data)
        self.env.query.assert_not_called()
        self.env.named_parents.assert_not_called()

    def test_no_context_and_no_rows_never_fall_back_to_historical_samples(self):
        cli = Chat2DBCLI(self.config, environment=self.env, schema_mode='enriched')
        self.assertEqual(cli.run(self.args)['data']['samples'], [])
        self.assertTrue(all('pg_enum' in call.args[0] for call in self.env.query.call_args_list))
        self.rows = []
        cli.context = self.context
        data = cli.run(self.args)['data']
        self.assertEqual(data['samples'], [])
        self.assertEqual(data['observed_values'], {})

    def test_sample_filter_and_resource_ranges_are_both_applied_and_quoted(self):
        plan = {'reads': [{'table': 'public.action', 'where': {'board_id': '31'}}], 'writes': []}
        cli = Chat2DBCLI(self.config, environment=self.env, context=self.context,
                        resource_plan=plan, schema_mode='enriched')
        result = cli.run(self.args + ['--sample-column', 'type', '--sample-value', "card'Create"])
        self.assertTrue(result['ok'])
        sql = next(call.args[0] for call in self.env.query.call_args_list if 'data_control.resources' in call.args[0])
        self.assertIn('t."board_id" = E\'31\'', sql)
        self.assertIn('t."type"::text = E\'card\'\'Create\'', sql)
        self.assertIn('LIMIT 2', sql)

    def test_unknown_sample_column_is_rejected_before_reading_rows(self):
        cli = Chat2DBCLI(self.config, environment=self.env, context=self.context, schema_mode='enriched')
        result = cli.run(self.args + ['--sample-column', 'not_a_column', '--sample-value', 'x'])
        self.assertEqual(result, {'ok': False, 'error': {'code': 'UNKNOWN_SAMPLE_COLUMN'}})
        self.assertEqual(cli.inspected_tables, set())
        self.assertTrue(all('pg_enum' in call.args[0] for call in self.env.query.call_args_list))

    def test_observations_exclude_ids_timestamps_and_free_text(self):
        self.structure['columns'] += [{'name': 'created_at', 'type': 'timestamptz'},
                                     {'name': 'email', 'type': 'text'}, {'name': 'name', 'type': 'text'},
                                     {'name': 'is_enabled', 'type': 'bool'}]
        self.rows[0].update(created_at='2026-11-26T00:00:00Z', email='own@example.invalid',
                            name='own short name', is_enabled=True)
        result = Chat2DBCLI(self.config, environment=self.env, context=self.context, schema_mode='enriched').run(self.args)
        self.assertEqual(result['data']['observed_values'], {'type': ['cardCreate'], 'is_enabled': [True]})
        self.assertEqual(result['data']['samples'][0]['email'], 'own@example.invalid')

    def test_sample_query_requires_case_context_and_declared_table_access(self):
        columns = self.structure['columns']
        self.assertEqual(self.env.table_samples('action', columns), [])
        self.env.query.assert_not_called()
        with self.assertRaises(IntegrationNotConfigured):
            self.env.table_samples('action', columns, context=self.context,
                                   resource_plan={'reads': [], 'writes': []})
        self.env.query.assert_not_called()

    def test_enum_query_uses_catalog_metadata_and_domain_base_type(self):
        self.assertEqual(self.env.table_enum_values('action'), {'state': ['open', 'closed']})
        sql = self.env.query.call_args.args[0]
        for fragment in ('pg_enum', 'typbasetype', 'enumsortorder', "E'action'"):
            self.assertIn(fragment, sql)
        self.assertNotIn('FROM public.', sql)

    def test_mode_setting_and_filter_options_fail_closed(self):
        with patch('tools.chat2db_cli._settings', return_value={'CHAT2DB_SCHEMA_MODE': 'basic'}):
            cli = Chat2DBCLI(self.config, environment=self.env, context=self.context)
        self.assertNotIn('samples', cli.run(self.args)['data'])
        with self.assertRaises(ValueError):
            Chat2DBCLI(self.config, schema_mode='typo')
        cli = Chat2DBCLI(self.config, environment=self.env, schema_mode='enriched')
        for extra in (['--sample-column', 'type'], ['--sample-value', 'cardCreate']):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                cli.validate(self.args + extra)
        with self.assertRaises(ValueError):
            cli.validate(['db', 'tables'] + self.args[2:10] + ['--json', '--sample-column', 'type', '--sample-value', 'x'])


if __name__ == '__main__':
    unittest.main()
