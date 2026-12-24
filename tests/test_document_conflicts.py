import unittest
from unittest.mock import Mock
import json

from workflow.resource_analysis import allocate_targets, compile_resources, recommend_order, protect_collisions
from runtime.resource_locks import conflicts, tag_resources
from contracts.document_scope import resource_intent, access_unknown
from schemas import ScenarioDocument, ScenarioCase
from tools.scenario_evaluator import ScenarioEvaluator
from tools.model_client import ModelClient
from exceptions import IntegrationError


def intent(kind='board', binding=False, value=None, mode='READ', key='main', scope='ROW'):
    return {'key': key, 'kind': kind, 'binding': binding, 'scope': scope, 'row_id': value, 'mode': mode, 'requirements': []}


def analysis(*resources):
    return {'resource_intent': list(resources), 'access': {'reads': [], 'writes': [], 'unknown': []}}


META = {
    'board': {'parents': {'project_id': 'project', 'created_by_id': 'user_account'}, 'unique': [['id']]},
    'list': {'parents': {'board_id': 'board'}, 'unique': [['id']]},
    'card': {'parents': {'list_id': 'list', 'board_id': 'board'}, 'unique': [['id']], 'id_allocator': True},
    'user_account': {'parents': {'created_by_id': 'user_account'}, 'unique': [['id'], ['username'], ['email']]},
    'project': {'parents': {}, 'unique': [['id']]},
}


