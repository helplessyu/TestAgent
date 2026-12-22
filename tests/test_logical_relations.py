import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from tools.logical_relations import resolve_relations, literal


CATALOG = {
    'actor': {'primary_key': ['id'], 'columns': {'id': {'type': 'int8'}, 'code': {'type': 'text'}},
              'unique_keys': [['id'], ['code']], 'foreign_keys': []},
    'invoice': {'primary_key': ['id'], 'columns': {'id': {'type': 'int8'},
                'created_by_id': {'type': 'int8'}, 'actor_id': {'type': 'int8'}},
                'unique_keys': [['id']], 'foreign_keys': []},
}
RELATION = {'table': 'invoice', 'column': 'created_by_id', 'target_table': 'actor',
            'target_column': 'id', 'reason': 'Creator identifies the actor who created the invoice.'}


class LogicalRelationsTests(TestCase):
    def resolve(self, root, *, catalog=None, infer=None):
        return resolve_relations(catalog or CATALOG, Path(root) / 'relations.json', infer or self.infer)

    def setUp(self):
        self.infer = Mock(return_value={'relations': [RELATION], 'unresolved': []})

    def test_inference_is_batched_cached_and_still_pending_review(self):
        with TemporaryDirectory() as root:
            first = self.resolve(root)
            relation = next(r for r in first['relations'] if r['column'] == 'created_by_id')
            self.assertEqual(relation['review_status'], 'pending')
            self.assertTrue(relation['enabled'])
            self.assertEqual(self.resolve(root), first)
            self.infer.assert_called_once()
            candidates = self.infer.call_args.args[1]
            self.assertIn(('invoice', 'created_by_id'), [(x['table'], x['column']) for x in candidates])
            self.assertNotIn(('invoice', 'actor_id'), [(x['table'], x['column']) for x in candidates])

    def test_reviewed_business_identifier_is_removed_from_unresolved_candidates(self):
        catalog = copy.deepcopy(CATALOG)
        catalog['invoice']['columns']['external_id'] = {'type': 'uuid'}
        catalog['invoice']['columns']['unknown_id'] = {'type': 'uuid'}
        with TemporaryDirectory() as root:
            path = Path(root) / 'relations.json'
            self.resolve(root, catalog=catalog)
            snapshot = resolve_relations(catalog, path, self.infer,
                reviewed_non_foreign_keys={('invoice', 'external_id'): 'uuid'})
            self.assertEqual(snapshot['non_foreign_keys'], [
                {'table': 'invoice', 'column': 'external_id', 'type': 'uuid'}])
            self.assertEqual({r['column'] for r in snapshot['unresolved']
                              if r['column'].endswith('_id')}, {'unknown_id'})

    def test_invalid_or_ambiguous_model_mapping_is_not_enabled(self):
        for field, value in [('target_table', 'missing'), ('target_column', 'missing'),
                             ('target_column', 'code')]:
            with self.subTest(field=field, value=value), TemporaryDirectory() as root:
                self.infer.return_value = {'relations': [dict(RELATION, **{field: value})]}
                snapshot = self.resolve(root)
                self.assertFalse(any(r['enabled'] and r['column'] == 'created_by_id'
                                     for r in snapshot['relations']))
                self.assertTrue(any(r['column'] == 'created_by_id' for r in snapshot['unresolved']))
        with TemporaryDirectory() as root:
            self.infer.return_value = {'relations': [RELATION, RELATION]}
            self.assertTrue(any(r['column'] == 'created_by_id' for r in self.resolve(root)['unresolved']))

    def test_type_and_unique_changes_invalidate_cached_relation(self):
        with TemporaryDirectory() as root:
            self.resolve(root)
            catalog = copy.deepcopy(CATALOG)
            catalog['actor']['columns']['id']['type'] = 'int4'
            snapshot = self.resolve(root, catalog=catalog)
            self.assertEqual(self.infer.call_count, 2)
            self.assertTrue(any(r['column'] == 'created_by_id' for r in snapshot['unresolved']))

    def test_manual_rejection_survives_catalog_changes(self):
        with TemporaryDirectory() as root:
            self.resolve(root)
            path = Path(root) / 'relations.json'
            cached = json.loads(path.read_text(encoding='utf-8'))
            next(r for r in cached['relations'] if r['column'] == 'created_by_id')['review_status'] = 'rejected'
            path.write_text(json.dumps(cached), encoding='utf-8')
            catalog = copy.deepcopy(CATALOG)
            catalog['actor']['comment'] = 'New comment'
            snapshot = self.resolve(root, catalog=catalog)
            self.assertFalse(any(r['enabled'] and r['column'] == 'created_by_id' for r in snapshot['relations']))

    def test_model_failure_is_reported_and_can_be_retried_next_run(self):
        with TemporaryDirectory() as root:
            self.infer.side_effect = RuntimeError('offline')
            snapshot = self.resolve(root)
            self.assertTrue(snapshot['unresolved'])
            self.infer.side_effect = None
            self.resolve(root)
            self.assertEqual(self.infer.call_count, 2)

    def test_batch_collision_literals_are_normalized(self):
        self.assertEqual(literal("'ABC'"), literal("'abc'"))
        self.assertIsNone(literal('lower(x)'))

    def test_missing_migration_is_actionable_before_inference(self):
        from tools.direct_environment import DirectEnvironment
        env = DirectEnvironment()
        env.query = Mock(return_value='false')
        with self.assertRaisesRegex(Exception, 'tools.install_data_control'):
            env.require_relation_policy()

    def test_generic_naming_includes_non_id_business_key_columns(self):
        catalog = copy.deepcopy(CATALOG)
        catalog['invoice']['columns']['actor_code'] = {'type': 'text'}
        with TemporaryDirectory() as root:
            snapshot = self.resolve(root, catalog=catalog)
        relation = next(r for r in snapshot['relations'] if r['column'] == 'actor_code')
        self.assertEqual((relation['target_table'], relation['target_column']), ('actor', 'code'))

    def test_runtime_rejects_changed_configuration_without_installing_old_snapshot(self):
        from tools.direct_environment import DirectEnvironment
        from tools.logical_relations import fingerprint
        env = DirectEnvironment()
        env.planning_catalog = Mock(return_value=CATALOG)
        expected = {'catalog_hash': fingerprint(CATALOG), 'relations': []}
        env.query = Mock(return_value=json.dumps(dict(expected, relations=[dict(RELATION, enabled=False)])))
        with self.assertRaisesRegex(ValueError, '重新预处理'):
            env.validate_relations(expected)
        self.assertFalse(any('configure_relations' in call.args[0] for call in env.query.call_args_list))

    def test_unique_metadata_checks_type_collation_and_operator_class(self):
        from tools.direct_environment import DirectEnvironment
        env = DirectEnvironment()
        env.relation_snapshot = {}
        env.query = Mock(return_value='[]')
        env.foreign_keys = Mock(return_value=[])
        env.named_parents = Mock(return_value={})
        env.scope_metadata({'actor'})
        sql = env.query.call_args_list[0].args[0]
        self.assertIn('collisdeterministic', sql)
        self.assertIn('i.indcollation', sql)
        self.assertIn('opcdefault', sql)
        self.assertIn('a.atttypid IN', sql)

    def test_non_id_parent_matches_setup_collision_without_row_locks(self):
        metadata = {'actor': {'parents': {}, 'unique': [['id'], ['code']]},
                    'invoice': {'parents': {'created_by_id': 'actor'}, 'unique': [['id']],
                                'parent_keys': {'created_by_id': 'code'}}}
        from workflow.resource_analysis import collision_tags
        def document(table, values):
            return {'document_id': table, 'target_conditions': [], 'sql_plan': {
                'scope_metadata': metadata, 'sql_footprint': {'writes': [{'table': table, 'values': values}]}}}
        child = document('invoice', {'id': '2', 'created_by_id': "'ABC'"})
        for code, expected in [("'abc'", {'actor': {'actor'}}), ("'XYZ'", {})]:
            parent = document('actor', {'id': '10', 'code': code})
            self.assertEqual(collision_tags([child, parent]), expected)

    def test_same_catalog_different_database_gets_different_cache(self):
        from tools.direct_environment import DirectEnvironment
        from config import Chat2DBConfig
        left, right = DirectEnvironment(), DirectEnvironment()
        left.connect = Mock(return_value=Mock(config=Chat2DBConfig(data_source_id=1, database_name='one')))
        right.connect = Mock(return_value=Mock(config=Chat2DBConfig(data_source_id=2, database_name='two')))
        self.assertNotEqual(left.relation_cache_path(), right.relation_cache_path())

    def test_uncertain_model_mapping_does_not_bypass_ownership_guard(self):
        from tools.direct_environment import DirectEnvironment
        from schemas import RunContext
        env = DirectEnvironment()
        env.ensure = Mock(return_value={})
        env.foreign_keys = Mock(return_value=[])
        env.relation_snapshot = {}
        env.query = Mock()
        context = RunContext('11111111-1111-4111-8111-111111111111', 'case', Path('.'))
        with self.assertRaisesRegex(ValueError, '无法核验'):
            env.validate_worker_row('user_account', {'id': '1', 'created_by_id': '1'}, context=context)
        env.query.assert_not_called()

    def test_unresolved_non_id_relation_is_guarded_and_exclusive(self):
        from tools.direct_environment import DirectEnvironment
        from workflow.resource_analysis import compile_resources
        from schemas import RunContext
        env = DirectEnvironment()
        env.ensure = Mock(return_value={})
        env.foreign_keys = Mock(return_value=[])
        env.relation_snapshot = {'relations': [], 'unresolved': [
            {'table': 'invoice', 'column': 'actor_code', 'required': True, 'reason': 'ambiguous'}]}
        context = RunContext('11111111-1111-4111-8111-111111111111', 'case', Path('.'))
        with self.assertRaisesRegex(ValueError, '无法核验'):
            env.validate_worker_row('invoice', {'id': '2', 'actor_code': "'ABC'"}, context=context)
        resources, _ = compile_resources({'resource_intent': [{'key': 'main'}]},
            [{'key': 'main', 'kind': 'invoice', 'scope': 'TABLE', 'mode': 'READ', 'row_id': None}],
            {'writes': [{'table': 'invoice', 'values': {'id': '2', 'actor_code': "'ABC'"}}]},
            {'invoice': {'parents': {}, 'unique': [['id']], 'unresolved_columns': ['actor_code']}})
        self.assertTrue(resources['exclusive'])

    def test_exclusion_constraints_cause_explicit_table_fallback(self):
        from tools.direct_environment import DirectEnvironment
        from workflow.resource_analysis import compile_resources
        env = DirectEnvironment()
        env.relation_snapshot = {}
        env.foreign_keys = Mock(return_value=[])
        env.named_parents = Mock(return_value={})
        env.query = Mock(side_effect=['[]', '[{"table":"actor","name":"email_excl","definition":"EXCLUDE email"}]'])
        metadata = env.scope_metadata({'actor'})
        resources, notes = compile_resources({'resource_intent': [{'key': 'a'}]},
            [{'key': 'a', 'kind': 'actor', 'scope': 'TABLE', 'mode': 'WRITE', 'row_id': None}], None, metadata)
        self.assertFalse(resources['exclusive'])
        self.assertIn('actor', resources['exclusive_tags'])
        self.assertTrue(any('email_excl' in note for note in notes))
