import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock
from uuid import uuid4

from exceptions import DataPlanRejected, IntegrationError, PlanningOutputError
from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import data_control_teardown_sql
from contracts.data_plan import sql_literal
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
        self.env.resources.dry_run_setup.return_value = {'ok': True, 'registered_rows': 1, 'rolled_back': True}
        self.generator.prepare.return_value = PreparedData('candidate')
        self.plan = {'status': 'GENERATED', 'reason': 'candidate', 'inspectedTables': ['card'],
                     'setupSql': "INSERT INTO public.card (id,name) VALUES (1,'test');",
                     'teardownSql': data_control_teardown_sql(RUN), 'expectedSetupRows': 1}
        self.generator.describe.return_value = self.plan
        self.agent = DirectDataAgent(self.env, self.generator)

    def evidence(self, attempt):
        return json.loads((self.context.evidence_dir / f'data-candidate-{attempt}.json').read_text(encoding='utf-8'))

    def test_format_error_is_repaired_and_records_distinct_stage(self):
        self.generator.prepare.side_effect = [PlanningOutputError('INVALID_DATA_PLAN', '缺少 setupSql'), PreparedData('candidate')]
        prepared = self.agent.prepare('original case', self.context)
        request = self.generator.prepare.call_args.args[0]
        self.assertIn('original case', request)
        self.assertIn('缺少 setupSql', request)
        self.assertEqual(self.evidence(1)['error_stage'], 'format_error')
        self.assertTrue(self.evidence(2)['repaired'])
        self.assertEqual(self.agent.describe(prepared)['planning'], {'attempts': 2, 'repaired': True, 'status': 'VALIDATED'})
        self.env.resources.dry_run_setup.assert_called_once_with(self.plan['setupSql'], self.context)
        self.env.resources.execute_setup.assert_not_called()

    def test_policy_error_is_repaired_before_preflight(self):
        self.generator.describe.side_effect = [dict(self.plan, setupSql='DELETE FROM public.card;'), self.plan]
        self.agent.prepare('case', self.context)
        self.assertEqual(self.evidence(1)['error_stage'], 'policy_error')
        self.env.resources.dry_run_setup.assert_called_once()
        self.env.resources.execute_setup.assert_not_called()

    def test_database_error_and_row_count_mismatch_are_repairable(self):
        for first in ({'ok': False, 'rolled_back': True, 'sqlstate': '23502', 'table': 'card', 'column': 'name',
                       'constraint': '', 'reason': '必填字段缺失'},
                      {'ok': True, 'rolled_back': True, 'registered_rows': 0}):
            with self.subTest(first=first):
                self.env.resources.dry_run_setup.side_effect = [first, {'ok': True, 'rolled_back': True, 'registered_rows': 1}]
                self.agent.prepare('case', self.context)
                self.assertEqual(self.evidence(1)['error_stage'], 'db_dry_run_error')
                self.assertTrue(self.evidence(2)['repaired'])
                self.assertIn('db_dry_run_error', self.generator.prepare.call_args.args[0])
        self.env.resources.execute_setup.assert_not_called()

    def test_membership_role_legality_is_decided_by_database_preflight(self):
        self.plan.update(inspectedTables=['board_membership'], setupSql=
            "INSERT INTO public.board_membership (board_id,user_id,role) VALUES (1,2,'database_defined_role');")
        self.env.resources.dry_run_setup.return_value = {
            'ok': False, 'rolled_back': True, 'sqlstate': '23514',
            'table': 'board_membership', 'column': 'role', 'reason': 'role constraint rejected value'}
        with self.assertRaises(DataPlanRejected):
            self.agent.prepare('case', self.context)
        self.assertEqual(self.env.resources.dry_run_setup.call_count, 2)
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
        self.env.resources.dry_run_setup.assert_not_called()

    def test_preflight_infrastructure_error_is_not_retried(self):
        self.env.resources.dry_run_setup.side_effect = IntegrationError('Data Control', 'DRY_RUN_DATABASE_ERROR')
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
        self.env.resources.dry_run_setup.assert_not_called()

    def test_explicit_model_failure_is_not_a_repaired_success(self):
        self.generator.describe.return_value = {'status': 'FAIL', 'reason': 'missing evidence'}
        prepared = self.agent.prepare('case', self.context)
        self.assertFalse(self.agent.describe(prepared)['planning']['repaired'])
        self.assertEqual(self.evidence(1)['status'], 'FAIL')
        self.env.resources.dry_run_setup.assert_not_called()

    def test_formal_setup_failure_does_not_restart_planning_or_preflight(self):
        prepared = self.agent.prepare('case', self.context)
        self.env.stats.return_value = {'ownedRows': 0}
        self.env.resources.execute_setup.side_effect = IntegrationError('Chat2DB', 'NETWORK_ERROR')
        with self.assertRaisesRegex(IntegrationError, 'NETWORK_ERROR'):
            self.agent.setup(prepared, self.context)
        self.assertEqual(self.generator.prepare.call_count, 1)
        self.env.resources.dry_run_setup.assert_called_once()
        self.env.resources.execute_setup.assert_called_once()
        self.assertEqual(self.agent.describe(prepared)['execution']['setup_status'], 'UNCERTAIN')
        saved = json.loads((self.context.evidence_dir / 'lifecycle.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['execution']['setup_status'], 'UNCERTAIN')

    def test_formal_row_count_mismatch_persists_failure(self):
        prepared = self.agent.prepare('case', self.context)
        self.env.stats.side_effect = [{'ownedRows': 0}, {'ownedRows': 0}]
        self.env.resources.execute_setup.return_value = {'executed': True}
        with self.assertRaisesRegex(IntegrationError, 'ROW_COUNT_MISMATCH'):
            self.agent.setup(prepared, self.context)
        saved = json.loads((self.context.evidence_dir / 'lifecycle.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['execution']['setup_status'], 'FAIL')


class DryRunAdapterTests(unittest.TestCase):
    def setUp(self):
        self.env = DirectEnvironment()
        self.context = RunContext(RUN, 'case', Path('.'), lease_id=OWNER)
        self.sql = "INSERT INTO public.card (id,name) VALUES (1,'private input');"
        self.result = {'run_id': OWNER, 'creator_run_id': RUN, 'ok': True, 'rolled_back': True, 'registered_rows': 1}

    def query_result(self, result):
        self.env.query = Mock(side_effect=['true', json.dumps(result)])
        return self.env.resources.dry_run_setup(self.sql, self.context)

    def test_preflight_uses_registration_and_scoped_single_select(self):
        self.assertEqual(self.query_result(self.result)['registered_rows'], 1)
        sql = self.env.query.call_args.args[0]
        for value in ('SELECT data_control.dry_run_setup(', OWNER, RUN, 'INSERT INTO public.card'):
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
            self.env.resources.dry_run_setup(self.sql, self.context)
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


@unittest.skipUnless(os.environ.get('E2E_PREFLIGHT_INTEGRATION') == '1', 'Opt-in local PostgreSQL, no models')
class PostgreSQLPreflightTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.env = DirectEnvironment()
        self.context = RunContext(str(uuid4()), 'preflight-integration', Path(temp.name))
        self.env.resources.acquire(self.context)
        self.addCleanup(self.env.resources.release, self.context)
        self.seed, self.trial = [str((uuid4().int & ((1 << 63) - 1)) or 1) for _ in range(2)]
        self.env.resources.execute_setup(self.user_sql(self.seed), self.context)

    def user_sql(self, user):
        return ("INSERT INTO public.user_account (id,username,email,name,is_admin,created_by_id) "
                f"VALUES ({user},'p{user}','p{user}@e2e.invalid','preflight own data',false,{user});")

    def assert_candidate_absent(self):
        actual = json.loads(self.env.query(
            f"SELECT json_build_object('users',(SELECT count(*) FROM public.user_account WHERE id={self.trial}),"
            f"'prefs',(SELECT count(*) FROM public.user_prefs WHERE id={self.trial}),"
            "'registrations',(SELECT count(*) FROM data_control.resources WHERE run_id="
            + sql_literal(self.context.run_id) + '::uuid));'))
        self.assertEqual(actual, {'users': 0, 'prefs': 0, 'registrations': 1})

    def test_real_candidate_errors_repair_and_preflight_rows_are_always_rolled_back(self):
        good = self.user_sql(self.trial) + (
            f'INSERT INTO public.user_prefs (id,subscribe_to_own_cards) VALUES ({self.trial},false);')
        bad_candidates = [
            (good.replace(f'({self.trial},false)', f'({self.trial},NULL)'), '23502'),
            (good.replace(f'({self.trial},false)', f"({self.trial},'private_bad_bool'::boolean)"), '22P02'),
            (good + f'INSERT INTO public.user_prefs (id,subscribe_to_own_cards) VALUES ({self.trial},false);', '23505'),
        ]
        for sql, state in bad_candidates:
            with self.subTest(state=state):
                result = self.env.resources.dry_run_setup(sql, self.context)
                self.assertEqual(result['sqlstate'], state)
                self.assertNotIn('private_bad_bool', json.dumps(result))
                self.assert_candidate_absent()
        self.assertEqual(self.env.resources.dry_run_setup(good, self.context)['registered_rows'], 2)
        self.assert_candidate_absent()
        generator = Mock()
        generator.prepare.return_value = PreparedData('live-repair')
        base = {'status': 'GENERATED', 'reason': 'test', 'inspectedTables': ['user_account', 'user_prefs'],
                'expectedSetupRows': 2, 'teardownSql': data_control_teardown_sql(self.context.run_id)}
        generator.describe.side_effect = [dict(base, setupSql=bad_candidates[0][0]), dict(base, setupSql=good)]
        agent = DirectDataAgent(self.env, generator)
        prepared = agent.prepare('Prepare own disposable records', self.context)
        self.assertTrue(agent.describe(prepared)['planning']['repaired'])
        self.assertEqual(generator.prepare.call_count, 2)
        self.assert_candidate_absent()

    def test_deferred_constraints_are_checked_and_management_fixture_is_rolled_back(self):
        table = 'preflight_' + uuid4().hex
        sql = (f'CREATE TABLE data_control.{table} (id bigint UNIQUE DEFERRABLE INITIALLY DEFERRED);'
               f'INSERT INTO data_control.{table} VALUES (1),(1);')
        result = json.loads(self.env.query("SELECT data_control.dry_run_setup('%s'::uuid,'%s'::uuid,%s)::text;"
            % (self.context.run_id, self.context.run_id, sql_literal(sql))))
        self.assertFalse(result['ok'])
        self.assertEqual(result['sqlstate'], '23505')
        self.assertTrue(result['rolled_back'])
        self.assertEqual(self.env.query("SELECT (to_regclass('data_control.%s') IS NULL)::text;" % table), 'true')

    def test_cleanup_lock_survives_the_preflight_subtransaction_rollback(self):
        run = sql_literal(self.context.run_id)
        result = json.loads(self.env.query(
            "SELECT json_build_object('result',probe.result,'lock_held',EXISTS ("
            "SELECT 1 FROM pg_locks WHERE pid=pg_backend_pid() AND locktype='advisory' "
            "AND objid=514326901 AND mode='ShareLock' AND granted AND probe.result->>'ok'='true')) "
            'FROM (WITH probe AS MATERIALIZED (SELECT data_control.dry_run_setup('
            + run + '::uuid,' + run + "::uuid,'SELECT 1;') AS result) SELECT result FROM probe) probe;"))
        self.assertTrue(result['result']['ok'])
        self.assertTrue(result['lock_held'])

    def test_oversized_samples_are_bounded_before_database_transport(self):
        from tools.chat2db_cli import Chat2DBCLI

        large = 'x' * 16000
        self.env.resources.execute_setup(
            'UPDATE public.user_account SET name=' + sql_literal(large) + f' WHERE id={self.seed};',
            self.context)
        self.env.resources.execute_setup(
            'INSERT INTO public.user_prefs (id,subscribe_to_own_cards,theme_custom_colors) '
            f'VALUES ({self.seed},false,' + sql_literal(json.dumps({'large': large})) + '::jsonb);', self.context)
        config = self.env.connect().config
        cli = Chat2DBCLI(config, environment=self.env, context=self.context, schema_mode='enriched')
        for table, column in (('user_account', 'name'), ('user_prefs', 'theme_custom_colors')):
            with self.subTest(table=table):
                result = cli.run(['db', 'table', '--data-source-id', str(config.data_source_id),
                                  '--database', config.database_name, '--schema', 'public', '--table', table, '--json'])
                self.assertTrue(result['ok'])
                samples = result['data']['samples']
                self.assertEqual(len(samples), 1)
                self.assertLessEqual(len(json.dumps(samples, ensure_ascii=False).encode('utf-8')), 4100)
                row = samples[0]
                omitted = row if row.get('__sample_omitted__') is True else row[column]
                self.assertIs(omitted['__sample_omitted__'], True)


if __name__ == '__main__':
    unittest.main()
