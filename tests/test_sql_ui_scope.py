import json
import unittest
from unittest.mock import Mock

from contracts.data_plan import parse_data_plan
from contracts.document_scope import resolve_ui_access, access_unknown, resource_intent
from exceptions import IntegrationError
from schemas import ScenarioCase, ScenarioDocument
from tools.planning_prompt import load_prompt, load_prompt_sections
from runtime.resource_locks import tag_resources
from tools.scenario_evaluator import ScenarioEvaluator
from workflow.resource_analysis import compile_resources


class SQLUIScopeTests(unittest.TestCase):
    def test_case_target_coverage_and_handoff(self):
        from contracts.document_scope import check_case_targets, check_target_bindings
        from runtime.stage_four import case_test_data
        ids = ['s#1', 's#2']
        a = dict(key='a', kind='card', row_id='1', scope='ROW', binding=False, mode='READ', case_ids=ids[:1])
        b = dict(a, key='b', row_id='2', case_ids=ids[1:])
        with self.assertRaises(ValueError):
            check_case_targets([a], ids)
        check_case_targets([a], ids, ids[1:])
        for bad in ([], ['s#3'], ids * 2):
            with self.assertRaises(ValueError):
                check_case_targets([dict(a, case_ids=bad)], ids, ids[1:])
        data = {t['key']: dict(table='card', id=t['row_id']) for t in (a, b)}
        data['board'] = dict(table='board', id='3')
        with self.assertRaises(ValueError):
            check_target_bindings([a, dict(b, row_id='1')], {'writes': [dict(table='card', values={'id': '1'})]})
        from workflow.handoff import case_data_owners
        data['comment'] = dict(table='comment', id='4')
        footprint = {'writes': [dict(table='comment', values={'id': '4', 'card_id': '2'})]}
        owners = case_data_owners([a, b], data, footprint, {'comment': {'parents': {'card_id': 'card'}}})
        lease = dict(target_conditions=[a, b], test_data=data, case_data_owners=owners)
        self.assertIn('comment', case_test_data(lease, ids[1]))
        self.assertEqual(case_test_data(lease, ids[0]), dict(a=data['a'], board=data['board'], allocated_targets=[a]))

    def test_browser_filters_target_users_but_keeps_login(self):
        from unittest.mock import patch
        from adapters.fourgaboards.browser import LeasedBrowser, OpenCodeBrowser
        browser = object.__new__(LeasedBrowser)
        browser.users = [{'user_id': str(i)} for i in range(3)]
        browser.user_cases = {'1': ['s#1'], '2': ['s#2']}
        with patch.object(OpenCodeBrowser, 'execute') as execute:
            browser.execute(Mock(case_id='s#2'), None, {})
        self.assertEqual(execute.call_args.args[2]['target_users'], [browser.users[0], browser.users[2]])

    def test_multi_case_row_requires_source_evidence(self):
        cases = tuple(ScenarioCase('s#' + str(i), 's', 'view', '', step, 'ok')
                      for i, step in enumerate(['打开卡片', '继续查看上一条的同一卡片'], 1))
        doc = ScenarioDocument('s.md', 'hash', 's', '查看', cases)
        model = Mock()
        row = dict(kind='card', scope='ROW', binding=False, case_ids=[1, 2], evidence='无依据')
        model.plan_document.return_value = dict(base_scene='', can_share_base=False, login_tables=[],
            data_requirements='卡片', shared_states=[], resource_intent=[row], no_row_case_ids=[])
        with self.assertRaises(IntegrationError):
            ScenarioEvaluator(model).build_scenario_plan(doc)
        row['evidence'] = cases[1].steps
        result = ScenarioEvaluator(model).build_scenario_plan(doc)
        self.assertEqual(result['resource_intent'][0]['case_ids'], ['s#1', 's#2'])

    def test_target_identity_uses_row_id_and_keeps_database_id_column(self):
        target = {'key': 'order', 'kind': 'orders', 'binding': True, 'scope': 'ROW',
                  'row_id': '42', 'mode': 'READ', 'requirements': []}
        parsed = resource_intent([target])
        access, targets = resolve_ui_access(
            {'reads': ['orders'], 'writes': [], 'unknown': [],
             'targets': {'order': 'READ'}},
            parsed, catalog={'orders': {}})
        self.assertEqual(targets[0]['row_id'], '42')
        self.assertNotIn('id', targets[0])
        footprint = {'writes': [{'table': 'orders', 'values': {'id': '42'}}]}
        locks, _ = compile_resources({'access': access, 'resource_intent': targets},
                                     targets, footprint, {'orders': {}})
        self.assertIn('orders', locks['setup_tags'])

    def test_legacy_target_id_is_rejected_instead_of_reallocated(self):
        for binding in (True, False):
            target = {'key': 'order', 'kind': 'orders', 'binding': binding, 'scope': 'ROW',
                      'id': '42' if binding else None, 'mode': 'READ', 'requirements': []}
            with self.subTest(binding=binding), self.assertRaisesRegex(ValueError, 'row_id'):
                resource_intent([target])

    def test_identity_pass_does_not_need_or_emit_access_modes(self):
        case = ScenarioCase('s#1', 's', 'view', '订单 ID 42 存在', '查看订单', '显示内容')
        doc = ScenarioDocument('s.md', 'hash', 's', '查看订单', (case,))
        model = Mock()
        model.plan_document.return_value = {
            'login_tables': [], 'base_scene': 'shop>orders', 'can_share_base': True, 'data_requirements': '订单 ID 42',
            'shared_states': [{'key': 'orders', 'impact': 'global', 'mode': 'stable', 'reason': '保持列表稳定'}],
            'resource_intent': [{'kind': 'orders', 'scope': 'ROW', 'binding': True,
                                 'row_id': '42', 'requirements': [], 'evidence': '订单 ID 42 存在'}]}
        result = ScenarioEvaluator(model).build_scenario_plan(doc)
        self.assertNotIn('access', result)
        self.assertNotIn('mode', result['resource_intent'][0])
        model.plan_document.assert_called_once()
        self.assertEqual(result['scene'], {
            'document': 's', 'base_scene': 'shop', 'can_share_base': True,
            'data_requirements': '订单 ID 42', 'login_tables': [],
            'shared_states': [{'key': 'orders', 'impact': 'global', 'mode': 'stable', 'reason': '保持列表稳定'}]})

    def evaluate_scene(self, *, catalog=None, **fields):
        case = ScenarioCase('s#1', 's', 'one', '', '访问注册页', '不能注册')
        doc = ScenarioDocument('s.md', 'hash', 's', '注册', (case,))
        model = Mock()
        model.plan_document.return_value = {'base_scene': '', 'can_share_base': False, 'data_requirements': '',
                                            'shared_states': [], 'resource_intent': [], 'login_tables': [], **fields}
        return ScenarioEvaluator(model).build_scenario_plan(doc, catalog=catalog)['scene']

    def test_base_scene_uses_distinct_catalog_tables(self):
        catalog = {'project': {}, 'board': {}}
        scene = self.evaluate_scene(catalog=catalog, base_scene=' project> board ', can_share_base=True)
        self.assertEqual(scene['base_scene'], 'project > board')
        for path in ('projects > boards', 'project > workspace', 'board > board', 'none'):
            with self.subTest(path=path), self.assertRaises(IntegrationError):
                self.evaluate_scene(catalog=catalog, base_scene=path)
        with self.assertRaises(IntegrationError):
            self.evaluate_scene(catalog={}, base_scene='board')

    def test_compatible_cases_can_share_a_base_with_distinct_state_requirements(self):
        requirements = '#1、#2 需要非空内容，#3 需要空内容'
        scene = self.evaluate_scene(catalog={'space': {}, 'item': {}}, base_scene='space > item',
                                    can_share_base=True, data_requirements='  ' + requirements + '  ')
        self.assertEqual(scene['data_requirements'], requirements)
        self.assertEqual(scene['base_scene'], 'space > item')
        self.assertTrue(scene['can_share_base'])

    def test_initial_scene_keeps_longest_prefix_before_any_private_target(self):
        catalog = {name: dict(primary_key=['id'], id_type='int8') for name in ('root', 'middle', 'leaf')}
        for target, expected in [('leaf', 'root > middle'), ('middle', 'root'), ('root', '')]:
            with self.subTest(target=target):
                scene = self.evaluate_scene(catalog=catalog, base_scene='root > middle > leaf',
                    can_share_base=True, resource_intent=[dict(kind=target, scope='ROW', binding=False,
                                                              requirements=[], evidence='用例单独准备')])
                self.assertEqual(scene['base_scene'], expected)
                self.assertEqual(scene['can_share_base'], bool(expected))

    def test_candidate_uses_business_ancestors_even_after_initial_refusal(self):
        catalog = {'outer_space': {}, 'actor': {}, 'bucket': dict(foreign_keys=[{'table':'outer_space'}]),
                   'unit': dict(primary_key=['id'], id_type='int8', foreign_keys=[
                       {'table':'outer_space'}, {'table':'actor'}, {'table':'bucket'}])}
        doc = ScenarioDocument('s.md', 'hash', 's', '查看内容', (ScenarioCase('s#1','s','查看','','查看内容','空'),))
        model = Mock()
        model.plan_document.return_value = dict(base_scene='', can_share_base=False, login_tables=['actor'],
            shared_states=[], data_requirements='', no_shared_base_reason='需独立账号',
            resource_intent=[dict(kind='unit', scope='ROW', binding=False, case_ids=[1],
                                  requirements=[], evidence='独立目标')])
        result = ScenarioEvaluator(model).build_scenario_plan(doc, catalog=catalog)
        self.assertEqual(result['scene']['base_scene'], 'outer_space > bucket')
        self.assertEqual(result['candidate_basis']['reason'], '需独立账号')
        model.plan_document.assert_called_once()
        model.plan_document.return_value['shared_states'] = [dict(key='global', mode='modify', reason='全站')]
        self.assertFalse(ScenarioEvaluator(model).build_scenario_plan(doc, catalog=catalog)['scene']['can_share_base'])

    def test_target_only_append_retries_without_unfounded_collection_lock(self):
        case = ScenarioCase('s#1', 's', '新增', '', '新增条目', '出现该条目')
        doc = ScenarioDocument('s.md', 'hash', 's', '新增', (case,))
        add = dict(key='item', mode='append', impact='container', container='folder', reason='独立新增')
        plan = dict(base_scene='folder', can_share_base=True, data_requirements='', login_tables=[],
                    resource_intent=[], no_row_case_ids=[1], shared_states=[add])
        model = Mock()
        model.plan_document.side_effect = [
            dict(plan, shared_states=[add, dict(add, mode='stable', reason='提交被拒绝，指定条目未被创建')]), plan]
        result = ScenarioEvaluator(model).build_scenario_plan(doc, catalog={'item': {}, 'folder': {}})
        self.assertIn('移除 stable', model.plan_document.call_args.kwargs['feedback'])
        self.assertEqual(result['scene']['shared_states'], [add])

    def test_container_without_row_can_nominate_a_candidate(self):
        catalog = {'space': {}, 'item': {}}
        for mode in ('append', 'stable'):
            state = dict(key='item', mode=mode, impact='container', container='space', reason='集合')
            scene = self.evaluate_scene(catalog=catalog, shared_states=[state])
            self.assertEqual(scene['base_scene'], 'space')
        with self.assertRaisesRegex(IntegrationError, '不能追加到自身'):
            self.evaluate_scene(catalog=catalog, shared_states=[dict(state, mode='append', container='item')])

    def test_private_tables_cannot_be_containers_but_can_be_shared_state_keys(self):
        catalog = {'space': {}, 'actor': {}}
        for path in ('actor', 'actor > space', 'space > actor'):
            with self.subTest(path=path), self.assertRaises(IntegrationError):
                self.evaluate_scene(catalog=catalog, base_scene=path, can_share_base=True, login_tables=['actor'])
        state = {'key': 'actor', 'impact': 'global', 'mode': 'stable', 'reason': '检查全站账号数量'}
        scene = self.evaluate_scene(catalog=catalog, base_scene='space', can_share_base=True,
                                    login_tables=['actor'], data_requirements='独立登录', shared_states=[state])
        self.assertTrue(scene['can_share_base'])
        self.assertEqual(scene['shared_states'], [state])
        self.assertEqual(scene['login_tables'], ['actor'])

    def test_platform_blocks_login_and_system_tables_even_if_model_omits_them(self):
        from adapters import load_platform
        evaluator = ScenarioEvaluator(Mock(), platform=load_platform('4gaboards'))
        for table in ('user_account', 'user_prefs', 'session', 'core', 'migration', 'migration_lock'):
            evaluator.model.plan_document.return_value = dict(base_scene='space > ' + table,
                can_share_base=True, login_tables=[], data_requirements='', shared_states=[], resource_intent=[])
            with self.subTest(table=table), self.assertRaises(IntegrationError):
                evaluator.build_scenario_plan(ScenarioDocument('s.md', 'hash', 's', 'test', ()),
                                              catalog={'space': {}, table: {}})

    def test_reserved_state_names_are_invalid_with_or_without_catalog(self):
        from contracts.document_scope import valid_state_key
        for key in ('state.global', 'state.unknown'):
            for catalog in (None, {}):
                self.assertFalse(valid_state_key(key, catalog))


    def test_login_tables_are_scoped_to_each_document_and_checked_against_its_catalog(self):
        for tables in ('actor', ['unknown'], None):
            with self.subTest(tables=tables), self.assertRaises(IntegrationError):
                self.evaluate_scene(catalog={'space': {}}, base_scene='space', can_share_base=True,
                                    login_tables=tables)
        scene = self.evaluate_scene(catalog={'actor': {}}, base_scene='actor', can_share_base=True)
        self.assertTrue(scene['can_share_base'])

    def test_shared_collection_keys_must_match_catalog_without_aliases(self):
        catalog = {'board': {}, 'user_account': {}, 'invoice_list': {}}
        state = {'mode': 'modify', 'reason': '影响共享状态'}
        for key in ('board', 'user_account', 'invoice_list', 'state.feature_enabled', 'global'):
            valid = dict(state, key=key)
            if key in catalog:
                valid['impact'] = 'global'
            self.assertEqual(self.evaluate_scene(catalog=catalog, shared_states=[valid])['shared_states'], [valid])
        for key in ('board_list', 'user_list', 'invoice', 'state.', 'state.x.y', 'state.board', 'unknown'):
            with self.subTest(key=key), self.assertRaises(IntegrationError):
                self.evaluate_scene(catalog=catalog, shared_states=[dict(state, key=key)])

    def test_mutex_only_applies_to_transient_non_table_states(self):
        state = dict(key='state.channel', mode='mutex', reason='独立目标，仅写入期间互斥')
        self.assertEqual(self.evaluate_scene(catalog={}, shared_states=[state])['shared_states'], [state])
        with self.assertRaises(IntegrationError):
            self.evaluate_scene(catalog={'board': {}}, shared_states=[dict(state, key='board')])

    def test_global_requires_modify_and_non_table_conditions_require_a_namespace(self):
        state = {'key': 'state.enabled', 'mode': 'require', 'value': False, 'reason': '前置开关'}
        self.assertEqual(self.evaluate_scene(catalog={}, shared_states=[state])['shared_states'], [state])
        for key in ('global', 'enabled'):
            with self.subTest(key=key), self.assertRaises(IntegrationError):
                self.evaluate_scene(catalog={}, shared_states=[dict(state, key=key)])

    def test_prompts_define_fields_without_preselected_business_answers(self):
        for name, fields in [('scenario_plan', ('base_scene', 'can_share_base', 'data_requirements',
                              'shared_states', 'resource_intent', 'stable', 'modify', 'require')),
                             ('scenario_features', ('features', 'name', 'members', 'reasons', 'checks',
                              '核心业务对象', '单一业务主题')),
                             ('scenario_groups', ('features', 'groups', 'dependencies', 'before', 'after', 'reason'))]:
            prompt = load_prompt(name + '.txt')
            for field in fields:
                self.assertIn(field, prompt)
            self.assertNotRegex(prompt, r'[{}]|project >|board|评论|回执|registration_enabled|重命名、折叠|9223372036854775807')
        sql = load_prompt('sql_constraints.txt') + load_prompt('sql_planning.txt')
        self.assertNotRegex(sql, r'其他用户发表|1000张|1001张|以 card 为例|"expectedSetupRows":1|board-list|ID=0|当前显示条数不等于分页上限')
        self.assertNotRegex(load_prompt('browser_common.txt'), r'账号管理页|初始看板|用户列表和编辑弹窗')
        self.assertNotRegex(load_prompt('browser_execution.txt'), r'仅显示当天|不把样式变化当作未出现的文字提示')
        self.assertNotIn('sample.txt', load_prompt('browser_core_guide.txt'))

    def test_shared_states_are_cleaned_before_deduplication(self):
        stable = {'key': 'user_account', 'impact': 'global', 'mode': 'stable', 'reason': '翻页'}
        change = {'key': 'notifications', 'impact': 'global', 'mode': 'modify', 'reason': '通知'}
        require = {'key': 'registration', 'impact': 'global', 'mode': 'require', 'value': 'enabled', 'reason': '注册'}
        states = [dict(stable, value=None, table='users', reason=' 翻页 '), dict(change, value=None),
                  dict(require, value=' enabled '), stable, require]
        self.assertEqual(self.evaluate_scene(shared_states=states)['shared_states'], [stable, change, require])
        self.assertEqual(states[0]['reason'], ' 翻页 ')

    def test_conflicting_required_values_are_rejected_without_coercion(self):
        state = {'key': 'registration', 'impact': 'global', 'mode': 'require', 'reason': '注册'}
        for a, b in [(True, False), (0, False), ('enabled', 'disabled')]:
            with self.subTest(a=a, b=b), self.assertRaisesRegex(IntegrationError, '共享状态'):
                self.evaluate_scene(shared_states=[dict(state, value=a), dict(state, value=b)])
        zero = self.evaluate_scene(shared_states=[dict(state, value=0)])['shared_states'][0]['value']
        self.assertIs(type(zero), int)
        self.assertEqual(zero, 0)

    def test_sql_prompt_uses_scene_summary(self):
        prompt = load_prompt_sections('sql_constraints.txt')['setup_constraints']
        self.assertIn('原文和场景摘要', prompt)
        self.assertNotIn('复用判定', prompt)

    def test_scene_preserves_false_and_rejects_ambiguous_requirements(self):
        state = {'key': 'registration_enabled', 'impact': 'global', 'mode': 'require', 'value': False, 'reason': '禁止注册'}
        self.assertIs(self.evaluate_scene(shared_states=[state])['shared_states'][0]['value'], False)
        for invalid in ({'can_share_base': 'false'}, {'can_share_base': True}, {'base_scene': 'shop >'},
                        {'data_requirements': []}, {'shared_states': None}, {'shared_states': [{}]},
                        {'shared_states': [dict(state, mode='other')]}, {'shared_states': [dict(state, reason=' ')]},
                        {'shared_states': [dict(state, mode='stable')]}, {'shared_states': [dict(state, value=' ')]},
                        {'shared_states': [dict(state, value=None)]}, {'shared_states': [dict(state, key='')]},
                        {'shared_states': [{k: v for k, v in state.items() if k != 'value'}]}):
            with self.subTest(invalid=invalid), self.assertRaises(IntegrationError):
                self.evaluate_scene(**invalid)

    def test_final_scope_adds_ui_insert_and_preserves_allocated_identity(self):
        allocated = [{'key': 'order', 'kind': 'orders', 'binding': False, 'scope': 'ROW',
                      'row_id': '42', 'requirements': [], 'evidence': '已有订单'}]
        raw = {'reads': ['orders'], 'writes': ['audit_event'], 'unknown': [], 'targets': {'order': 'READ'}}
        access, targets = resolve_ui_access(raw, allocated, catalog={'orders': {}, 'audit_event': {}})
        self.assertEqual(targets[0]['row_id'], '42')
        analysis = {'resource_intent': targets, 'access': access}
        footprint = {'writes': [{'table': 'orders', 'values': {'id': '42'}}]}
        locks, _ = compile_resources(analysis, targets, footprint, {'orders': {}, 'audit_event': {}})
        self.assertIn('audit_event', locks['runtime_tags'])
        self.assertEqual(allocated[0]['row_id'], '42')

    def test_missing_targets_or_invented_ids_cannot_be_accepted(self):
        allocated = [{'key': 'o', 'kind': 'orders', 'binding': True, 'scope': 'ROW', 'row_id': '42'}]
        for targets in ([], {}, {'o': 'INVALID'}, {'o': 'READ', 'new': 'WRITE'}, {'o': {'row_id': '43'}}):
            with self.subTest(targets=targets), self.assertRaises(ValueError):
                resolve_ui_access({'reads': [], 'writes': [], 'unknown': [], 'targets': targets},
                                  allocated, catalog={'orders': {}})

    def test_compact_accounts_and_explicit_extras_require_real_rows(self):
        from adapters import load_platform
        from workflow.handoff import declarations, private_refs
        platform = load_platform('4gaboards')
        rows = {('user_account', '1'), ('user_prefs', '1'), ('user_account', '2'), ('label', '3')}
        doc = {'target_conditions': []}
        data = declarations({'accounts': {'admin': '1', 'normal': '2'}, 'extra': {'label': ['3']}})
        refs = private_refs(doc, data, rows, platform)
        self.assertEqual(refs['account_admin'], {'table': 'user_account', 'id': '1'})
        self.assertEqual(refs['account_normal']['id'], '2')
        self.assertEqual(refs['label_3']['id'], '3')
        with self.assertRaises(ValueError):
            private_refs(doc, {'extra': {'label': ['4']}}, rows, platform)
        with self.assertRaises(ValueError):
            declarations({'admin_prefs': {'table': 'user_prefs', 'id': '1'}})

    def test_table_access_needs_no_alias_or_exclusive_lock(self):
        raw = dict(reads=['user_account', 'user_prefs'], writes=['user_prefs'], targets={}, unknown=[])
        catalog = {'user_account': {}, 'user_prefs': {}}
        access, targets = resolve_ui_access(raw, [], catalog=catalog)
        self.assertEqual(targets, [])
        locks, _ = compile_resources(dict(scope_phase='SQL_AGENT_FINAL', access=access, resource_intent=[]),
                                     targets, None, catalog)
        self.assertFalse(locks['exclusive'])
        self.assertIn('user_prefs', locks['runtime_tags'])
        with self.assertRaises(ValueError):
            resolve_ui_access(dict(raw, targets={'admin_prefs': 'WRITE'}), [], catalog=catalog)

    def test_numbered_rows_preserve_case_and_parent(self):
        cases = tuple(ScenarioCase('s#' + str(i), 's', 'view', '', 'view', 'ok') for i in (8, 9))
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', cases)
        model = Mock()
        row = dict(scope='ROW', binding=False, case_ids=[2])
        model.plan_document.return_value = dict(base_scene='', can_share_base=False, login_tables=[],
            data_requirements='user', shared_states=[], no_row_case_ids=[1],
            resource_intent=[dict(row, kind='account'), dict(row, kind='prefs', parent_key='t1')])
        result = ScenarioEvaluator(model).build_scenario_plan(doc)
        a, b = result['resource_intent']
        self.assertEqual((a['key'], b['key'], b['parent_key']), ('t1', 't2', 't1'))
        self.assertEqual(b['case_ids'], ['s#9'])
        self.assertEqual(result['no_row_case_ids'], ['s#8'])

    def test_no_setup_candidate_keeps_final_scope_in_wire_format(self):
        raw = {'status': 'READY', 'reason': '仅访问公开页面', 'setupSql': '', 'teardownSql': '',
               'expectedSetupRows': 0, 'uiAccess': {'reads': [], 'writes': [], 'unknown': [], 'targets': {}}}
        plan = parse_data_plan(json.dumps(raw))
        self.assertEqual(plan['uiAccess'], raw['uiAccess'])
        self.assertEqual(plan['expectedSetupRows'], 0)

    def test_final_zero_database_scope_compiles_without_exclusivity(self):
        from runtime.resource_locks import conflicts
        raw = {'reads': [], 'writes': [], 'unknown': [], 'targets': {}}
        access, targets = resolve_ui_access(raw, [], catalog={})
        analysis = {'scope_phase': 'SQL_AGENT_FINAL', 'access': access, 'resource_intent': targets}
        for footprint in (None, {'writes': [], 'cleanup_tables': []}):
            locks, notes = compile_resources(analysis, targets, footprint, {})
            self.assertEqual(locks, tag_resources())
            self.assertNotIn('缺少明确的结构化范围', notes)
            self.assertFalse(conflicts(locks, tag_resources(runtime=['orders'])))

    def test_empty_scope_exception_does_not_hide_missing_or_unbounded_analysis(self):
        empty = {'reads': [], 'writes': [], 'unknown': []}
        for analysis in ({'resource_intent': [], 'access': empty},
                         {'scope_phase': 'SQL_AGENT_FINAL', 'resource_intent': []},
                         {'scope_phase': 'SQL_AGENT_FINAL', 'resource_intent': [],
                          'access': {**empty, 'unknown': ['旧文本疑似写入']}}):
            self.assertTrue(compile_resources(analysis, [], None, {})[0]['exclusive'])
        analysis = {'scope_phase': 'SQL_AGENT_FINAL', 'resource_intent': [], 'access': empty}
        self.assertTrue(compile_resources(analysis, [], {'writes': [], 'cleanup_tables': ['orders']},
                                         {'orders': {}})[0]['exclusive'])

    def test_new_unknown_requires_objects_but_legacy_reader_stays_conservative(self):
        text = ['可能更新状态']
        self.assertEqual(access_unknown(text), text)
        with self.assertRaises(ValueError):
            resolve_ui_access({'reads': [], 'writes': [], 'targets': {}, 'unknown': text}, [], catalog={})

    def test_unknown_invalid_table_names_explain_how_to_repair_candidate(self):
        for table in ('public.action', 'Action', 'action-event', '', None):
            with self.subTest(table=table), self.assertRaisesRegex(
                    ValueError, r'未知项 tables.*不带 schema 前缀的纯表名'):
                access_unknown([{'description': '可能记录活动', 'impact': 'WRITE',
                                 'tables': [table], 'reason': '尚未核验接口'}], catalog={'action': {}})

    def test_ui_read_write_invalid_table_names_explain_how_to_repair_candidate(self):
        for mode in ('reads', 'writes'):
            for table in ('public.action', 'Action', 'action-event', '', None):
                raw = {'reads': [], 'writes': [], 'targets': {}, 'unknown': [], mode: [table]}
                with self.subTest(mode=mode, table=table), self.assertRaisesRegex(
                        ValueError, rf'uiAccess\.{mode}.*不带 schema 前缀的纯表名'):
                    resolve_ui_access(raw, [], catalog={'action': {}})

    def test_bare_table_names_still_require_catalog_membership(self):
        unknown = [{'description': '可能记录活动', 'impact': 'WRITE',
                    'tables': ['action'], 'reason': '尚未核验接口'}]
        with self.assertRaisesRegex(ValueError, '不在数据库目录'):
            access_unknown(unknown, catalog={})
        for mode in ('reads', 'writes'):
            raw = {'reads': [], 'writes': [], 'targets': {}, 'unknown': [], mode: ['action']}
            with self.subTest(mode=mode), self.assertRaisesRegex(ValueError, '真实数据库目录'):
                resolve_ui_access(raw, [], catalog={})

    def test_bounded_side_effect_can_be_the_only_final_ui_access(self):
        access = {'reads': [], 'writes': [], 'unknown': [
            {'description': '可能记录活动', 'impact': 'WRITE', 'tables': ['action'], 'reason': '待核验'}]}
        analysis = {'scope_phase': 'SQL_AGENT_FINAL', 'resource_intent': [], 'access': access}
        locks, _ = compile_resources(analysis, [], None, {'action': {}})
        self.assertEqual(locks, tag_resources(runtime=['action']))
        self.assertTrue(compile_resources(analysis, [], None, {})[0]['exclusive'])

    def test_unknown_write_protection_is_retained_after_sql_agent_resolution(self):
        for tables in (['audit_event'], []):
            raw = {'reads': ['orders'], 'writes': [], 'targets': {}, 'unknown': [
                {'description': '查看可能触发持久化', 'impact': 'WRITE', 'tables': tables,
                 'reason': '接口行为尚未核验'}]}
            access, targets = resolve_ui_access(raw, [], catalog={'orders': {}, 'audit_event': {}})
            locks, _ = compile_resources({'access': access, 'resource_intent': targets, 'scope_phase': 'SQL_AGENT_FINAL'}, targets, None,
                                         {'orders': {}, 'audit_event': {}})
            if tables:
                self.assertIn('audit_event', locks['runtime_tags'])
                self.assertFalse(locks['exclusive'])
            else:
                self.assertTrue(locks['exclusive'])

    def test_validate_scene_reports_specific_repairable_reasons(self):
        cases = [
            ({'base_scene': 'project > user_account', 'can_share_base': True, 'login_tables': ['user_account'],
              'catalog': {'project': {}, 'user_account': {}}}, '不能包含登录表或受保护系统表：user_account'),
            ({'base_scene': 'project > missing_tbl', 'can_share_base': True,
              'catalog': {'project': {}}}, '不在数据库目录中的表：missing_tbl'),
            ({'base_scene': 'public.project', 'can_share_base': True,
              'catalog': {'project': {}}}, '表名格式不合法.*public\\.project'),
            ({'base_scene': 'project > project', 'can_share_base': True,
              'catalog': {'project': {}}}, '重复表名：project'),
            ({'base_scene': 'project >', 'can_share_base': True,
              'catalog': {'project': {}}}, '路径段不能为空'),
            ({'base_scene': '', 'can_share_base': True,
              'catalog': {'project': {}}}, 'base_scene 为空时 can_share_base 必须为 false'),
        ]
        for kwargs, pattern in cases:
            with self.subTest(pattern=pattern), self.assertRaisesRegex(IntegrationError, pattern):
                self.evaluate_scene(**kwargs)


if __name__ == '__main__':
    unittest.main()
