import json
import unittest
from unittest.mock import Mock
from uuid import uuid4

from adapters import load_platform
from tools.chat2db_cli import Chat2DBCLI
from tools.planning_ids import PlanningIDs
from workflow.group_planning import GroupPlanning
from workflow.planning_corrections import apply_corrections, corrected_analysis, revised_dependencies


class PlanningCorrectionsTests(unittest.TestCase):
    def test_split_keeps_independent_targets_without_restarting_allocator(self):
        docs = [dict(document_id=m, target_conditions=[dict(kind='child', scope='ROW', key='target',
                     row_id=row, binding=False)]) for m, row in [('a', '101'), ('b', '102')]]
        layers = [dict(members=['a', 'b'], base_scene='parent > child')]
        with self.assertRaisesRegex(ValueError, '独立目标'):
            GroupPlanning(docs, layers, load_platform('generic'))
        for doc in docs:
            doc['target_conditions'][0]['kind'] = 'item'
        group = GroupPlanning(docs, layers, load_platform('generic'))
        env = Mock()
        ids = PlanningIDs(env, str(uuid4()), {}, {'101', '102'}, group.targets, group=group)
        ids.issued['parent'] = ['20']
        cli = Chat2DBCLI(config=Mock(), environment=env, id_allocator=ids)
        self.assertEqual([t['row_id'] for t in group.targets], ['101', '102'])
        result = cli.run(['split-shared', 'b', 'child', '原文要求修改子记录', '--json'])['data']
        self.assertEqual(result['layers'][0]['base_scene'], 'parent')
        self.assertEqual(result['targets']['b']['target'], '102')
        self.assertIn(('item', '102'), ids.targets)
        self.assertEqual(ids.snapshot(), {'parent': ['20']})
        self.assertEqual(layers[0]['base_scene'], 'parent > child')
        with self.assertRaises(ValueError):
            cli.run(['split-shared', 'b', 'parent', '无共享祖先', '--json'])
        self.assertEqual(group.layers[0]['base_scene'], 'parent')

    def test_requirements_and_path_replace_initial_values_together(self):
        initial = dict(scene=dict(base_scene='root', can_share_base=False, login_tables=['child'],
                                  shared_states=[], data_requirements='原始条件'))
        changes = [dict(field=k, value=v, reason='已核实') for k, v in
                   [('data_requirements', '新条件'), ('base_scene', 'root>child'),
                    ('can_share_base', True), ('login_tables', [])]]
        result = corrected_analysis(initial, changes, {'root': {}, 'child': {}})
        self.assertEqual(result['scene']['data_requirements'], '新条件')
        self.assertEqual(result['scene']['base_scene'], 'root > child')
        self.assertEqual(result['initial_scene'], initial['scene'])
        self.assertEqual(result['corrections'][0]['previous'], '原始条件')
        for reason in (' ', None, 1):
            with self.assertRaises(ValueError):
                corrected_analysis(initial, [dict(changes[0], reason=reason)], {})

    def test_dependency_replacement_and_cycle_detection(self):
        edges = [dict(before='a', after='b', reason='original')]
        change = dict(field='dependencies', value=['b'], reason='必须使用结果')
        self.assertRaises(ValueError, revised_dependencies, {'a', 'b'}, edges, {'a': change})
        self.assertRaises(ValueError, revised_dependencies, {'a'}, [], {'a': change})
        updated = revised_dependencies({'a', 'b'}, edges, {'a': change, 'b': dict(change, value=[])})
        self.assertEqual(updated, [dict(before='b', after='a', reason=change['reason'])])
        self.assertEqual(edges[0]['before'], 'a')

    def test_malformed_or_foreign_corrections_are_rejected(self):
        from tools.opencode_sql import OpenCodeSQLGenerator
        answer = OpenCodeSQLGenerator._parse_answer(
            '{"status":"READY","reason":"ready","setupSql":"","teardownSql":"","expectedSetupRows":0,'
            '"uiAccess":{},"corrections":[{"field":"data_requirements","value":"inspect","reason":"source"}]}')
        change = answer['corrections'][0]
        item = dict(document_id='a', analysis=dict(scene=dict(base_scene='', login_tables=[], shared_states=[])))
        for entry in [dict(change, document_id='b'), dict(change, document_id='a', reason=''),
                      dict(change, document_id='a', field='other')]:
            with self.subTest(entry=entry), self.assertRaises(ValueError):
                apply_corrections([item], {'corrections': [entry]}, {}, Mock(changes=[], platform=load_platform('generic')))

    def test_split_and_equivalent_response_record_one_normalized_change(self):
        docs = [dict(document_id=m, target_conditions=[], analysis=dict(scene=dict(
            base_scene='root > middle > child', login_tables=[], data_requirements='', can_share_base=True, shared_states=[]))) for m in 'ab']
        group = GroupPlanning(docs, [dict(members=list('ab'), base_scene='root > middle > child')],
                              load_platform('generic'))
        group.split('a', 'child', '修改子记录')
        plan = dict(corrections=[dict(group.changes[0], value=' root>middle ')])
        apply_corrections(list(group.docs.values()), plan, {'root': {}, 'middle': {}}, group)
        records = group.docs['a']['analysis']['corrections']
        self.assertEqual([r['value'] for r in records], ['root > middle'])

    def test_host_reassigns_targets_and_protects_bound_ids(self):
        env = Mock()
        env.target_occupied.return_value = False
        key = str(uuid4())
        fixed = dict(key='t1', scope='ROW', binding=True, row_id='5', kind='item', case_ids=['s#1'])
        doc = dict(document_id=key, case_ids=['s#1'], analysis=dict(resource_intent=[fixed]), target_conditions=[fixed])
        ids = PlanningIDs(env, key, {'item': dict(primary_key=['id'], id_type='int8')}, {'5'}, [fixed], document=doc)
        with self.assertRaises(ValueError):
            ids.revise_targets(key, [], '删除绑定')
        first = dict(scope='ROW', binding=True, row_id='5', kind='item', case_ids=[1])
        second = dict(first, binding=False, row_id=None)
        cli = Chat2DBCLI(config=Mock(), environment=env, id_allocator=ids)
        result = cli.run(['revise-targets', key, json.dumps([first, second]), '另一独立目标', '--json'])['data']
        self.assertNotEqual(result['targets'][key]['t2'], '5')
        self.assertEqual(doc['analysis']['initial_resource_intent'], [fixed])
        self.assertEqual(doc['analysis']['corrections'][0]['reason'], '另一独立目标')

    def test_nested_split_retains_unaffected_ancestors(self):
        layers = [dict(members=list('abc'), base_scene='root'),
                  dict(members=list('ab'), base_scene='root > child')]
        docs = [dict(document_id=m, target_conditions=[]) for m in 'abc']
        group = GroupPlanning(docs, layers, load_platform('generic'))
        group.split('a', 'child', '修改子记录')
        self.assertEqual(group.layers, layers[:1])
        self.assertEqual(group.shared, {('root', frozenset('abc'))})

    def test_state_replacement_preserves_original(self):
        original = dict(scene=dict(data_requirements='', shared_states=[], login_tables=[], base_scene='parent', can_share_base=True))
        state = dict(key='parent', mode='stable', impact='global', reason='集合数量决定验收结果')
        changes = [dict(field='shared_states', value=[state], reason='验收要求总数固定')]
        result = corrected_analysis(original, changes, {'parent': {}})
        self.assertEqual(original['scene']['shared_states'], [])
        self.assertEqual(result['scene']['shared_states'], [state])
        cleared = corrected_analysis(result, [dict(changes[0], value=[])], {'parent': {}})
        self.assertEqual(cleared['scene']['shared_states'], [])
        with self.assertRaises(ValueError):
            corrected_analysis(original, [dict(field='base_scene', value='another', reason='未知表')], {})
