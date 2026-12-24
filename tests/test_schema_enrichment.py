import json
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from config import Chat2DBConfig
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
        self.env.relation_snapshot = {}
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
        self.env.query = Mock(side_effect=lambda sql, **options: json.dumps(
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

    def test_sample_filter_preserves_ownership_and_quotes_values(self):
        cli = Chat2DBCLI(self.config, environment=self.env, context=self.context,
                        schema_mode='enriched')
        result = cli.run(self.args + ['--sample-column', 'type', '--sample-value', "card'Create"])
        self.assertTrue(result['ok'])
        sql = next(call.args[0] for call in self.env.query.call_args_list if 'data_control.resources' in call.args[0])
        self.assertIn("r.run_id='" + OWNER + "'::uuid", sql)
        self.assertIn("r.creator_run_id='" + CASE + "'::uuid", sql)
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

    def test_sample_query_requires_case_context(self):
        columns = self.structure['columns']
        self.assertEqual(self.env.table_samples('action', columns), [])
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


class PreloadedSchemaCacheTests(unittest.TestCase):
    def test_relation_summary_keeps_required_warnings_and_basic_fallback(self):
        from tools.direct_data import _relation_prompt
        snapshot = dict(catalog_hash='hidden', relations=[
            dict(table=t, column='parent_id', target_table='parent', target_column='id', enabled=True,
                 source='model', reason='hidden') for t in ('loaded', 'other')],
            unresolved=[dict(table='external', column='must', required=True),
                        dict(table='external', column='optional', required=False)])
        text = _relation_prompt(snapshot, {'loaded'})
        for key in ('loaded', 'parent_id', 'must'):
            self.assertIn(key, text)
        for key in ('other', 'hidden', 'optional'):
            self.assertNotIn(key, text)
        self.assertIn('other', _relation_prompt(snapshot, None))

    def test_static_changes_invalidate_without_changing_relation_catalog(self):
        env = DirectEnvironment()
        env.query = Mock(side_effect=[json.dumps({'t': {'_static': stamp}}) for stamp in ('a', 'a', 'b')])
        self.assertEqual(env.planning_catalog(), {'t': {}})
        env._table_enums['t'] = {'role': ['a']}
        env.planning_catalog()
        self.assertIn('t', env._table_enums)
        self.assertEqual(env.planning_catalog(), {'t': {}})
        self.assertNotIn('t', env._table_enums)
        for field in ('attnotnull', 'pg_attrdef', 'pg_enum', 'pg_get_constraintdef'):
            self.assertIn(field, env.query.call_args.args[0])

    def test_scene_preload_skips_oversize_tables_and_only_credits_sent_schemas(self):
        from tools.direct_data import _attach_preloaded_schemas, PRELOADED_SCHEMA_CHARS
        env = Mock(relation_snapshot={})
        env.static_table_schema.side_effect = lambda t: {'columns': ['x' * 50000 if t == 'big' else 'id']}
        doc = dict(analysis=dict(scene=dict(shared_states=[dict(key='big', container='small')])))
        kwargs = {}
        prompt = _attach_preloaded_schemas('', kwargs, env, Mock(readonly_reference_tables=[]),
                                           {'big': {}, 'small': {}}, [doc], [])
        self.assertLessEqual(len(prompt), PRELOADED_SCHEMA_CHARS)
        self.assertEqual(kwargs['preloaded_tables'], ('small',))
        self.assertNotIn('big', prompt)

    def test_static_metadata_cache_reuses_within_snapshot_and_invalidates_on_schema_change(self):
        env = DirectEnvironment(chat2db_config=Chat2DBConfig(data_source_id=1, database_name='app'))
        env.relation_snapshot = {}
        catalog_v1 = {'org': {'primary_key': ['id'], 'columns': {'id': {'type': 'bigint'}}, 'unique_keys': [['id']], 'foreign_keys': []}}
        catalog_v2 = {'org': {'primary_key': ['id'], 'columns': {'id': {'type': 'bigint'}, 'code': {'type': 'text'}}, 'unique_keys': [['id']], 'foreign_keys': []}}
        struct_v1 = {'columns': [{'name': 'id', 'type': 'int8', 'nullable': 'NO', 'identity': 'NO', 'generated': 'NEVER'}], 'constraints': []}
        struct_v2 = {'columns': [{'name': 'id', 'type': 'int8', 'nullable': 'NO', 'identity': 'NO', 'generated': 'NEVER'},
                                 {'name': 'code', 'type': 'text', 'nullable': 'YES', 'identity': 'NO', 'generated': 'NEVER'}], 'constraints': []}
        version = {'v': 1}
        calls = []

        def fake_query(sql, *, metadata=False):
            calls.append(sql)
            if 'pg_class t JOIN pg_namespace' in sql and 'primary_key' in sql:
                return json.dumps(catalog_v1 if version['v'] == 1 else catalog_v2)
            if 'FROM pg_tables' in sql and 'json_agg(tablename' in sql:
                return json.dumps(['org'])
            if 'information_schema.columns' in sql:
                return json.dumps(struct_v1 if version['v'] == 1 else struct_v2)
            if 'pg_enum' in sql:
                return json.dumps({'status': ['active']})
            return '[]'

        env.query = Mock(side_effect=fake_query)
        env.planning_catalog()
        first = env.static_table_schema('org')
        second = env.static_table_schema('org')
        self.assertEqual(first, second)
        self.assertNotIn('samples', first)
        self.assertNotIn('observed_values', first)
        self.assertEqual(first['enum_values'], {'status': ['active']})
        self.assertEqual(env.table_names(), ['org'])
        self.assertEqual(env.table_names(), ['org'])
        # Only one structure + FK + named_parents + enum + table_names query under the same snapshot.
        before_invalidation = len(calls)
        env.static_table_schema('org')
        self.assertEqual(len(calls), before_invalidation)

        # Catalog hash change clears static metadata caches and reads fresh structure.
        version['v'] = 2
        env.planning_catalog()
        refreshed = env.static_table_schema('org')
        self.assertEqual([c['name'] for c in refreshed['columns']], ['id', 'code'])

    def test_select_preload_tables_derives_ancestors_companions_and_bridges_from_catalog(self):
        from tools.direct_data import select_preload_tables
        catalog = {
            'org': {'foreign_keys': []},
            'workspace': {'foreign_keys': [{'schema': 'public', 'table': 'org', 'columns': ['org_id'], 'keys': ['id']}]},
            'item_entry': {'foreign_keys': [{'schema': 'public', 'table': 'workspace', 'columns': ['workspace_id'], 'keys': ['id']}]},
            'member_account': {'foreign_keys': []},
            'member_profile': {'foreign_keys': [{'schema': 'public', 'table': 'member_account', 'columns': ['id'], 'keys': ['id']}]},
            'workspace_role': {'foreign_keys': [
                {'schema': 'public', 'table': 'workspace', 'columns': ['workspace_id'], 'keys': ['id']},
                {'schema': 'public', 'table': 'member_account', 'columns': ['account_id'], 'keys': ['id']},
            ]},
            'unrelated_log': {'foreign_keys': []},
            'single_child': {'foreign_keys': [{'schema': 'public', 'table': 'workspace', 'columns': ['workspace_id'], 'keys': ['id']}]},
        }
        doc = {
            'target_conditions': [{'kind': 'item_entry', 'scope': 'ROW'}],
            'analysis': {'scene': {'login_tables': ['member_account'], 'base_scene': 'org > workspace'}},
        }
        selected = select_preload_tables(catalog, [doc], shared_parents={'member_profile': 'member_account'})
        self.assertEqual(set(selected), {'org', 'workspace', 'item_entry', 'member_account', 'member_profile', 'workspace_role'})
        self.assertNotIn('unrelated_log', selected)
        self.assertNotIn('single_child', selected)

    def test_direct_data_agent_preloads_schemas_and_opencode_registers_verified_tables(self):
        from tempfile import TemporaryDirectory
        from config import OpenCodeConfig
        from exceptions import IntegrationError
        from tests.test_opencode_sql import events
        from tools.direct_data import DirectDataAgent
        from tools.opencode_sql import OpenCodeSQLGenerator

        catalog = {
            'org': {'foreign_keys': []},
            'workspace': {'foreign_keys': [{'schema': 'public', 'table': 'org', 'columns': ['org_id'], 'keys': ['id']}]},
        }
        env = DirectEnvironment(runtime_state={'mode': 'direct', 'platform': 'generic', 'id': 'env-1',
                                               'app': {'baseUrl': 'http://example.invalid', 'username': '', 'password': ''}})
        env.relation_snapshot = {}
        env.connect = Mock(return_value=Mock(config=Chat2DBConfig(data_source_id=1, database_name='app')))
        env.resources.acquire = Mock()
        env.resources.dry_run_pair = Mock(return_value={'ok': True, 'registered_rows': 2, 'rolled_back': True})
        env.registered_tables = Mock(return_value=[])
        env.nullable_foreign_key = Mock(return_value=False)
        env.foreign_keys = Mock(side_effect=lambda table: [
            {'column': fk['columns'][0], 'table': fk['table'], 'schema': fk['schema'], 'key': fk['keys'][0], 'keys': 1}
            for fk in catalog.get(table, {}).get('foreign_keys', [])])
        env.named_parents = Mock(return_value={})
        env.static_table_schema = Mock(side_effect=lambda table: {
            'columns': [{'name': 'id', 'type': 'int8', 'nullable': 'NO'}],
            'constraints': [], 'foreign_keys': catalog[table]['foreign_keys'],
        } if table in catalog else None)

        generator = OpenCodeSQLGenerator(OpenCodeConfig(), environment=env)
        captured = []

        def fake_run(prompt, directory):
            captured.append(prompt)
            plan = {
                'status': 'READY', 'reason': 'used preloaded schemas', 'expectedSetupRows': 2,
                'dataSummary': 'org + workspace', 'testData': {},
                'uiAccess': {'reads': ['workspace'], 'writes': [], 'unknown': [], 'targets': {'t1': 'READ'}},
                'setupSql': 'INSERT INTO public.org (id) VALUES (1); INSERT INTO public.workspace (id, org_id) VALUES (2, 1);',
            }
            output = '\n'.join(json.dumps(item) for item in events(plan))
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0

        doc = {'target_conditions': [{'key': 't1', 'kind': 'workspace', 'scope': 'ROW', 'row_id': '2', 'binding': False}],
               'analysis': {'scene': {'login_tables': []}}}
        agent = DirectDataAgent(env, generator)
        with TemporaryDirectory() as directory, \
                patch('tools.opencode_process.prepare_dependencies'), \
                patch.object(generator, '_run', side_effect=fake_run):
            context = RunContext('22222222-2222-4222-8222-222222222222', 'case#1', Path(directory))
            prepared = agent.prepare('req', context, target_conditions=doc['target_conditions'],
                                     ui_catalog=catalog, document=doc)
            described = agent.describe(prepared)
        self.assertIn('【预加载静态表结构', captured[0])
        self.assertEqual(described['inspectedTables'], ['org', 'workspace'])
        self.assertIn('DELETE FROM public.workspace', described['teardownSql'])

        # Preloaded tables are also accepted for NEED_BROWSER, while unverified tables remain rejected.
        def fake_browser_escalate(prompt, directory):
            need = {'status': 'NEED_BROWSER', 'reason': 'missing limit', 'missing_fact': 'limit',
                    'browser_goal': 'inspect page', 'inspected_tables': ['unverified_table']}
            output = '\n'.join(json.dumps(item) for item in events(need))
            return output.replace('__STAGED_SKILL__', str(directory / '.opencode/skills/chat2db-cli').replace('\\', '\\\\')), '', 0

        with TemporaryDirectory() as directory, \
                patch('tools.opencode_process.prepare_dependencies'), \
                patch.object(generator, '_run', side_effect=fake_browser_escalate):
            context = RunContext('22222222-2222-4222-8222-222222222222', 'case#2', Path(directory))
            with self.assertRaisesRegex(IntegrationError, 'BROWSER_ESCALATION_UNVERIFIED'):
                generator.prepare('req', context, preloaded_tables=('org', 'workspace'))


if __name__ == '__main__':
    unittest.main()
