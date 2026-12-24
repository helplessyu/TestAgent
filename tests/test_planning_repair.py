from tests.support import cleanup_sql
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from exceptions import DataPlanRejected, IntegrationError, PlanningOutputError
from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from tools.direct_environment import DirectEnvironment

from tests import test_opencode_sql as sql_tests


RUN = '11111111-1111-4111-8111-111111111111'
OWNER = '22222222-2222-4222-8222-222222222222'


class PlanningRepairTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.context = RunContext(RUN, 'case', Path(temp.name))
        self.env, self.generator = Mock(), Mock()
        self.env.state = {'id': 'test'}
        self.env.connect.return_value.config.data_source_id = 1
        self.env.registered_tables = Mock(return_value=[])
        self.env.resources.dry_run_pair.return_value = {'ok': True, 'registered_rows': 1, 'rolled_back': True}
        self.generator.prepare.return_value = PreparedData('candidate')
        self.plan = {'status': 'GENERATED', 'reason': 'candidate', 'inspectedTables': ['card'],
                     'setupSql': "INSERT INTO public.card (id,name) VALUES (1,'test');",
                     'teardownSql': cleanup_sql(), 'expectedSetupRows': 1}
        self.generator.describe.return_value = self.plan
        self.agent = DirectDataAgent(self.env, self.generator)

    def test_repair_omits_only_host_cleanup_unrelated_to_failure(self):
        for phase, explicit in [('setup', False), ('teardown', False), ('setup', True)]:
            with self.subTest(phase=phase, explicit=explicit):
                first = dict(self.plan)
                if not explicit:
                    del first['teardownSql']
                self.generator.describe.side_effect = [first, self.plan]
                self.env.resources.dry_run_pair.side_effect = [
                    dict(ok=False, phase=phase), dict(ok=True, registered_rows=1)]
                self.agent.prepare('req', self.context)
                prompt = self.generator.prepare.call_args.args[0]
                feedback = json.loads(prompt.split('【上一候选的校验反馈】')[1].splitlines()[0])
                self.assertEqual('teardownSql' in feedback['previous_candidate'], explicit or phase == 'teardown')

    def evidence(self, attempt):
        return json.loads((self.context.evidence_dir / f'data-candidate-{attempt}.json').read_text(encoding='utf-8'))

    def test_single_login_profile_alias_and_generated_rows(self):
        from adapters import load_platform
        from workflow.handoff import document_handoff
        doc = dict(analysis=dict(scene=dict(login_tables=['users', 'profiles'])),
                   target_conditions=[dict(key='t1', kind='users', scope='ROW', row_id='7')])
        rows = [dict(table=table, values={'id': '7'}) for table in ('users', 'profiles')]
        rows.extend([dict(table='messages', count=100, values={}), dict(table='events', values={'id': 'DEFAULT'})])
        data = {'accounts': {'self': '7'}}
        with self.assertRaisesRegex(ValueError, '未唯一匹配'):
            document_handoff(doc, data, rows, load_platform(), {})
        refs = document_handoff(doc, data, rows, load_platform(), {'profiles': 'users'})
        self.assertEqual(set(refs), {'account_self', 'profiles_7', 't1'})
        self.assertEqual(refs['account_self'], refs['t1'])
        with self.assertRaisesRegex(ValueError, '重复声明'):
            document_handoff(doc, dict(data, extra={'users': ['7']}), rows, load_platform(), {'profiles': 'users'})

    def test_single_handoff_restores_all_rows_and_feedback(self):
        from workflow.handoff import case_data_owners
        from runtime.stage_four import case_test_data
        targets = [dict(key=f't{i}', kind='card', scope='ROW', binding=False, row_id=str(i),
                        case_ids=[f's#{i}']) for i in (1, 2)]
        doc = dict(document_id=RUN, target_conditions=targets, case_ids=['s#1', 's#2'])
        tables = ['attachment', 'card', 'board']
        sql = ('INSERT INTO public.board (id) VALUES (3);'
               'INSERT INTO public.card (id,board_id) VALUES (1,3),(2,3);'
               'INSERT INTO public.attachment (id,card_id) VALUES (4,2);')
        plan = dict(self.plan, setupSql=sql, teardownSql=cleanup_sql(tables), expectedSetupRows=4,
                    inspectedTables=tables, testData={}, uiAccess=dict(reads=tables, writes=[], unknown=[],
                    targets={'t1': 'READ', 't2': 'READ'}))
        bad = {'extra': {'board': ['999']}}
        self.generator.describe.side_effect = [dict(plan, testData=bad), plan]
        self.env.resources.dry_run_pair.return_value['registered_rows'] = 4
        result = self.agent.describe(self.agent.prepare('req', self.context, document=doc,
                                     ui_catalog=dict.fromkeys(tables, {})))
        feedback = self.generator.prepare.call_args.args[0].split('【上一候选的校验反馈】')[1].splitlines()[0]
        self.assertEqual(json.loads(feedback)['previous_candidate']['testData'], bad)
        data = result['testData']
        self.assertEqual(set(data), {'t1', 't2', 'board_3', 'attachment_4'})
        owners = case_data_owners(targets, data, result['sql_footprint'], {'attachment': {'parents': {'card_id': 'card'}}})
        lease = dict(test_data=data, target_conditions=targets, case_data_owners=owners)
        self.assertNotIn('attachment_4', case_test_data(lease, 's#1'))
        self.assertIn('attachment_4', case_test_data(lease, 's#2'))

    def test_single_document_correction_repaired_before_preflight(self):
        doc = dict(document_id=RUN, target_conditions=[], analysis=dict(scene=dict(
            base_scene='card', login_tables=[], data_requirements='', can_share_base=True, shared_states=[])))
        bad = [dict(field='login_tables', value=['card'], reason='身份表')]
        self.plan['uiAccess'] = dict(reads=[], writes=[], targets={}, unknown=[])
        self.generator.describe.side_effect = [dict(self.plan, corrections=bad), self.plan]
        self.agent.prepare('original', self.context, document=doc, ui_catalog={'card': {}})
        self.assertEqual(self.evidence(1)['status'], 'REJECTED')
        self.assertTrue(self.evidence(2)['repaired'])
        self.assertEqual(doc['analysis']['scene']['login_tables'], [])
        feedback = self.generator.prepare.call_args.args[0].split('【上一候选的校验反馈】')[1].splitlines()[0]
        self.assertEqual(json.loads(feedback)['previous_candidate']['corrections'], bad)
        self.env.resources.dry_run_pair.assert_called_once()

    def test_requirement_and_dependency_updates_commit_only_after_valid_candidate(self):
        doc = dict(document_id=RUN, target_conditions=[], analysis=dict(scene=dict(
            base_scene='', login_tables=[], data_requirements='原条件', can_share_base=False, shared_states=[])))
        edges = []
        self.plan['uiAccess'] = dict(reads=[], writes=[], targets={}, unknown=[])
        changes = [dict(field='data_requirements', value='新条件', reason='结构已核实'),
                   dict(field='dependencies', value=[OWNER], reason='使用前序结果')]
        self.generator.describe.side_effect = [
            dict(self.plan, corrections=[changes[0], dict(changes[1], value=[RUN])]),
            dict(self.plan, corrections=changes)]
        self.agent.prepare('original', self.context, document=doc, ui_catalog={'card': {}},
                           dependency_context=({RUN, OWNER}, edges))
        self.assertEqual(edges, [dict(before=OWNER, after=RUN, reason='使用前序结果')])
        self.assertEqual(doc['analysis']['scene']['data_requirements'], '新条件')
        self.assertEqual(doc['analysis']['corrections'][0]['previous'], '原条件')
        self.env.resources.dry_run_pair.assert_called_once()

    def test_two_invalid_corrections_leave_no_passed_lifecycle(self):
        doc = dict(document_id=RUN, target_conditions=[], analysis=dict(scene=dict(base_scene='card', login_tables=[])))
        self.plan.update(corrections=[dict(field='data_requirements', value='缺少原因')],
                         uiAccess=dict(reads=[], writes=[], targets={}, unknown=[]))
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('original', self.context, document=doc, ui_catalog={'card': {}})
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.env.resources.dry_run_pair.assert_not_called()
        self.assertFalse((self.context.evidence_dir / 'lifecycle.json').exists())

    def test_retry_after_split_includes_current_implicit_parents(self):
        ids = Mock(shared_parents={}, implicit_parents={'parent': ['1']})
        ids.snapshot.return_value = {}
        group = Mock(docs={'a': {'target_conditions': []}}, changes=[{}], layers=[])
        def reject(plan, catalog):
            ids.implicit_parents = {'parent': ['1', '2']}
            raise ValueError('retry')
        group.resolve.side_effect = reject
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('original', self.context, group=group, id_allocator=ids, ui_catalog={})
        feedback = self.generator.prepare.call_args.args[0].split('【上一候选的校验反馈】')[1].splitlines()[0]
        self.assertEqual(json.loads(feedback)['implicitParents'], ids.implicit_parents)
        self.env.resources.dry_run_pair.assert_not_called()

    def test_format_error_is_repaired_and_records_distinct_stage(self):
        self.generator.prepare.side_effect = [PlanningOutputError('INVALID_DATA_PLAN', '缺少 setupSql'), PreparedData('candidate')]
        prepared = self.agent.prepare('original case', self.context)
        request = self.generator.prepare.call_args.args[0]
        self.assertIn('original case', request)
        self.assertIn("table_name='<表名>'", request)
        self.assertNotIn("table_name='card'", request)
        self.assertIn('缺少 setupSql', request)
        self.assertEqual(self.evidence(1)['error_stage'], 'format_error')
        self.assertTrue(self.evidence(2)['repaired'])
        self.assertEqual(self.agent.describe(prepared)['planning'], {'attempts': 2, 'repaired': True, 'status': 'VALIDATED'})
        self.env.resources.dry_run_pair.assert_called_once_with(self.plan['setupSql'], self.plan['teardownSql'], self.context)
        self.env.resources.execute_setup.assert_not_called()

    def test_policy_error_is_repaired_before_preflight(self):
        self.generator.describe.side_effect = [dict(self.plan, setupSql='DELETE FROM public.card;'), self.plan]
        self.agent.prepare('case', self.context)
        self.assertEqual(self.evidence(1)['error_stage'], 'policy_error')
        self.env.resources.dry_run_pair.assert_called_once()
        self.env.resources.execute_setup.assert_not_called()

    def test_missing_final_ui_scope_uses_existing_candidate_repair_before_preflight(self):
        final = dict(self.plan, uiAccess={'reads': [], 'writes': ['comment'], 'unknown': [], 'targets': {}})
        self.generator.describe.side_effect = [self.plan, final]
        prepared = self.agent.prepare('原文发表评论', self.context, ui_catalog={'card': {}, 'comment': {}})
        self.assertEqual(self.agent.describe(prepared)['uiAccess'], final['uiAccess'])
        self.assertIn('uiAccess', self.evidence(1)['reason'])
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.env.resources.dry_run_pair.assert_called_once()

    def test_legacy_text_in_new_ui_unknown_is_repaired_before_preflight(self):
        first = dict(self.plan, uiAccess={'reads': [], 'writes': [], 'targets': {},
                                          'unknown': ['查看可能更新状态']})
        second = dict(self.plan, uiAccess={'reads': [], 'writes': [], 'targets': {}, 'unknown': [
            {'description': '查看可能更新状态', 'impact': 'WRITE', 'tables': ['card'], 'reason': '未核验'}]})
        self.generator.describe.side_effect = [first, second]
        prepared = self.agent.prepare('original', self.context, ui_catalog={'card': {}})
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.assertIn('结构化', self.evidence(1)['reason'])
        self.assertEqual(self.agent.describe(prepared)['uiAccess'], second['uiAccess'])
        self.env.resources.dry_run_pair.assert_called_once()

    def test_missing_auxiliary_id_is_repaired_with_same_host_allocator(self):
        from tools.planning_ids import PlanningIDs
        catalog = {'card': {'primary_key': ['id'], 'id_type': 'int8'}}
        self.env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'NO', 'generated': 'NEVER'}]}
        self.env.occupied_ids.return_value = set()
        allocator = PlanningIDs(self.env, RUN, catalog, set(), [])
        received = []
        def generate(request, context, *, id_allocator):
            received.append(id_allocator)
            plan = dict(self.plan)
            if len(received) == 1:
                plan['setupSql'] = "INSERT INTO public.card (name) VALUES ('test');"
            else:
                number = id_allocator.allocate('card', 1)['ids'][0]
                plan['setupSql'] = "INSERT INTO public.card (id,name) VALUES (%s,'test');" % number
            self.generator.describe.return_value = plan
            return PreparedData('candidate')
        self.generator.prepare.side_effect = generate
        prepared = self.agent.prepare('original', self.context, id_allocator=allocator)
        self.assertEqual(received, [allocator, allocator])
        self.assertIn('allocate-ids', self.evidence(1)['reason'])
        self.assertEqual(self.agent.describe(prepared)['auxiliaryIds'], allocator.snapshot())
        self.env.resources.dry_run_pair.assert_called_once()

    def test_shared_user_preferences_reach_preflight_without_false_id_revision(self):
        from adapters import load_platform
        from tools.planning_ids import PlanningIDs
        self.env.platform = load_platform('4gaboards')
        self.env.ensure.return_value = {}
        self.env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'NO', 'generated': 'NEVER'}]}
        self.env.occupied_ids.return_value = set()
        catalog = {table: {'primary_key': ['id'], 'id_type': 'int8'} for table in ('user_account', 'user_prefs')}
        target = {'key': 'user', 'kind': 'user_account', 'binding': False, 'scope': 'ROW', 'row_id': '77'}
        ids = PlanningIDs(self.env, RUN, catalog, {'77'}, [target])
        self.generator.describe.return_value = dict(self.plan, inspectedTables=list(catalog), expectedSetupRows=2,
            setupSql="INSERT INTO public.user_account (id,username,email) VALUES (77,'shared','shared@e2e.test');"
                     "INSERT INTO public.user_prefs (id) VALUES (77);",
            teardownSql=cleanup_sql(['user_prefs', 'user_account']))
        self.env.resources.dry_run_pair.return_value = {'ok': True, 'registered_rows': 2, 'rolled_back': True}
        prepared = self.agent.prepare('create user', self.context, target_conditions=[target], id_allocator=ids)
        self.generator.prepare.assert_called_once()
        self.env.resources.dry_run_pair.assert_called_once()
        plan = self.agent.describe(prepared)
        self.assertEqual(plan['sharedPrimaryKeys'], {'user_prefs': {'parent': 'user_account', 'ids': ['77']}})
        self.assertIn('"user_prefs":"user_account"', self.generator.prepare.call_args.args[0])

    def test_allocated_target_mismatch_is_repaired_before_database_preflight(self):
        first = dict(self.plan, setupSql='INSERT INTO public.board (id) VALUES (9);',
                     teardownSql=cleanup_sql('board'), inspectedTables=['board'])
        second = dict(first, setupSql='INSERT INTO public.board (id) VALUES (10);')
        self.generator.describe.side_effect = [first, second]
        prepared = self.agent.prepare('original', self.context, target_conditions=[{
            'kind': 'board', 'key': 'main', 'binding': False, 'scope': 'ROW', 'mode': 'READ', 'row_id': '10'}])
        self.assertEqual(self.agent.describe(prepared)['planning']['attempts'], 2)
        self.assertEqual(self.evidence(1)['error_stage'], 'policy_error')
        self.env.resources.dry_run_pair.assert_called_once_with(second['setupSql'], second['teardownSql'], self.context)

    def test_database_error_and_row_count_mismatch_are_repairable(self):
        for first in ({'ok': False, 'rolled_back': True, 'sqlstate': '23502', 'table': 'card', 'column': 'name',
                       'constraint': '', 'reason': '必填字段缺失'},
                      {'ok': True, 'rolled_back': True, 'registered_rows': 0}):
            with self.subTest(first=first):
                self.env.resources.dry_run_pair.side_effect = [first, {'ok': True, 'rolled_back': True, 'registered_rows': 1}]
                self.agent.prepare('case', self.context)
                self.assertEqual(self.evidence(1)['error_stage'], 'db_dry_run_error')
                self.assertTrue(self.evidence(2)['repaired'])
                self.assertIn('db_dry_run_error', self.generator.prepare.call_args.args[0])
        self.env.resources.execute_setup.assert_not_called()

    def test_all_reference_errors_reach_one_revision_and_only_missing_keys_are_queried(self):
        from tests.support import logical_snapshot
        env = DirectEnvironment()
        env.foreign_keys = Mock(return_value=[])
        env.query = Mock(return_value='false')
        env.relation_snapshot = logical_snapshot(('card', 'board_id', 'board', 'id'),
                                                 ('card', 'list_id', 'list', 'id'))
        self.env.validate_worker_row = env.validate_worker_row
        tables = ['card', 'board', 'list']
        bad = dict(self.plan, inspectedTables=tables, expectedSetupRows=5, teardownSql=cleanup_sql(tables),
                   setupSql="INSERT INTO public.board (id) VALUES (10);"
                            "INSERT INTO public.card (id,board_id,list_id,unknown_id) VALUES "
                            "(1,10,20,9),(2,99,20,NULL),(3,'099',NULL,NULL);"
                            "INSERT INTO public.list (id) VALUES (20);")
        self.generator.describe.side_effect = [bad, self.plan]
        self.agent.prepare('case', self.context)
        env.query.assert_called_once()
        self.assertIn('row_id=99', env.query.call_args.args[0])
        reason = self.evidence(1)['reason']
        for detail in ('card.unknown_id', 'card.board_id', 'card.list_id', '前向引用',
                       '第 1 行', '第 2 行', '第 3 行'):
            self.assertIn(detail, reason)
        feedback = self.generator.prepare.call_args.args[0].split('【上一候选的校验反馈】')[1].splitlines()[0]
        self.assertEqual(json.loads(feedback)['reason'], reason)
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.env.resources.dry_run_pair.assert_called_once()

    def test_foreign_parent_diagnostic_reaches_revision(self):
        self.env.resources.dry_run_pair.side_effect = [
            {'ok': False, 'rolled_back': True, 'sqlstate': '23503', 'table': 'card',
             'column': 'cover_attachment_id', 'reason': '外键引用不合法'},
            {'ok': True, 'rolled_back': True, 'registered_rows': 1}]
        self.agent.prepare('case', self.context)
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.assertIn('cover_attachment_id', self.generator.prepare.call_args.args[0])
        self.assertTrue(self.evidence(2)['repaired'])

    def test_membership_role_legality_is_decided_by_database_preflight(self):
        self.plan['teardownSql'] = cleanup_sql('board_membership')
        self.plan.update(inspectedTables=['board_membership'], setupSql=
            "INSERT INTO public.board_membership (board_id,user_id,role) VALUES (1,2,'database_defined_role');")
        self.env.resources.dry_run_pair.return_value = {
            'ok': False, 'rolled_back': True, 'sqlstate': '23514',
            'table': 'board_membership', 'column': 'role', 'reason': 'role constraint rejected value'}
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('case', self.context)
        self.assertEqual(self.env.resources.dry_run_pair.call_count, 2)
        self.assertEqual(self.evidence(1)['error_stage'], 'db_dry_run_error')
        self.assertIn('role constraint rejected value', self.generator.prepare.call_args.args[0])
        self.env.resources.execute_setup.assert_not_called()

    def test_infrastructure_errors_never_trigger_model_revision(self):
        for code in ('TIMEOUT', 'START_FAILED', 'UNEXPECTED_TOOL', 'SKILL_NOT_LOADED', 'INVALID_OUTPUT', 'INCOMPLETE_OUTPUT'):
            with self.subTest(code=code):
                self.generator.prepare.reset_mock()
                self.generator.prepare.side_effect = IntegrationError('OpenCode', code)
                with self.assertRaisesRegex(IntegrationError, code):
                    self.agent.prepare('case', self.context)
                self.assertEqual(self.generator.prepare.call_count, 1)
                self.assertEqual(self.evidence(1)['status'], 'ERROR')
        self.env.resources.dry_run_pair.assert_not_called()

    def test_preflight_infrastructure_error_is_not_retried(self):
        self.env.resources.dry_run_pair.side_effect = IntegrationError('Data Control', 'DRY_RUN_DATABASE_ERROR')
        with self.assertRaisesRegex(IntegrationError, 'DRY_RUN_DATABASE_ERROR'):
            self.agent.prepare('case', self.context)
        self.assertEqual(self.generator.prepare.call_count, 1)
        self.assertEqual(self.evidence(1)['error_stage'], 'db_dry_run_error')

    def test_exhausted_formats_keep_both_records_without_executing(self):
        self.generator.prepare.side_effect = PlanningOutputError('INVALID_DATA_PLAN', '必须返回单个 JSON 对象')
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('case', self.context)
        self.assertEqual(self.generator.prepare.call_count, 2)
        self.assertEqual(self.evidence(2)['status'], 'REJECTED')
        self.assertFalse(self.evidence(2)['repaired'])
        self.env.resources.dry_run_pair.assert_not_called()

    def test_explicit_model_failure_is_not_a_repaired_success(self):
        self.generator.describe.return_value = {'status': 'FAIL', 'reason': 'missing evidence'}
        prepared = self.agent.prepare('case', self.context)
        self.assertFalse(self.agent.describe(prepared)['planning']['repaired'])
        self.assertEqual(self.evidence(1)['status'], 'FAIL')
        self.env.resources.dry_run_pair.assert_not_called()


