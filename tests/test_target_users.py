import os
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
from uuid import uuid4

from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import data_control_teardown_sql, validate_data_plan


RUN = '11111111-1111-4111-8111-111111111111'


def target_plan(run_id=RUN, actor='11', user='71'):
    return {'status': 'READY', 'expectedSetupRows': 2, 'inspectedTables': ['user_account', 'user_prefs'],
            'setupSql': f"INSERT INTO public.user_account (id,username,email,name,is_admin,created_by_id) "
                        f"VALUES ({user},'e2et{run_id.replace('-', '')[:10]}','{run_id}@e2e.invalid',"
                        f"'Target {run_id}',false,{actor});"
                        f"INSERT INTO public.user_prefs (id,subscribe_to_own_cards) VALUES ({user},false);",
            'teardownSql': data_control_teardown_sql(run_id)}


class TargetUserTests(TestCase):
    def environment(self):
        env = DirectEnvironment()
        env.named_parents = Mock(return_value={})
        env.state = {'id': 'direct', 'app': {},
                     'worker': {'user_id': '11', 'project_id': '21', 'board_id': '31'}}
        env.resources.lease_run = env.resources.case_run = RUN
        env.foreign_keys = lambda table: ([
            {'column': 'board_id', 'table': 'board', 'schema': 'public', 'key': 'id', 'keys': 1},
            {'column': 'user_id', 'table': 'user_account', 'schema': 'public', 'key': 'id', 'keys': 1},
        ] if table == 'board_membership' else [])
        env.query = lambda sql: 'true' if 'r.row_id=11' in sql or 'r.row_id=31' in sql else 'false'
        return env

    def validate(self, plan, env=None):
        env = env or self.environment()
        return validate_data_plan(plan, RUN, {'user_account', 'user_prefs', 'board_membership'},
                                  row_validator=env.validate_worker_row)

    def test_target_and_preferences_have_host_validated_identity_without_polluting_preferences(self):
        checked = self.validate(target_plan())
        self.assertEqual(checked['target_users'], [{'user_id': '71',
            'username': 'e2et' + RUN.replace('-', '')[:10], 'email': RUN + '@e2e.invalid'}])
        self.assertIn('user_prefs', checked['tables'])

    def test_existing_actor_and_foreign_creator_are_rejected(self):
        plans = [target_plan(user='11'), target_plan(actor='99')]
        for plan in plans:
            with self.subTest(sql=plan['setupSql']), self.assertRaises(ValueError):
                self.validate(plan)

    def test_preferences_cannot_point_at_existing_or_other_target(self):
        for user in ('72', '99'):
            plan = target_plan()
            plan['setupSql'] = plan['setupSql'].replace('VALUES (71,false)', f'VALUES ({user},false)')
            with self.subTest(user=user), self.assertRaises(ValueError):
                self.validate(plan)

    def test_new_target_can_join_own_board_but_not_another_workers_board(self):
        env = self.environment()
        for board in ('31', '32'):
            plan = target_plan()
            plan['setupSql'] += f"INSERT INTO public.board_membership (board_id,user_id,role) VALUES ({board},71,'viewer');"
            plan['expectedSetupRows'] = 3
            if board == '31':
                self.assertEqual(self.validate(plan, env)['expected_rows'], 3)
            else:
                with self.assertRaises(ValueError):
                    self.validate(plan, env)

    def test_data_agent_uses_normal_setup_for_target_preferences_and_exposes_validated_target(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            env.resources = Mock()
            env.resources.execute_setup.return_value = {'executed': True}
            env.resources.dry_run_setup.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 2}
            env.connect = Mock()
            env.connect.return_value.config.data_source_id = 1
            env.stats = Mock(side_effect=[{'ownedRows': 0}, {'ownedRows': 2}])
            generator = Mock()
            generator.prepare.return_value = PreparedData('target')
            generator.describe.return_value = target_plan()
            agent = DirectDataAgent(env, generator)
            context = RunContext(RUN, 'case#1', Path(tmp), lease_id=RUN)
            prepared = agent.prepare('Prepare a disposable user', context)
            agent.setup(prepared, context)
            env.resources.execute_setup.assert_called_once()
            self.assertEqual(agent.test_data(prepared)['target_users'][0]['user_id'], '71')
            self.assertNotIn('password', agent.test_data(prepared)['target_users'][0])

    def test_supplement_counts_new_rows_only_and_cannot_execute_twice(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            env.state['worker']['sandbox'] = True
            env.resources = Mock()
            env.resources.execute_setup.return_value = {'executed': True}
            env.resources.dry_run_setup.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 2}
            env.connect = Mock()
            env.connect.return_value.config.data_source_id = 1
            env.stats = Mock(side_effect=[{'ownedRows': 4}, {'ownedRows': 6}])
            generator = Mock()
            generator.prepare.return_value = PreparedData('target')
            generator.describe.return_value = target_plan()
            agent = DirectDataAgent(env, generator)
            context = RunContext(RUN, 'case#1', Path(tmp), lease_id=RUN)
            prepared = agent.prepare('Prepare an additional target', context)
            agent.setup(prepared, context)
            self.assertEqual(agent.test_data(prepared)['created_row_count'], 2)
            with self.assertRaisesRegex(ValueError, '不能重复造数'):
                agent.setup(prepared, context)
            env.resources.execute_setup.assert_called_once()


@skipUnless(os.environ.get('E2E_TARGET_USER_INTEGRATION') == '1', 'Opt-in local DB check; model construction blocked')
class LiveTargetUserTests(TestCase):
    def test_registered_target_reclamation_after_rename(self):
        with patch('tools.model_client.ModelClient.__init__', side_effect=AssertionError('Model calls forbidden')):
            env = DirectEnvironment()
            self.assertEqual(env.query('SELECT data_control.case_data_policy_version()::text;'), '4')
            run_id = str(uuid4())
            directory = Path(gettempdir()).resolve() / ('target-user-smoke-' + run_id)
            directory.mkdir(parents=True)
            context = RunContext(run_id, 'target-user-smoke', directory)
            user = str((uuid4().int & ((1 << 63) - 1)) or 1)
            plan = target_plan(run_id, user, user)
            validate_data_plan(plan, run_id, {'user_account', 'user_prefs'})
            try:
                env.resources.acquire(context)
                env.resources.execute_setup(plan['setupSql'], context)
                env.resources.execute_setup(
                    f"UPDATE public.user_account SET name='Changed target',username='changed_{user}',"
                    f"email='{user}@changed.invalid' WHERE id={user};", context)
            finally:
                env.resources.release(context)
            self.assertEqual(env.stats(run_id)['ownedRows'], 0)
            self.assertEqual(env.query(f'SELECT ((SELECT count(*) FROM public.user_account WHERE id={user}) '
                                       f'+ (SELECT count(*) FROM public.user_prefs WHERE id={user}))::text;'), '0')
            self.assertFalse(env.resources.lock.exists())