class DocumentResourceTests(unittest.TestCase):
    def test_generic_target_states_do_not_affect_allocation_or_trigger_conflict_analysis(self):
        from unittest.mock import patch
        targets = []
        for state in ('空订单', '订单已有多条明细'):
            item = intent(kind='orders')
            item['requirements'] = [state]
            with patch('workflow.resource_analysis.conflict_reasons', side_effect=AssertionError('allocation only')):
                targets.append(allocate_targets('00000000-0000-4000-8000-000000000001', analysis(item),
                    occupied=lambda table, identity: identity == '1')[0])
        self.assertEqual([item['row_id'] for item in targets], ['2', '2'])
        self.assertEqual(targets[0]['requirements'], ['空订单'])
        fixed = intent(kind='orders', binding=True, value='42')
        self.assertEqual(allocate_targets('00000000-0000-4000-8000-000000000001', analysis(fixed),
                                         occupied=lambda *_: True)[0]['row_id'], '42')

    def test_generic_tables_compile_without_inferred_parent_write_domains(self):
        target = intent(kind='orders', value='10', mode='WRITE')
        fp = {'writes': [{'table': 'orders', 'values': {'id': '10', 'customer_id': '7'}, 'count': 1}],
              'cleanup_tables': ['orders']}
        metadata = {'orders': {'parents': {'customer_id': 'customers'}, 'unique': [['id']]}}
        locks, notes = compile_resources(analysis(target), [target], fp, metadata)
        self.assertFalse(locks['exclusive'], notes)
        self.assertEqual(locks['setup_tags'], ['orders'])
        self.assertEqual(locks['observed_tags'], ['customers'])
        collection = intent(kind='orders', scope='TABLE')
        reader, _ = compile_resources(analysis(collection), [collection], None, metadata)
        self.assertEqual(reader['observed_tags'], ['orders'])
        self.assertFalse(conflicts(locks, reader))
        self.assertTrue(conflicts(reader, tag_resources(protected=['orders'])))
        another = intent(kind='orders', value='11', mode='WRITE')
        other_fp = {'writes': [{'table': 'orders', 'values': {'id': '11', 'customer_id': '7'}, 'count': 1}],
                    'cleanup_tables': ['orders']}
        other, _ = compile_resources(analysis(another), [another], other_fp, metadata)
        self.assertFalse(conflicts(locks, other))

    def test_empty_setup_cleanup_tables_do_not_expand_locks_to_ui_tables(self):
        target = intent(value='10')
        footprint = {'writes': [{'table': 'board', 'values': {'id': '10'}, 'count': 1}],
                     'cleanup_tables': ['board', 'session']}
        locks, notes = compile_resources(analysis(target), [target], footprint, META,
                                         setup_tables=['board'])
        self.assertFalse(locks['exclusive'], notes)
        self.assertNotIn('user_account', locks['exclusive_tags'])

    def test_unmodelled_setup_trigger_writes_remain_exclusive(self):
        target = intent(value='10')
        footprint = {'writes': [{'table': 'board', 'values': {'id': '10'}, 'count': 1}],
                     'cleanup_tables': ['board', 'session']}
        locks, _ = compile_resources(analysis(target), [target], footprint, META,
                                     setup_tables=['board', 'session'])
        self.assertTrue(locks['exclusive'])

    def test_acceptance_questions_do_not_serialize_independent_board_scopes(self):
        plans = []
        for board in ('10', '11'):
            target = intent(value=board, mode='WRITE')
            a = analysis(target)
            a['access']['unknown'] = [{'description': '标题长度限制的具体数值', 'impact': 'NONE',
                                       'tables': [], 'reason': '仅校验提示文案，不涉及持久化或接口副作用'}]
            footprint = {'writes': [{'table': 'board', 'values': {'id': board}, 'count': 1}],
                         'cleanup_tables': ['board']}
            locks, notes = compile_resources(a, [target], footprint, META)
            self.assertFalse(locks['exclusive'], notes)
            self.assertEqual(locks['runtime_tags'], ['board'])
            plans.append(locks)
        self.assertFalse(conflicts(*plans))

    def test_bounded_possible_writes_block_stable_collections_but_not_private_work(self):
        for table in ('orders', 'audit_event', 'notification'):
            target = intent(kind=table, scope='TABLE')
            a = analysis(target)
            a['access']['unknown'] = [{'description': '查看时可能更新状态', 'impact': 'WRITE',
                                       'tables': [table], 'reason': '持久化副作用未核验'}]
            locks, notes = compile_resources(a, [target], None, {table: {'unique': [['id']]}})
            self.assertFalse(locks['exclusive'], notes)
            self.assertEqual(locks['runtime_tags'], [table])
            self.assertFalse(conflicts(locks, tag_resources(observed=[table])))
            self.assertFalse(conflicts(locks, locks))
            self.assertTrue(conflicts(locks, tag_resources(stable=[table])))

    def test_unclassified_unknowns_and_unbounded_write_risks_require_exclusivity(self):
        target = intent(binding=True, value='10')
        for unknown in (['打开可能标记已读'],
                        [{'description': '未知接口副作用', 'impact': 'WRITE', 'tables': [], 'reason': '无法限定表'}],
                        [{'description': '坏分类', 'impact': 'NONE', 'tables': []}]):
            a = analysis(target)
            a['access']['unknown'] = unknown
            locks, notes = compile_resources(a, [target], None, META)
            self.assertTrue(locks['exclusive'], notes)

    def test_access_writes_cannot_disappear_when_intent_is_read_only(self):
        target = intent(binding=True, value='10')
        a = analysis(target)
        a['access']['writes'] = ['card']
        locks, notes = compile_resources(a, [target], None, META)
        self.assertIn('card', locks['runtime_tags'])
        a['access']['writes'] = ['对未映射业务对象进行写入']
        self.assertTrue(compile_resources(a, [target], None, META)[0]['exclusive'])

    def test_risk_write_tables_still_undergo_dependency_checks(self):
        target = intent(binding=True, value='10')
        a = analysis(target)
        a['access']['unknown'] = [{'description': '可能写入', 'impact': 'WRITE',
                                   'tables': ['card'], 'reason': '待核验'}]
        locks, _ = compile_resources(a, [target], None, {'card': {'unknown_dependencies': True}})
        self.assertTrue(locks['exclusive'])

    def test_unknown_contract_requires_classification_reason_and_real_tables(self):
        risk = {'description': '可能更新', 'impact': 'WRITE', 'tables': ['orders'], 'reason': '待核验'}
        self.assertEqual(access_unknown([risk], catalog={'orders': {}}), [risk])
        for invalid in ({**risk, 'tables': ['invented']}, {**risk, 'impact': 'MAYBE'},
                        {**risk, 'reason': ''}, {**risk, 'impact': 'NONE'}):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                access_unknown([invalid], catalog={'orders': {}})

    def test_initial_scope_uses_unique_row_parent_and_trims_shared_path(self):
        case = ScenarioCase('s#1', 's', 'edit', '', '', '')
        document = ScenarioDocument('s.md', 'hash', 's', 'edit', (case,))
        model = Mock()
        model.plan_document.return_value = dict(
            login_tables=[], base_scene='root > item', can_share_base=True, data_requirements='',
            resource_intent=[dict(kind='item', scope='ROW', binding=False)],
            shared_states=[dict(key='link', mode=mode, impact='self', reason=mode)
                           for mode in ('append', 'modify')])
        catalog = {t: dict(primary_key=['id'], id_type='int8') for t in ('root', 'item', 'link')}
        catalog['link']['foreign_keys'] = [dict(table='item', columns=['item_id'], keys=['id'], schema='public')]
        scene = ScenarioEvaluator(model).build_scenario_plan(document, catalog=catalog)['scene']
        self.assertEqual(scene['base_scene'], 'root')
        self.assertEqual([(s['mode'], s['container']) for s in scene['shared_states']], [('modify', 'item')])
        catalog['link']['foreign_keys'].append(dict(table='item', columns=['other_id'], keys=['id'], schema='public'))
        for keys in (catalog['link']['foreign_keys'], []):
            catalog['link']['foreign_keys'] = keys
            with self.assertRaisesRegex(IntegrationError, 'link'):
                ScenarioEvaluator(model).build_scenario_plan(document, catalog=catalog)

    def test_initial_scope_merges_duplicate_destruction_and_preserves_account_parent(self):
        from adapters import load_platform
        doc = ScenarioDocument('s.md', 'hash', 's', 'edit', (ScenarioCase('s#1', 's', 'edit', '', '', ''),))
        model = Mock()
        model.plan_document.return_value = dict(
            login_tables=['user_account'], base_scene='', can_share_base=False, data_requirements='',
            resource_intent=[dict(kind='task', scope='ROW', binding=False)],
            shared_states=[dict(key='task', mode='destroy', impact='self', reason='remove item'),
                           dict(key='task', mode='destroy', impact='container', container='task', reason='remove tree'),
                           dict(key='notification', mode='append', impact='account', container='user_account',
                                reason='notify')])
        catalog = dict(task=dict(primary_key=['id'], id_type='int8'), user_account={}, notification=dict(
            foreign_keys=[dict(table='user_account', columns=['user_id'], keys=['id'], schema='public')]))
        result = ScenarioEvaluator(model, platform=load_platform('4gaboards')).build_scenario_plan(doc, catalog=catalog)
        states = result['scene']['shared_states']
        self.assertEqual([(s['mode'], s['container']) for s in states], [('destroy', 'task'), ('append', 'user_account')])
        self.assertEqual(states[0]['reason'], 'remove item；remove tree')
        catalog['notification']['foreign_keys'][0]['columns'] = ['created_by_id']
        with self.assertRaisesRegex(IntegrationError, 'notification'):
            ScenarioEvaluator(model, platform=load_platform('4gaboards')).build_scenario_plan(doc, catalog=catalog)

    def test_identity_evaluator_defers_access_until_sql_agent_final_scope(self):
        case = ScenarioCase('s#1', 's', 'view', '已有订单', '查看订单', '显示状态')
        document = ScenarioDocument('s.md', 'hash', 's', '查看订单', (case,))
        risk = {'description': '访问可能更新状态', 'impact': 'WRITE', 'tables': ['orders'], 'reason': '未核验'}
        model = Mock()
        model.plan_document.return_value = {
            'login_tables': [], 'base_scene': 'orders', 'can_share_base': True, 'data_requirements': '', 'shared_states': [],
            'access': {'reads': ['orders'], 'writes': [], 'unknown': [risk]},
            'resource_intent': [dict(kind='orders', scope='TABLE', binding=False)]}
        catalog = {'orders': {'primary_key': ['id'], 'id_type': 'int8'}}
        result = ScenarioEvaluator(model).build_scenario_plan(document, catalog=catalog)
        self.assertNotIn('access', result)
        self.assertNotIn('mode', result['resource_intent'][0])

    def test_structured_global_and_unknown_scopes_still_require_exclusivity(self):
        for kind in ('global', 'unknown'):
            target = intent(kind=kind, scope='TABLE')
            a = analysis(target)
            locks, _ = compile_resources(a, [target], None, {})
            self.assertTrue(locks['exclusive'])

    def test_shared_reservations_prevent_cross_document_id_collisions(self):
        reserved = {'1', str(2**63-1)}
        first = allocate_targets('00000000-0000-4000-8000-000000000001', analysis(intent()), reserved=reserved)
        second = allocate_targets('00000000-0000-4001-8000-000000000001', analysis(intent()), reserved=reserved)
        self.assertEqual(first[0]['row_id'], '2')
        self.assertEqual(second[0]['row_id'], '3')
        wrapped = allocate_targets('00000000-0000-4000-ffff-ffffffffffff', analysis(intent()), reserved=reserved)
        self.assertEqual(wrapped[0]['row_id'], '4')

    def test_local_unique_defaults_use_tag_but_unknown_id_allocator_stays_exclusive(self):
        target = intent(value='10')
        fp = {'writes': [{'table': 'board', 'values': {'id': '10'}, 'count': 1},
                         {'table': 'card', 'values': {'board_id': '10'}, 'count': 1}],
              'cleanup_tables': ['card','board']}
        for card, exclusive in [({'parents': {'board_id': 'board'}, 'unique': [['id']], 'id_allocator': False}, True),
                                ({'parents': {'board_id': 'board'}, 'unique': [['id'],['slug']], 'id_allocator': True,
                                  'defaults': {'slug': True}}, False)]:
            locks, _ = compile_resources(analysis(target), [target], fp, {**META, 'card': card})
            self.assertEqual(locks['exclusive'], exclusive)
            self.assertIn('card', locks['exclusive_tags'])

    def test_ui_writes_on_unique_tables_block_stable_and_exclusive_but_not_independent_setup(self):
        target = intent(kind='user_account', value='100', mode='WRITE')
        footprint = {'writes': [{'table': 'user_account', 'values': {
                         'id': '100', 'username': "'alice'", 'email': "'a@test.com'"}, 'count': 1}],
                     'cleanup_tables': ['user_account']}
        locks, _ = compile_resources(analysis(target), [target], footprint, META)
        self.assertIn('user_account', locks['runtime_tags'])
        self.assertNotIn('user_account', locks['exclusive_tags'])
        self.assertFalse(conflicts(locks, tag_resources(setup=['user_account'])))
        self.assertTrue(conflicts(locks, tag_resources(stable=['user_account'])))
        self.assertTrue(conflicts(locks, tag_resources(protected=['user_account'])))

    def test_ui_membership_writes_stay_in_runtime_tag_without_module_exclusivity(self):
        target = intent(kind='membership', scope='TABLE', mode='WRITE')
        meta = {'membership': {'parents': {'user_id': 'account'},
                               'unique': [['board_id', 'user_id'], ['invite_code']]},
                'account': {}}
        fp = {'writes': [{'table': 'account', 'values': {'id': '10'}}]}
        for current_fp in (fp, None):
            locks, _ = compile_resources(analysis(target), [target], current_fp, meta)
            self.assertEqual(locks['runtime_tags'], ['membership'])
            self.assertEqual(locks['exclusive_tags'], [])
            self.assertFalse(conflicts(locks, tag_resources(setup=['membership'])))
            self.assertTrue(conflicts(locks, tag_resources(stable=['membership'])))

    def test_free_targets_are_distinct_and_explicit_targets_stay_fixed(self):
        targets = allocate_targets('11111111-1111-4111-8111-111111111111', analysis(
            intent(key='empty'), intent(key='full'), intent(binding=True, value='1001', key='existing')))
        self.assertNotEqual(targets[0]['row_id'], targets[1]['row_id'])
        self.assertEqual(targets[2]['row_id'], '1001')

    def test_free_target_must_be_created_by_sql_and_setup_is_recorded(self):
        targets = [intent(value='1001')]
        footprint = {'writes': [{'table': 'board', 'values': {'id': '1001', 'project_id': '7'}, 'count': 1},
                                {'table': 'project', 'values': {'id': '7'}, 'count': 1}],
                     'cleanup_tables': ['board', 'project']}
        locks, notes = compile_resources(analysis(intent()), targets, footprint, META)
        self.assertFalse(locks['exclusive'], notes)
        self.assertEqual(locks['setup_tags'], ['board', 'project'])
        self.assertEqual(locks['exclusive_tags'], [])
        with self.assertRaisesRegex(ValueError, '目标'):
            compile_resources(analysis(intent()), targets, {'writes': [], 'cleanup_tables': []}, META)

    def test_generated_child_ids_stay_in_setup_tag_without_module_exclusivity(self):
        footprint = {'writes': [{'table': 'board', 'values': {'id': '10'}, 'count': 1},
                                {'table': 'list', 'values': {'id': '20', 'board_id': '10'}, 'count': 1},
                                {'table': 'card', 'values': {'list_id': '20'}, 'count': 1000}],
                     'cleanup_tables': ['card', 'list', 'board']}
        locks, notes = compile_resources(analysis(intent(value='10')), [intent(value='10')], footprint, META)
        self.assertFalse(locks['exclusive'], notes)
        self.assertIn('board', locks['setup_tags'])
        self.assertIn('card', locks['setup_tags'])
        self.assertNotIn('card', locks['exclusive_tags'])
        self.assertIn('主键由数据库发号器生成，计入造数范围：card', notes)
        self.assertFalse(conflicts(locks, tag_resources(setup=['card'])))
        self.assertFalse(conflicts(locks, tag_resources(observed=['card'])))
        self.assertTrue(conflicts(locks, tag_resources(stable=['card'])))

    def test_unknown_or_missing_intent_is_exclusive_and_unknown_sql_is_exclusive(self):
        for a in ({'access': {'unknown': []}}, analysis(intent(kind='unknown', scope='TABLE'))):
            locks, _ = compile_resources(a, [], None, {})
            self.assertTrue(locks['exclusive'])
        locks, _ = compile_resources(analysis(intent(binding=True, value='10')),
            [intent(binding=True, value='10')], {'writes': [{'table': 'mystery', 'values': {'id': '5'}, 'count': 1}],
                                                     'cleanup_tables': ['mystery']}, {})
        self.assertTrue(locks['exclusive'])

    def test_distinct_write_targets_cannot_reuse_a_row(self):
        from contracts.document_scope import check_target_bindings
        first = dict(intent(value='10', mode='WRITE'), key='edit', kind='card')
        second = dict(first, key='delete')
        footprint = {'writes': [{'table': 'card', 'values': {'id': str(i)}} for i in (10, 11)]}
        with self.assertRaisesRegex(ValueError, '重复'):
            check_target_bindings([first, second], footprint)
        check_target_bindings([first, dict(second, row_id='11')], footprint)

    def test_existing_write_target_cannot_be_authorized_by_a_lock(self):
        a = analysis(intent(binding=True, value='10', mode='WRITE'))
        with self.assertRaisesRegex(ValueError, '自建'):
            compile_resources(a, a['resource_intent'], None, META)

    def test_same_explicit_primary_key_conflicts_across_different_parent_rows(self):
        plans = []
        for board in ('10', '11'):
            a = analysis(intent(value=board))
            fp = {'writes': [{'table': 'board', 'values': {'id': board}, 'count': 1},
                             {'table': 'card', 'values': {'id': '77', 'board_id': board}, 'count': 1}],
                  'cleanup_tables': ['card', 'board']}
            plans.append({'document_id': str(len(plans)), 'platform': 'generic',
                          'target_conditions': a['resource_intent'],
                          'sql_plan': {'sql_footprint': fp, 'scope_metadata': META},
                          'resources': compile_resources(a, a['resource_intent'], fp, META)[0]})
        protect_collisions(plans)
        self.assertTrue(conflicts(*(p['resources'] for p in plans)))

    def test_account_name_collisions_conflict_even_with_different_account_ids(self):
        plans = []
        for uid, username in (('100', "'Alice'"), ('101', "'alice'")):
            a = analysis(intent(kind='user_account', value=uid))
            fp = {'writes': [{'table': 'user_account', 'values': {'id': uid, 'username': username,
                                'email': "'"+uid+"@example.test'"}, 'count': 1}], 'cleanup_tables': ['user_account']}
            plans.append({'document_id': str(len(plans)), 'platform': 'generic',
                          'target_conditions': a['resource_intent'],
                          'sql_plan': {'sql_footprint': fp, 'scope_metadata': META},
                          'resources': compile_resources(a, a['resource_intent'], fp, META)[0]})
        protect_collisions(plans)
        self.assertTrue(conflicts(*(p['resources'] for p in plans)))


