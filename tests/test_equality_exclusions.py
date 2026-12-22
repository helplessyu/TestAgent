import json
from unittest import TestCase
from unittest.mock import Mock

from runtime.resource_locks import conflicts, tag_resources
from tools.direct_environment import DirectEnvironment
from workflow.resource_analysis import collision_tags
from workflow.resource_analysis import compile_resources


class EqualityExclusionsTests(TestCase):
    def metadata(self, exclusions, indexes=()):
        env = DirectEnvironment()
        env.relation_snapshot = {}
        env.foreign_keys = Mock(return_value=[])
        env.logical_parents = Mock(return_value={})
        env.query = Mock(side_effect=[json.dumps(indexes), json.dumps(exclusions)])
        metadata = env.scope_metadata({'actor'})
        return metadata, env

    def exclusion(self, columns=('code',)):
        return dict(table='actor', name='actor_equal', columns=list(columns),
                    supported=True, defaults={column: False for column in columns})

    def compile(self, metadata, values, *, ui=False):
        target = dict(key='main', kind='actor', scope='ROW', mode='WRITE' if ui else 'READ',
                      row_id=values['id'], binding=False)
        return compile_resources({'resource_intent': [{'key': 'main'}]}, [target],
                                 {'writes': [{'table': 'actor', 'values': values}]}, metadata)

    def test_equal_exclusions_protect_only_colliding_complete_tuples(self):
        for columns in [('code',), ('code', 'region')]:
            metadata, _ = self.metadata([self.exclusion(columns)])
            self.assertEqual(metadata['actor']['unique'], [list(columns)])
            docs = []
            for i, (code, region) in enumerate([("'Alpha'", '1'), ("'alpha'", '1'), ("'Beta'", '1'), ("'Alpha'", '2')]):
                values = {'id': str(i + 1), 'code': code, 'region': region}
                docs.append({'document_id': str(i), 'target_conditions': [], 'sql_plan': {
                    'scope_metadata': metadata, 'sql_footprint': {'writes': [{'table': 'actor', 'values': values}]}}})
            self.assertEqual(set(collision_tags(docs)), {'0', '1', '3'} if len(columns) == 1 else {'0', '1'})

    def test_table_local_unsupported_exclusion_locks_only_its_table(self):
        for constraint in [dict(self.exclusion(), supported=False),
                           {'table': 'actor', 'name': 'actor_unknown'}]:
            with self.subTest(constraint=constraint):
                metadata, _ = self.metadata([constraint])
                resources, notes = self.compile(metadata, {'id': '1', 'code': "'A'"})
                self.assertFalse(resources['exclusive'])
                self.assertIn('actor', resources['exclusive_tags'])
                self.assertTrue(conflicts(resources, tag_resources(observed=['actor'])))
                self.assertFalse(conflicts(resources, tag_resources(runtime=['other'])))
                self.assertTrue(any(constraint['name'] in note for note in notes))

    def test_nullable_and_default_keys_cannot_omit_conflicting_locks(self):
        metadata, _ = self.metadata([self.exclusion(('code', 'region'))])
        for values in [{'id': '1', 'code': "'A'", 'region': 'NULL'},
                       {'id': '1', 'code': "'A'"}]:
            resources, _ = self.compile(metadata, values)
            self.assertFalse(resources['exclusive'])
            self.assertEqual(resources['exclusive_tags'], [])
        for values in [{'id': '1', 'code': "'A'", 'region': 'DEFAULT'},
                       {'id': '1', 'code': "'A'", 'region': 'lower(x)'}]:
            resources, _ = self.compile(metadata, values)
            self.assertFalse(resources['exclusive'])
            self.assertIn('actor', resources['exclusive_tags'])
        metadata['actor']['defaults']['region'] = True
        resources, _ = self.compile(metadata, {'id': '1', 'code': "'A'"})
        self.assertFalse(resources['exclusive'])
        self.assertIn('actor', resources['exclusive_tags'])

    def test_ui_write_tracks_runtime_tag_without_module_protection(self):
        metadata, _ = self.metadata([self.exclusion()])
        resources, _ = self.compile(metadata, {'id': '1', 'code': "'A'"}, ui=True)
        self.assertFalse(resources['exclusive'])
        self.assertNotIn('actor', resources['exclusive_tags'])
        self.assertIn('actor', resources['runtime_tags'])

    def test_repeated_unique_keys_merge_defaults_conservatively(self):
        index = dict(table='actor', columns=['code'], defaults={'code': True}, supported=True)
        metadata, _ = self.metadata([self.exclusion()], [index])
        self.assertEqual(metadata['actor']['unique'], [['code']])
        resources, _ = self.compile(metadata, {'id': '1'})
        self.assertFalse(resources['exclusive'])
        self.assertIn('actor', resources['exclusive_tags'])

    def test_repeated_key_with_missing_default_metadata_uses_module_protection(self):
        index = dict(table='actor', columns=['code'], supported=True)
        metadata, _ = self.metadata([self.exclusion()], [index])
        resources, _ = self.compile(metadata, {'id': '1'})
        self.assertFalse(resources['exclusive'])
        self.assertIn('actor', resources['exclusive_tags'])

    def test_unsupported_unique_and_nulls_not_distinct_use_module_protection(self):
        metadata, _ = self.metadata([], [dict(table='actor', columns=['code'], supported=False)])
        for ui in (False, True):
            resources, _ = self.compile(metadata, {'id': '1', 'code': 'NULL'}, ui=ui)
            self.assertFalse(resources['exclusive'])
            self.assertIn('actor', resources['exclusive_tags'])

    def test_unknown_function_dependencies_keep_global_fallback(self):
        metadata, _ = self.metadata([dict(self.exclusion(), supported=False, unknown_dependencies=True)])
        resources, _ = self.compile(metadata, {'id': '1', 'code': "'A'"})
        self.assertTrue(resources['exclusive'])

    def test_unknown_default_function_is_global_only_when_evaluated(self):
        metadata, _ = self.metadata([], [dict(table='actor', columns=['code'], supported=True,
            defaults={'code': True}, unknown_defaults=['code'])])
        for values in [{'id': '1'}, {'id': '1', 'code': 'DEFAULT'}]:
            resources, _ = self.compile(metadata, values)
            self.assertTrue(resources['exclusive'])
        resources, _ = self.compile(metadata, {'id': '1', 'code': "'A'"})
        self.assertFalse(resources['exclusive'])
        resources, _ = self.compile(metadata, {'id': '1', 'code': "'A'"}, ui=True)
        self.assertTrue(resources['exclusive'])

    def test_partial_unique_shares_equality_exclusion_pipeline(self):
        metadata, env = self.metadata([], [dict(table='actor', columns=['code'], supported=True,
                                               defaults={'code': False})])
        first, _ = self.compile(metadata, {'id': '1', 'code': "'A'"})
        other, _ = self.compile(metadata, {'id': '2', 'code': "'B'"})
        self.assertFalse(conflicts(first, other))
        self.assertNotIn('i.indpred IS NULL', env.query.call_args_list[0].args[0])

    def test_identity_and_generated_key_defaults_are_not_treated_as_null(self):
        _, env = self.metadata([])
        for call in env.query.call_args_list:
            self.assertIn("a.atthasdef OR a.attidentity<>'' OR a.attgenerated<>''", call.args[0])
            for guard in ['pg_depend', 'unknown_dependencies', 'unknown_defaults', 'pg_trigger']:
                self.assertIn(guard, call.args[0])

    def test_exclusion_sql_checks_catalog_equality_and_index_semantics(self):
        _, env = self.metadata([])
        sql = env.query.call_args_list[1].args[0]
        for guard in ['c.conexclop', 'pg_amop', 'amopstrategy=3', 'amopopr',
                      'opcdefault', "am.amname='btree'", 'i.indcollation',
                      'collisdeterministic', '"default"', 'a.atttypid IN', 'i.indexprs IS NULL',
                      "op.opcnamespace='pg_catalog'::regnamespace"]:
            self.assertIn(guard, sql)
        self.assertNotIn('pg_get_constraintdef', sql)
        self.assertNotIn('i.indpred IS NULL', sql)

