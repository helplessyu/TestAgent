import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from schemas import RunContext
from tools.data_control import DataControl
from tools.direct_environment import DirectEnvironment
from tools.direct_data import DirectDataAgent
from schemas import PreparedData
from tools.sql_policy import validate_data_plan


def data_control_teardown_sql(run_id):
    return "SELECT data_control.cleanup_creator('%s'::uuid);" % run_id

ROOT = '042c1699-6cd4-4e5d-a811-9417706eb649'
CHILD = 'b31ae4e1-0ede-4577-84e1-18e57ac0643c'


class DataControlTests(unittest.TestCase):
    def test_tagged_browser_token_is_scoped_to_the_active_data_control(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            parent = RunContext(ROOT, 'scenario#shared', directory, lease_id=ROOT)
            child = RunContext(CHILD, 'case#1', directory, lease_id=ROOT)
            env.query.return_value = json.dumps({'run_id': ROOT, 'status': 'ACTIVE', 'tagged': True})
            data_control = DataControl(env, parent, signing_key='1' * 64)
            data_control.start(tagged=True)
            self.assertIn('data_control.start_tagged_run', env.query.call_args.args[0])
            token = data_control.browser_owner_token(child)
            owner, creator, signature = token.split('.')
            self.assertEqual((owner, creator, len(signature)), (ROOT, CHILD, 64))
            self.assertNotEqual(token, data_control.browser_owner_token(parent))
            with self.assertRaisesRegex(RuntimeError, 'DATA_CONTROL_BROWSER_OWNER_MISMATCH'):
                data_control.browser_owner_token(RunContext(CHILD, 'case#1', directory))

    def test_frozen_sql_is_bound_to_the_active_document_and_case(self):
        with TemporaryDirectory() as tmp:
            env = DirectEnvironment()
            env.client = Mock()
            context = RunContext(CHILD, 'case#1', Path(tmp), lease_id=ROOT)
            sql = f"INSERT INTO public.card (name) VALUES ('test {CHILD}');"
            saved = {'run_id': ROOT, 'creator_run_id': CHILD, 'executed': True, 'method': 'data_control'}
            env.query = Mock(side_effect=['true', json.dumps(saved)])
            self.assertEqual(env.resources.execute_setup(sql, context), saved)
            command = env.query.call_args.args[0]
            self.assertIn('data_control.apply_setup', command)
            self.assertIn(ROOT, command)
            self.assertIn(CHILD, command)
            self.assertEqual(json.loads((context.evidence_dir / 'setup-execution.json').read_text()), saved)

    def test_setup_rejects_missing_registry_without_legacy_fallback(self):
        with TemporaryDirectory() as tmp:
            env = DirectEnvironment()
            env.client = Mock()
            context = RunContext(ROOT, 'case#1', Path(tmp))
            sql = f"INSERT INTO public.card (name) VALUES ('test {ROOT}');"
            env.query = Mock(return_value='false')
            with self.assertRaisesRegex(Exception, 'DATA_CONTROL_SETUP_CAPABILITY_UNVERIFIED'):
                env.resources.execute_setup(sql, context)
            env.query.side_effect = ['true', RuntimeError('uncertain transaction result')]
            with self.assertRaisesRegex(RuntimeError, 'uncertain'):
                env.resources.execute_setup(sql, context)

    def test_markerless_card_membership_requires_host_owned_cleanup(self):
        plan = {'setupSql': 'INSERT INTO public.card_membership (card_id, user_id) VALUES (1, 2);',
                'teardownSql': data_control_teardown_sql(CHILD), 'expectedSetupRows': 1}
        self.assertEqual(validate_data_plan(plan, CHILD, {'card_membership'})['tables'], ['card_membership'])
        with self.assertRaises(ValueError):
            validate_data_plan({**plan, 'teardownSql': 'DELETE FROM public.card_membership WHERE card_id = 1;'},
                               CHILD, {'card_membership'})
        with self.assertRaises(ValueError):
            validate_data_plan({**plan, 'teardownSql': data_control_teardown_sql(ROOT)}, CHILD, {'card_membership'})
        self.assertEqual(validate_data_plan(
            {**plan, 'setupSql': 'INSERT INTO public.card (id) VALUES (1);'}, CHILD, {'card'})['tables'], ['card'])

    def test_board_membership_preserves_role_for_database_constraint_validation(self):
        plan = {'setupSql': "INSERT INTO public.board_membership (board_id, user_id, role) VALUES (1, 2, 'editor');",
                'teardownSql': data_control_teardown_sql(CHILD), 'expectedSetupRows': 1}
        self.assertEqual(validate_data_plan(plan, CHILD, {'board_membership'})['tables'], ['board_membership'])
        self.assertIn("'editor'", plan['setupSql'])
        self.assertNotIn(CHILD, plan['setupSql'])

    def test_root_teardown_does_not_run_unguarded_sql_after_data_control_is_closed(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = Mock(spec=['resources', 'client'])
            env.resources.cleanup_data_control.return_value = {'status': 'CLEAN', 'run_id': ROOT, 'remaining': 0}
            agent = DirectDataAgent(env, Mock())
            context = RunContext(ROOT, 'case#1', directory)
            agent.plans['plan'] = {'plan': {'execution': {'environment_id': 'direct', 'data_source_id': 1}},
                                   'context': context, 'tables': ['card'], 'setup_started': True,
                                   'frozen': {'teardownSql': 'DELETE FROM public.card WHERE name LIKE \'%marker%\''}}
            agent.teardown(PreparedData('plan'), context)
            self.assertEqual(agent.describe(PreparedData('plan'))['execution']['teardown']['method'], 'data_control')

    def environment(self, directory):
        # These tests isolate database lifecycle; filesystem cleanup has its own suite.
        files = patch.object(DataControl, '_cleanup_files')
        files.start()
        self.addCleanup(files.stop)
        env = DirectEnvironment()
        env.ensure = Mock(return_value={})
        env.resources.lock = directory / 'app.lock'
        env.query = Mock(return_value=json.dumps({'run_id': ROOT, 'status': 'ACTIVE'}))
        return env

    def test_acquire_starts_capture_before_any_browser_or_sql_write(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            env.resources.acquire(RunContext(ROOT, 'case#1', directory))
            self.assertTrue(env.query.called, 'Acquiring the application must start database capture')
            self.assertIn('data_control.start_run', env.query.call_args.args[0])
            self.assertEqual(json.loads((directory / 'data-control.json').read_text())['status'], 'ACTIVE')

    def test_cleanup_failure_keeps_application_lock_and_pending_identity(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            context = RunContext(ROOT, 'case#1', directory)
            env.resources.acquire(context)
            env.query.side_effect = RuntimeError('cannot safely clean')
            with self.assertRaises(RuntimeError):
                env.resources.release(context)
            self.assertTrue(env.resources.lock.exists())
            self.assertEqual(env.resources.lease_run, ROOT)
            self.assertEqual(json.loads((directory / 'data-control.json').read_text())['status'], 'DIRTY')

    def test_shared_case_cannot_close_the_document_data_control(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            parent = RunContext(ROOT, 'scenario#shared', directory, lease_id=ROOT)
            child = RunContext(CHILD, 'case#1', directory / 'child', lease_id=ROOT)
            env.resources.acquire(parent)
            env.query.reset_mock()
            env.query.side_effect = [json.dumps({'run_id': ROOT, 'creator_run_id': CHILD, 'status': 'ACTIVE'}),
                                     json.dumps({'run_id': ROOT, 'creator_run_id': CHILD, 'status': 'CLEAN', 'remaining': 0})]
            env.resources.acquire(child)
            env.resources.release(child)
            enter, finish = [call.args[0] for call in env.query.call_args_list]
            self.assertIn('data_control.enter_case', enter)
            self.assertIn('data_control.cleanup_creator', finish)
            self.assertIn(ROOT, enter)
            for sql in (enter, finish):
                self.assertIn(CHILD, sql)
            self.assertTrue(env.resources.lock.exists())

    def test_case_rejected_before_entering_does_not_touch_document_data_control(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            parent = RunContext(ROOT, 'scenario#shared', directory, lease_id=ROOT)
            child = RunContext(CHILD, 'case#1', directory / 'child', lease_id=ROOT)
            env.resources.acquire(parent)
            env.query.reset_mock()
            env.query.side_effect = RuntimeError('creator was never entered')
            env.resources.release(child)
            env.query.assert_not_called()
            self.assertEqual(env.resources.lease_run, ROOT)

    def test_release_requires_verified_cleanup_before_unlock(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            context = RunContext(ROOT, 'case#1', directory)
            env.resources.acquire(context)
            env.query.return_value = json.dumps({'run_id': ROOT, 'status': 'CLEAN', 'registered': 7,
                                                'deleted': 5, 'already_absent': 2, 'remaining': 0})
            env.resources.release(context)
            self.assertTrue(env.query.called, 'Release must clean database resources before unlocking')
            self.assertIn('data_control.finish_run', env.query.call_args.args[0])
            self.assertFalse(env.resources.lock.exists())
            self.assertEqual(json.loads((directory / 'data-control.json').read_text())['registered'], 7)

    def test_claim_of_clean_with_residue_does_not_unlock(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            context = RunContext(ROOT, 'case#1', directory)
            env.resources.acquire(context)
            env.query.return_value = json.dumps({'run_id': ROOT, 'status': 'CLEAN', 'remaining': 1})
            with self.assertRaises(Exception):
                env.resources.release(context)
            self.assertTrue(env.resources.lock.exists())

    def test_start_failure_persists_pending_data_control_and_keeps_lease(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            env.query.side_effect = RuntimeError('unknown database outcome')
            with self.assertRaises(RuntimeError):
                env.resources.acquire(RunContext(ROOT, 'case#1', directory))
            self.assertTrue(env.resources.lock.exists())
            self.assertEqual(json.loads((directory / 'data-control.json').read_text())['status'], 'DIRTY')

    def test_existing_application_lock_prevents_start(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            env.resources.lock.write_text(json.dumps({'run_id': CHILD}))
            with self.assertRaises(Exception):
                env.resources.acquire(RunContext(ROOT, 'case#1', directory))
            env.query.assert_not_called()

    def test_wrong_run_cleanup_result_does_not_unlock(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            env = self.environment(directory)
            context = RunContext(ROOT, 'case#1', directory)
            env.resources.acquire(context)
            env.query.return_value = json.dumps({'run_id': CHILD, 'status': 'CLEAN', 'remaining': 0})
            with self.assertRaises(Exception):
                env.resources.release(context)
            self.assertTrue(env.resources.lock.exists())