class DocumentConflictTests(unittest.TestCase):
    def test_report_uses_resource_rules_without_treating_failed_documents_as_compatible(self):
        from workflow.resource_analysis import conflict_report
        manifest = {'input_errors': [], 'skipped_files': [], 'documents': [
            {'document_id': 'read', 'source_path': 'read.md', 'status': 'PLANNED',
             'resources': tag_resources(stable=['user_account'])},
            {'document_id': 'read2', 'source_path': 'read2.md', 'status': 'PLANNED',
             'resources': tag_resources(observed=['user_account'])},
            {'document_id': 'write', 'source_path': 'write.md', 'status': 'PLANNED',
             'resources': tag_resources(protected=['user_account'])},
            {'document_id': 'other', 'source_path': 'other.md', 'status': 'PLANNED',
             'resources': tag_resources(protected=['board'])},
            {'document_id': 'exclusive', 'source_path': 'exclusive.md', 'status': 'PLANNED',
             'resources': tag_resources(exclusive=True)},
            {'document_id': 'failed', 'source_path': 'failed.md', 'status': 'FAIL', 'error': 'planning failed',
             'sql_plan': {'setupSql': 'private SQL'}}]}
        report = conflict_report(manifest)
        self.assertFalse(report['complete'])
        self.assertEqual(report['conflicts'], [
            ['read', 'write'], ['read', 'exclusive'], ['read2', 'write'], ['read2', 'exclusive'],
            ['write', 'exclusive'], ['other', 'exclusive']])
        self.assertEqual(report['documents'][-1],
            {'document_id': 'failed', 'source_path': 'failed.md', 'status': 'FAIL', 'error': 'planning failed'})
        self.assertNotIn('sql_plan', report['documents'][-1])
        manifest['documents'].pop()
        self.assertTrue(conflict_report(manifest)['complete'])
        manifest['input_errors'] = [{'error': 'invalid Markdown'}]
        self.assertFalse(conflict_report(manifest)['complete'])
        manifest['documents'] = []
        manifest['input_errors'] = []
        self.assertFalse(conflict_report(manifest)['complete'])

    def test_stable_readers_compatible_and_tag_conflict_symmetric(self):
        users = tag_resources(stable=['user_account'])
        writer = tag_resources(protected=['user_account'])
        self.assertFalse(conflicts(users, users))
        self.assertTrue(conflicts(users, writer))
        self.assertTrue(conflicts(writer, users))
        self.assertFalse(conflicts(users, tag_resources(runtime=['board'])))

    def test_recommended_order_is_stable_excludes_failed_and_does_not_expand_edges(self):
        readonly = tag_resources(observed=['board'])
        writer = tag_resources(protected=['board'])
        manifest = {'documents': [
            {'document_id': 'x', 'status': 'PLANNED', 'resources': tag_resources(exclusive=True)},
            {'document_id': 'r', 'status': 'PLANNED', 'resources': readonly},
            {'document_id': 'w', 'status': 'PLANNED', 'resources': writer},
            {'document_id': 'y', 'status': 'PLANNED', 'resources': tag_resources(exclusive=True)},
            {'document_id': 'failed', 'status': 'FAIL'}]}
        recommend_order(manifest)
        self.assertEqual(manifest['recommended_order'], ['r', 'w', 'x', 'y'])
        self.assertTrue(all('conflicts_with' not in item for item in manifest['documents']))

    def test_dense_exclusive_plan_keeps_only_document_resource_membership(self):
        manifest = {'documents': [
            {'document_id': str(index), 'status': 'PLANNED',
             'resources': tag_resources(exclusive=True)}
            for index in range(2000)]}
        recommend_order(manifest)
        self.assertEqual(len(manifest['recommended_order']), 2000)
        self.assertTrue(all(set(item) == {'document_id', 'status', 'resources'}
                            for item in manifest['documents']))


