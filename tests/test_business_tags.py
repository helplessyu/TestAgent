import unittest

from runtime.resource_locks import conflicts, conflict_reasons, ResourceOccupancy, tag_resources
from workflow.resource_analysis import compile_resources


class BusinessTagTests(unittest.TestCase):
    def test_collection_keys_match_all_effects_without_guessing_aliases(self):
        for table in ('board', 'board_list', 'user_account', 'orders'):
            reader = tag_resources([{'key': table, 'mode': 'stable'}])
            for field in ('setup', 'cleanup', 'runtime'):
                with self.subTest(table=table, field=field):
                    self.assertTrue(conflicts(reader, tag_resources(**{field: [table]})))
                    self.assertFalse(conflicts(reader, tag_resources(**{field: [table + '_list']})))

    def test_matrix_matches_service_in_both_directions(self):
        def tag(mode, value=None):
            return tag_resources([{'key': 'user_account', 'mode': mode, 'value': value}])
        stable, change = tag('stable'), tag('modify')
        setup = dict(tag_resources(), setup_tags=['user_account'])
        cleanup = dict(tag_resources(), cleanup_tags=['user_account'])
        runtime = dict(tag_resources(), runtime_tags=['user_account'])
        required = tag('require', False)
        for left, right, blocked in [
                (stable, stable, False), (stable, change, True), (change, change, True),
                (required, tag('require', 0), True), (required, tag('require', False), False),
                (required, change, True), (stable, required, False),
                (setup, setup, False), (setup, cleanup, False), (setup, runtime, False),
                (stable, setup, True), (stable, cleanup, True), (stable, runtime, True),
                (change, dict(tag_resources(), observed_tags=['user_account']), True),
                (change, dict(tag_resources(), runtime_tags=['board']), False),
                (tag_resources([{'key': 'global', 'mode': 'modify'}]), tag_resources(), True)]:
            for a, b in ((left, right), (right, left)):
                with self.subTest(a=a, b=b):
                    self.assertEqual(conflicts(a, b), blocked)
                    self.assertEqual(bool(conflict_reasons(a, b)), blocked)
                    index = ResourceOccupancy()
                    index.add(a)
                    self.assertEqual(index.conflicts(b), blocked)
                    index.remove(a)
                    self.assertFalse(index.conflicts(b))

    def test_private_setup_keeps_catalog_name_without_serializing_other_setups(self):
        fp = {'writes': [{'table': 'user_account', 'values': {'id': '42'}}],
              'cleanup_tables': ['user_account', 'unused']}
        target = {'key': 'login', 'kind': 'user_account', 'scope': 'ROW', 'binding': False,
                  'row_id': '42', 'mode': 'READ'}
        analysis = {'resource_intent': [target], 'scene': {'shared_states': []}}
        locks, _ = compile_resources(analysis, [target], fp, {'user_account': {}},
                                     platform='4gaboards', setup_tables=['user_account'])
        self.assertEqual(locks['setup_tags'], ['user_account'])
        self.assertEqual(locks['cleanup_tags'], ['user_account'])
        self.assertFalse(conflicts(locks, locks))
        stable = tag_resources([{'key': 'user_account', 'mode': 'stable'}])
        self.assertTrue(conflicts(stable, locks))
        self.assertIn('user_account', str(conflict_reasons(stable, locks)))

    def test_ui_only_shared_state_is_enforced_without_sql(self):
        analysis = {'scope_phase': 'SQL_AGENT_FINAL', 'resource_intent': [],
                    'access': {'reads': [], 'writes': [], 'unknown': []},
                    'scene': {'shared_states': [{'key': 'registration_enabled', 'mode': 'require',
                                                 'value': False, 'reason': '关闭注册'}]}}
        locks, _ = compile_resources(analysis, [], None, {})
        self.assertEqual(locks['required_states'], {'registration_enabled': False})
        self.assertFalse(locks['exclusive'])