class DryRunAdapterTests(unittest.TestCase):
    def setUp(self):
        self.env = DirectEnvironment()
        self.context = RunContext(RUN, 'case', Path('.'), lease_id=OWNER)
        self.sql = "INSERT INTO public.card (id,name) VALUES (1,'private input');"
        self.result = {'run_id': OWNER, 'creator_run_id': RUN, 'ok': True, 'rolled_back': True, 'registered_rows': 1}

    def query_result(self, result):
        envelope = {'execution': {'run_id': OWNER, 'creator_run_id': RUN, 'executed': True}, 'lifecycle': result}
        self.env.query = Mock(side_effect=['true', json.dumps(envelope)])
        return self.env.resources.dry_run_pair(self.sql, cleanup_sql(), self.context)

    def test_preflight_uses_registration_and_scoped_single_select(self):
        self.assertEqual(self.query_result(self.result)['registered_rows'], 1)
        sql = self.env.query.call_args.args[0]
        for value in ('data_control.apply_setup(', OWNER, RUN, 'INSERT INTO public.card', 'SQL_PAIR_ROLLBACK'):
            self.assertIn(value, sql)

    def test_repairable_database_diagnostics_drop_raw_messages(self):
        result = {**self.result, 'ok': False, 'sqlstate': '23505', 'table': 'card', 'column': 'id',
                  'constraint': 'card_pkey', 'message': 'private input', 'detail': 'private input'}
        actual = self.query_result(result)
        self.assertEqual(actual['sqlstate'], '23505')
        self.assertEqual(actual['constraint'], 'card_pkey')
        self.assertNotIn('private input', json.dumps(actual))
        self.assertIn('reason', actual)

    def test_infrastructure_and_unverified_rollback_fail_closed(self):
        for change in ({'ok': False, 'sqlstate': '42501'}, {'ok': False, 'sqlstate': 'P0001'},
                       {'ok': False, 'sqlstate': '22malformed'},
                       {'ok': False, 'sqlstate': '55P03'}, {'rolled_back': False},
                       {'creator_run_id': OWNER}, {'registered_rows': True}):
            with self.subTest(change=change), self.assertRaises(IntegrationError):
                self.query_result({**self.result, **change})

    def test_missing_capability_prevents_execution(self):
        self.env.query = Mock(return_value='false')
        with self.assertRaisesRegex(IntegrationError, 'DRY_RUN_CAPABILITY_UNVERIFIED'):
            self.env.resources.dry_run_pair(self.sql, cleanup_sql(), self.context)
        self.env.query.assert_called_once()


class PlanningOutputBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.helper = sql_tests.OpenCodeSQLTests()
        self.helper.setUp()
        self.addCleanup(self.helper.doCleanups)

    def test_only_completed_bad_answers_are_repairable(self):
        for text in ('', 'not a plan', '{}', '{"status":"READY","reason":"ok"}',
                     json.dumps(sql_tests.candidate()) + '\n{}'):
            with self.subTest(text=text):
                items = sql_tests.events()
                items[-2]['part']['text'] = text
                with self.assertRaises(PlanningOutputError) as error:
                    self.helper.run_events(items)
                self.assertTrue(error.exception.reason)

    def test_unfinished_stream_and_invalid_tool_events_are_not_format_errors(self):
        for items in (sql_tests.events()[:-1], sql_tests.events() + [{'type': 'unknown-event'}]):
            with self.subTest(items=items[-1]), self.assertRaises(IntegrationError) as error:
                self.helper.run_events(items)
            self.assertNotIsInstance(error.exception, PlanningOutputError)