class ResourceIntentContractTests(unittest.TestCase):
    def test_binding_is_boolean_and_scope_preserves_collection_semantics(self):
        row = {'key': 'order', 'kind': 'orders', 'binding': False, 'scope': 'ROW',
               'row_id': None, 'mode': 'READ', 'requirements': []}
        table = {**row, 'key': 'orders', 'scope': 'TABLE'}
        fixed = {**row, 'key': 'fixed', 'binding': True, 'row_id': '42'}
        self.assertIs(resource_intent([row])[0]['binding'], False)
        self.assertIs(resource_intent([fixed])[0]['binding'], True)
        self.assertEqual(resource_intent([table])[0]['scope'], 'TABLE')
        allocated = allocate_targets('00000000-0000-4000-8000-000000000001', analysis(table, row, fixed))
        self.assertEqual([target['row_id'] for target in allocated], [None, '1', '42'])
        for invalid in ('FREE', 'EXPLICIT', 'ALL', '是', '否', 0, 1, None):
            with self.subTest(binding=invalid), self.assertRaises(ValueError):
                resource_intent([{**row, 'binding': invalid}])
        for invalid in ({**table, 'binding': True, 'row_id': '42'}, {**row, 'scope': 'ALL'}):
            with self.subTest(target=invalid), self.assertRaises(ValueError):
                resource_intent([invalid])

    def test_real_catalog_accepts_other_platform_tables_and_rejects_invented_or_unsupported_keys(self):
        catalog = {'orders': {'primary_key': ['id'], 'id_type': 'int8'}}
        self.assertEqual(resource_intent([intent(kind='orders')], catalog=catalog)[0]['kind'], 'orders')
        with self.assertRaisesRegex(ValueError, '目录'):
            resource_intent([intent(kind='not_a_table')], catalog=catalog)
        catalog['orders']['primary_key'] = ['tenant', 'number']
        with self.assertRaisesRegex(ValueError, 'bigint'):
            resource_intent([intent(kind='orders')], catalog=catalog)
        self.assertEqual(resource_intent([intent(kind='orders', scope='TABLE')], catalog=catalog)[0]['scope'], 'TABLE')

    def test_database_catalog_reaches_semantic_model_without_application_rows(self):
        case = ScenarioCase('s#1', 's', 'one', '空订单', '查看订单', '显示为空')
        document = ScenarioDocument('s.md', 'hash', 's', 'scope', (case,))
        model = ModelClient(api_key='test')
        model._complete = Mock(return_value={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
        catalog = {'orders': {'primary_key': ['id'], 'id_type': 'int8', 'foreign_keys': []}}
        model.plan_document(document, catalog=catalog)
        payload = json.loads(model._complete.call_args.args[0]['messages'][1]['content'])
        self.assertEqual(payload['database_catalog'], catalog)
        catalog['orders']['columns'] = dict(id=dict(type='bigint', domain='bigint', comment=None),
                                           state=dict(type='text', domain='status', comment='active'))
        model.plan_document(document, catalog=catalog)
        packed = json.loads(model._complete.call_args.args[0]['messages'][1]['content'])['database_catalog']
        self.assertEqual(packed['orders']['columns'], dict(id=dict(type='bigint'),
                                                            state=catalog['orders']['columns']['state']))
        self.assertIn('domain', catalog['orders']['columns']['id'])


    def test_invalid_bindings_and_duplicate_keys_are_rejected(self):
        for targets in ([intent(binding=True)], [intent(value='10')],
                        [intent(), intent()], [intent(kind='global')],
                        [intent(kind='unknown', binding=True, value='9999999999999999999')],
                        [intent(binding=True, value='9999999999999999999')]):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                resource_intent(targets)

    def test_explicit_id_requires_verbatim_source_evidence(self):
        case = ScenarioCase('scope#1', 'scope', 'read', '看板 ID 42 存在', '查看看板', '显示内容')
        document = ScenarioDocument('source.md', 'hash', 'scope', 'Scope', (case,))
        model = Mock()
        target = dict(binding=True, kind='board', scope='ROW', row_id='42')
        target['evidence'] = '看板 ID 42 存在'
        model.plan_document.return_value = {
            'login_tables': [], 'base_scene': '', 'can_share_base': False, 'data_requirements': '看板 ID 42', 'shared_states': [],
            'access': {'reads': [], 'writes': [], 'unknown': []}, 'resource_intent': [target]}
        self.assertEqual(ScenarioEvaluator(model).build_scenario_plan(document)['resource_intent'][0]['row_id'], '42')
        target['row_id'] = '2'
        with self.assertRaises(IntegrationError):
            ScenarioEvaluator(model).build_scenario_plan(document)
        target.update(row_id='43', evidence='看板 ID 43 存在')
        with self.assertRaises(IntegrationError):
            ScenarioEvaluator(model).build_scenario_plan(document)

    def test_case_specific_preconditions_are_preserved_without_repeating_common_text(self):
        first = ScenarioCase('s#1', 's', 'one', 'common', 'read', 'visible')
        second = ScenarioCase('s#2', 's', 'two', 'different', 'read', 'visible')
        document = ScenarioDocument('s.md', 'hash', 's', 'scope', (first, second))
        model = ModelClient(api_key='test')
        model._complete = Mock(return_value={'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}]})
        model.plan_document(document)
        payload = json.loads(model._complete.call_args.args[0]['messages'][1]['content'])
        self.assertEqual([c['case_id'] for c in payload['cases']], [1, 2])
        self.assertEqual(payload['preconditions'], 'common')
        self.assertNotIn('preconditions', payload['cases'][0])
        self.assertEqual(payload['cases'][1]['preconditions'], 'different')
