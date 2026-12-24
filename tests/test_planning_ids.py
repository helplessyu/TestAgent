import unittest
from unittest.mock import Mock

from tools.planning_ids import PlanningIDs


class PlanningIDTests(unittest.TestCase):
    def allocator(self, document='00000000-0000-4000-8000-000000000001', reserved=None, targets=()):
        env = Mock()
        env.table_structure.return_value = {'columns': [{'name': 'id', 'type': 'int8',
                                                        'identity': 'NO', 'generated': 'NEVER'}]}
        env.occupied_ids.return_value = set()
        catalog = {'membership': {'primary_key': ['id'], 'id_type': 'int8'}}
        return PlanningIDs(env, document, catalog, reserved if reserved is not None else set(), targets), env

    def test_batch_reserves_across_tables_and_reuses_shared_parent(self):
        a, env = self.shared_allocator()
        a.catalog['role'] = a.catalog['membership']
        a.reserved.add('1')
        env.occupied_ids.side_effect = lambda table, ids: set(ids) & {'2'}
        result = a.allocate_many({'preferences': 1, 'membership': 2, 'role': 1})
        self.assertEqual(result['preferences']['reuse_parent'], 'membership')
        self.assertEqual(result['preferences']['ids'], [])
        self.assertEqual(a.snapshot(), {'membership': ['3', '4'], 'role': ['5']})
        self.assertEqual(a.allocate('membership', 1)['ids'], ['6'])
        a.validate({'writes': [dict(table=t, values=dict(id='3')) for t in ('membership', 'preferences')]})
        self.assertEqual(a.shared_snapshot()['preferences']['ids'], ['3'])

    def test_failed_batch_preserves_prior_allocations_and_cursors(self):
        a, env = self.allocator()
        a.catalog['role'] = a.catalog['membership']
        a.allocate('membership', 1)
        env.occupied_ids.side_effect = [set(), {'unexpected'}]
        with self.assertRaises(ValueError):
            a.allocate_many({'membership': 2, 'role': 1})
        self.assertEqual(a.snapshot(), {'membership': ['1']})
        self.assertEqual(a.reserved, {'1'})
        self.assertEqual(a.cursors, {'membership': 2})
        env.occupied_ids.side_effect = None
        self.assertEqual(a.allocate_many({'membership': 1})['membership']['ids'], ['2'])

    def test_batch_checks_combined_quota_before_issuing(self):
        a, env = self.allocator()
        a.catalog['role'] = a.catalog['membership']
        a.issued['membership'] = ['1'] * 4999
        with self.assertRaisesRegex(ValueError, '5000'):
            a.allocate_many({'membership': 1, 'role': 1})
        env.occupied_ids.assert_not_called()

    def test_large_requests_keep_total_limit_and_skip_occupied_ids(self):
        allocator, env = self.allocator()
        env.occupied_ids.side_effect = lambda table, ids: set(ids) & {'2'}
        issued = [i for _ in range(5) for i in allocator.allocate('membership', 1000)['ids']]
        self.assertTrue(all(len(call.args[1]) <= 200 for call in env.occupied_ids.call_args_list))
        self.assertEqual(len(set(issued)), 5000)
        self.assertNotIn('2', issued)
        with self.assertRaisesRegex(ValueError, '5000'):
            allocator.allocate('membership', 1)

    def test_shared_reservations_skip_primary_targets_and_database_rows(self):
        reserved = {'1'}
        a, env = self.allocator(reserved=reserved)
        env.occupied_ids.side_effect = lambda table, ids: set(ids) & {'2'}
        first = a.allocate('membership', 2)['ids']
        b, _ = self.allocator('00000000-0000-4001-8000-000000000001', reserved=reserved)
        second = b.allocate('membership', 2)['ids']
        self.assertEqual(first, ['3', '4'])
        self.assertFalse(set(first) & set(second))
        self.assertTrue(set(first + second) <= reserved)

    def test_identity_always_and_unsupported_keys_keep_default_fallback(self):
        a, env = self.allocator()
        env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'YES',
                        'identity_generation': 'ALWAYS', 'generated': 'NEVER'}]}
        self.assertFalse(a.allocate('membership', 1)['supported'])
        a.validate({'writes': [{'table': 'membership', 'values': {}, 'count': 1}]})
        env.occupied_ids.assert_not_called()

    def test_supported_values_must_use_ids_issued_for_the_same_table(self):
        a, _ = self.allocator()
        issued = a.allocate('membership', 1)['ids'][0]
        a.validate({'writes': [{'table': 'membership', 'values': {'id': issued}, 'count': 1}]})
        for values in ({}, {'id': '999'}, {'id': 'default'}):
            with self.subTest(values=values), self.assertRaisesRegex(ValueError, 'allocate-ids'):
                a.validate({'writes': [{'table': 'membership', 'values': values, 'count': 1}]})

    def test_batch_generation_still_uses_table_fallback(self):
        a, env = self.allocator()
        a.validate({'writes': [{'table': 'membership', 'values': {}, 'count': 100}]})
        env.occupied_ids.assert_not_called()

    def test_integer_bounds_and_invalid_requests(self):
        a, env = self.allocator()
        a.catalog['membership']['id_type'] = 'int2'
        ids = a.allocate('membership', 2)['ids']
        self.assertTrue(all(0 < int(value) <= 32767 for value in ids))
        for table, count in [('missing', 1), ('membership', 0), ('membership', True), ('membership', 1001)]:
            with self.subTest(table=table, count=count), self.assertRaises(ValueError):
                a.allocate(table, count)

    def test_confirmed_allocator_and_explicit_host_ids_avoid_tag_exclusivity(self):
        from workflow.resource_analysis import compile_resources
        from runtime.resource_locks import conflicts, tag_resources
        scopes, automatic, unknown = [], [], []
        reserved = set()
        for document, board in [('00000000-0000-4000-8000-000000000001', '10'),
                                ('00000000-0000-4001-8000-000000000001', '20')]:
            allocator, _ = self.allocator(document, reserved)
            identity = allocator.allocate('membership', 1)['ids'][0]
            target = {'key': 'board', 'kind': 'board', 'scope': 'ROW', 'mode': 'READ',
                      'binding': True, 'row_id': board}
            analysis = {'resource_intent': [target], 'access': {'unknown': [], 'writes': []}}
            meta = {'board': {}, 'membership': {'id_allocator': True, 'unique': [['id']]}}
            unknown_meta = {'board': {}, 'membership': {'id_allocator': False, 'unique': [['id']]}}
            for identities, current_meta, result in [({}, meta, automatic),
                                                     ({'id': identity}, meta, scopes),
                                                     ({}, unknown_meta, unknown)]:
                footprint = {'writes': [{'table': 'membership', 'values': identities, 'count': 1}]}
                result.append(compile_resources(analysis, [target], footprint, current_meta)[0])
        self.assertFalse(conflicts(*automatic))
        self.assertFalse(conflicts(*scopes))
        self.assertTrue(conflicts(*unknown))
        self.assertTrue(all('membership' not in r['exclusive_tags'] for r in scopes + automatic))
        self.assertTrue(conflicts(automatic[0], tag_resources(stable=['membership'])))

    def test_default_identity_allows_explicit_ids_and_primary_targets_are_preserved(self):
        target = {'kind': 'membership', 'scope': 'ROW', 'row_id': '77'}
        a, env = self.allocator(targets=[target])
        env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'YES',
                        'identity_generation': 'BY DEFAULT', 'generated': 'NEVER'}]}
        self.assertTrue(a.allocate('membership', 1)['supported'])
        a.validate({'writes': [{'table': 'membership', 'values': {'id': '77'}, 'count': 1}]})

    def test_host_occupancy_query_is_batched_and_rejects_unsafe_inputs(self):
        from tools.direct_environment import DirectEnvironment
        env = DirectEnvironment()
        env.query = Mock(return_value='["2"]')
        self.assertEqual(env.occupied_ids('membership', ['1', '2']), {'2'})
        env.query.assert_called_once()
        self.assertIn('WHERE id IN (1,2)', env.query.call_args.args[0])
        for table, ids in [('membership;DELETE', ['1']), ('membership', ['1;SELECT']), ('membership', [])]:
            with self.subTest(table=table, ids=ids), self.assertRaises(ValueError):
                env.occupied_ids(table, ids)

    def test_ids_cannot_be_borrowed_by_a_different_table(self):
        a, _ = self.allocator()
        a.catalog['other_membership'] = a.catalog['membership']
        issued = a.allocate('membership', 1)['ids'][0]
        with self.assertRaisesRegex(ValueError, 'allocate-ids'):
            a.validate({'writes': [{'table': 'other_membership', 'values': {'id': issued}, 'count': 1}]})

    def shared_allocator(self, source='physical'):
        a, env = self.allocator(targets=[{'kind': 'membership', 'scope': 'ROW', 'row_id': '77'}])
        child = {'primary_key': ['id'], 'id_type': 'int8'}
        if source == 'physical':
            child['foreign_keys'] = [{'columns': ['id'], 'schema': 'public',
                                      'table': 'membership', 'keys': ['id']}]
        if source == 'logical':
            env.relation_snapshot = {'relations': [{'table': 'preferences', 'column': 'id',
                'target_table': 'membership', 'target_column': 'id', 'enabled': True}]}
        catalog = dict(a.catalog, preferences=child)
        return PlanningIDs(env, '00000000-0000-4000-8000-000000000001', catalog, {'77'},
                           [{'kind': 'membership', 'scope': 'ROW', 'row_id': '77'}]), env

    def test_shared_primary_key_reuses_same_candidate_parent_identity(self):
        for source in ('physical', 'logical'):
            a, env = self.shared_allocator(source)
            footprint = {'writes': [
                {'table': 'membership', 'values': {'id': '77'}, 'count': 1},
                {'table': 'preferences', 'values': {'id': '77'}, 'count': 1}]}
            with self.subTest(source=source):
                a.validate(footprint)
                env.occupied_ids.assert_called_once_with('preferences', ['77'])
                self.assertEqual(a.shared_snapshot(), {'preferences': {'parent': 'membership', 'ids': ['77']}})

    def test_shared_child_cannot_allocate_unrelated_identity(self):
        a, env = self.shared_allocator()
        result = a.allocate('preferences', 1)
        self.assertFalse(result['supported'])
        self.assertEqual(result['reuse_parent'], 'membership')
        self.assertEqual(a.snapshot(), {})
        env.occupied_ids.assert_not_called()

    def test_shared_key_requires_new_parent_matching_id_and_empty_child(self):
        parent = {'table': 'membership', 'values': {'id': '77'}, 'count': 1}
        child = {'table': 'preferences', 'values': {'id': '77'}, 'count': 1}
        for rows, occupied in [([child], set()), ([child, parent], set()),
                               ([parent, dict(child, values={'id': '78'})], set()),
                               ([parent, child], {'77'})]:
            a, env = self.shared_allocator()
            env.occupied_ids.return_value = occupied
            with self.subTest(rows=rows, occupied=occupied), self.assertRaises(ValueError):
                a.validate({'writes': rows})

    def test_4gaboards_preferences_use_platform_shared_key_without_physical_fk(self):
        from adapters import load_platform
        a, env = self.allocator()
        env.platform = load_platform('4gaboards')
        catalog = {t: {'primary_key': ['id'], 'id_type': 'int8', 'foreign_keys': []}
                   for t in ('user_account', 'user_prefs')}
        ids = PlanningIDs(env, '00000000-0000-4000-8000-000000000001', catalog, {'77'},
                          [{'kind': 'user_account', 'scope': 'ROW', 'row_id': '77'}])
        ids.validate({'writes': [{'table': 'user_account', 'values': {'id': '77'}, 'count': 1},
                                 {'table': 'user_prefs', 'values': {'id': '77'}, 'count': 1}]})
        self.assertEqual(ids.shared_snapshot()['user_prefs']['parent'], 'user_account')

    def test_shared_primary_key_can_reuse_auxiliary_parent_id(self):
        a, env = self.shared_allocator()
        a.targets.clear()
        number = a.allocate('membership', 1)['ids'][0]
        a.validate({'writes': [{'table': 'membership', 'values': {'id': number}, 'count': 1},
                              {'table': 'preferences', 'values': {'id': number}, 'count': 1}]})
        self.assertEqual(a.shared_snapshot()['preferences']['ids'], [number])

    def test_child_target_does_not_bypass_shared_parent_identity_check(self):
        a, _ = self.shared_allocator()
        a.targets.add(('preferences', '78'))
        with self.assertRaisesRegex(ValueError, '共享主键'):
            a.validate({'writes': [{'table': 'membership', 'values': {'id': '77'}, 'count': 1},
                                  {'table': 'preferences', 'values': {'id': '78'}, 'count': 1}]})

    def test_disabled_logical_relation_cannot_authorize_cross_table_reuse(self):
        a, env = self.shared_allocator('logical')
        env.relation_snapshot['relations'][0]['enabled'] = False
        a = PlanningIDs(env, '00000000-0000-4000-8000-000000000001', a.catalog, {'77'},
                        [{'kind': 'membership', 'scope': 'ROW', 'row_id': '77'}])
        with self.assertRaisesRegex(ValueError, 'allocate-ids'):
            a.validate({'writes': [{'table': 'membership', 'values': {'id': '77'}, 'count': 1},
                                  {'table': 'preferences', 'values': {'id': '77'}, 'count': 1}]})

    def test_primary_targets_share_id_even_when_child_appears_first(self):
        from workflow.resource_analysis import allocate_targets
        targets = [{'key': key, 'kind': kind, 'scope': 'ROW', 'binding': False, 'row_id': None}
                   for key, kind in [('prefs', 'preferences'), ('user', 'membership')]]
        allocated = allocate_targets('00000000-0000-4000-8000-000000000001',
            {'resource_intent': targets}, shared_parents={'preferences': 'membership'},
            occupied=lambda table, identity: table == 'preferences' and identity == '1')
        self.assertEqual([t['row_id'] for t in allocated], ['2', '2'])

    def test_extra_child_targets_get_empty_parent_ids_and_can_create_parents(self):
        from workflow.resource_analysis import allocate_targets
        targets = [{'key': key, 'kind': kind, 'scope': 'ROW', 'binding': False, 'row_id': None}
                   for key, kind in [('user', 'membership'), ('p1', 'preferences'),
                                     ('p2', 'preferences'), ('p3', 'preferences')]]
        checked = []
        def occupied(table, identity):
            checked.append((table, identity))
            return table == 'membership' and identity == '2'
        allocated = allocate_targets('00000000-0000-4000-8000-000000000001',
            {'resource_intent': targets}, shared_parents={'preferences': 'membership'}, occupied=occupied)
        prefs = [t['row_id'] for t in allocated if t['kind'] == 'preferences']
        self.assertEqual(prefs, ['1', '3', '4'])
        self.assertEqual(allocated[0]['row_id'], prefs[0])
        a, env = self.shared_allocator()
        a = PlanningIDs(env, '00000000-0000-4000-8000-000000000001', a.catalog, set(prefs), allocated)
        self.assertEqual(a.implicit_parents, {'membership': ['3', '4']})
        a.validate({'writes': [{'table': 'membership', 'values': {'id': n}, 'count': 1} for n in prefs]
                              + [{'table': 'preferences', 'values': {'id': n}, 'count': 1} for n in prefs]})
        for n in prefs:
            self.assertIn(('membership', n), checked)
            self.assertIn(('preferences', n), checked)

    def test_multiple_parents_require_explicit_pairing_instead_of_order_guess(self):
        from workflow.resource_analysis import allocate_targets
        targets = [{'key': key, 'kind': kind, 'scope': 'ROW', 'binding': False, 'row_id': None}
                   for key, kind in [('a', 'membership'), ('b', 'membership'), ('prefs', 'preferences')]]
        with self.assertRaisesRegex(ValueError, 'parent_key'):
            allocate_targets('00000000-0000-4000-8000-000000000001', {'resource_intent': targets},
                             shared_parents={'preferences': 'membership'})
        targets[-1]['parent_key'] = 'b'
        allocated = allocate_targets('00000000-0000-4000-8000-000000000001', {'resource_intent': targets},
                                     shared_parents={'preferences': 'membership'})
        self.assertEqual(allocated[-1]['row_id'], allocated[1]['row_id'])
        self.assertNotEqual(allocated[-1]['row_id'], allocated[0]['row_id'])

    def test_explicit_shared_ids_are_preserved_and_conflicting_bindings_rejected(self):
        from workflow.resource_analysis import allocate_targets
        targets = [{'key': 'u', 'kind': 'membership', 'scope': 'ROW', 'binding': True, 'row_id': '77'},
                   {'key': 'p', 'kind': 'preferences', 'scope': 'ROW', 'binding': False, 'row_id': None}]
        allocated = allocate_targets('00000000-0000-4000-8000-000000000001', {'resource_intent': targets},
                                     shared_parents={'preferences': 'membership'}, occupied=lambda *args: False)
        self.assertEqual([t['row_id'] for t in allocated], ['77', '77'])
        with self.assertRaises(ValueError):
            allocate_targets('00000000-0000-4000-8000-000000000001', {'resource_intent': targets},
                             shared_parents={'preferences': 'membership'}, occupied=lambda *args: True)
        targets[1].update(binding=True, row_id='78', parent_key='u')
        with self.assertRaises(ValueError):
            allocate_targets('00000000-0000-4000-8000-000000000001', {'resource_intent': targets},
                             shared_parents={'preferences': 'membership'})
