import json
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch
from uuid import uuid4

import bcrypt

from runtime.case_identity import CaseIdentity
from runtime.document_sandbox import DocumentSandbox
from config import BrowserConfig
from schemas import RunContext
from tools.browser_evidence import AgentBrowserEvidence
from tools.browser_session import BrowserSession
from tools.direct_environment import DirectEnvironment
from tools.application_api import ApplicationAPI


RUN = '11111111-1111-4111-8111-111111111111'
CHILD = '22222222-2222-4222-8222-222222222222'


def prepare_identity(env, context, role):
    from tests.test_target_users import target_plan
    user_id = str((uuid4().int & ((1 << 63) - 1)) or 1)
    worker = env.state['worker']
    sql = target_plan(str(uuid4()), worker['user_id'], user_id)['setupSql']
    if role == 'admin':
        sql = sql.replace("false," + worker['user_id'], "true," + worker['user_id'])
    if role != 'target':
        membership = 'viewer' if role == 'viewer' else 'editor'
        sql += ("INSERT INTO public.board_membership (board_id,user_id,role,can_comment,created_by_id) "
                f"VALUES ({worker['board_id']},{user_id},'{membership}',"
                f"{'false' if role == 'viewer' else 'true'},{worker['user_id']});")
    if role == 'admin':
        sql += ("INSERT INTO public.project_manager (project_id,user_id,created_by_id) "
                f"VALUES ({worker['project_id']},{user_id},{worker['user_id']});")
    env.resources.acquire(context)
    env.resources.execute_setup(sql, context)
    return user_id


class CaseIdentityTests(TestCase):
    def environment(self):
        env = DirectEnvironment()
        env.state = {'app': {'baseUrl': 'http://localhost:1337', 'username': 'worker', 'password': 'worker-secret'},
                     'worker': {'user_id': '11', 'project_id': '21', 'board_id': '31', 'sandbox': True}}
        env.resources = Mock()
        env.case_account = {'user_id': '11', 'password': 'worker-secret'}
        return env

    def test_account_preparation_requires_explicit_numeric_id(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            identities = CaseIdentity(env, RunContext(CHILD, 'case#1', Path(tmp), lease_id=RUN))
            for role in ('member', 'viewer', 'admin'):
                with self.subTest(role=role), self.assertRaises(ValueError):
                    identities.prepare(role)
            env.resources.execute_setup.assert_not_called()

    def test_prepared_target_gets_private_login_secret_without_creating_records(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            app, worker = env.state['app'], env.state['worker']
            row = {'user_id': '71', 'username': 'prepared-admin', 'is_admin': True, 'has_password': False}
            default = {'user_id': '11', 'username': 'worker', 'is_admin': False, 'has_password': True}
            env.query = Mock(side_effect=lambda sql: json.dumps(default if 'WHERE u.id=11 ' in sql else row))
            identities = CaseIdentity(env, RunContext(CHILD, 'case#1', Path(tmp), lease_id=RUN))
            public = identities.prepare('71')
            password = identities.secret('71', 'password')
            self.assertNotEqual(password, app['password'])
            self.assertNotIn(password, json.dumps(public))
            self.assertTrue(bcrypt.checkpw(password.encode(), identities.accounts['71']['hash'].encode()))
            self.assertEqual(identities.prepare('71')['user_id'], '71')
            env.resources.execute_setup.assert_called_once()
            self.assertNotIn('INSERT', env.resources.execute_setup.call_args.args[0])
            self.assertEqual(env.state['app'], app)
            self.assertEqual(env.state['worker'], worker)
            self.assertEqual(identities.secret('11', 'password'), app['password'])

    def test_foreign_and_deleted_targets_cannot_be_used(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            env.query = Mock(return_value='{}')
            identities = CaseIdentity(env, RunContext(CHILD, 'case#1', Path(tmp), lease_id=RUN))
            for target in ('11', '999'):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    identities.prepare(target)
            env.resources.execute_setup.assert_not_called()
            self.assertEqual(env.state['app']['username'], 'worker')

    def test_unknown_target_password_is_not_overwritten(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            env.query = Mock(return_value=json.dumps({'user_id': '71', 'username': 'target', 'has_password': True}))
            identities = CaseIdentity(env, RunContext(CHILD, 'case#1', Path(tmp), lease_id=RUN))
            with self.assertRaisesRegex(Exception, '不能覆盖'):
                identities.prepare('71')
            env.resources.execute_setup.assert_not_called()

    def test_secret_fill_uses_stdin_and_rejects_non_password_fields(self):
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'), \
                patch('tools.browser_evidence.debug_event') as trace:
            browser = AgentBrowserEvidence({})
            browser._command = Mock(side_effect=['password', '[{"success":true}]'])
            browser.fill_secret('@password', 'private-test-secret')
            call = browser._command.call_args
            self.assertNotIn('private-test-secret', str(call.args))
            self.assertIn('private-test-secret', call.kwargs['stdin'])
            self.assertNotIn('private-test-secret', str(trace.call_args_list))
            browser._command = Mock(return_value='text')
            with self.assertRaises(ValueError):
                browser.fill_secret('@username', 'private-test-secret')
            self.assertEqual(browser._command.call_count, 1)

@skipUnless(os.environ.get('E2E_IDENTITY_INTEGRATION') == '1', 'Opt-in local API + database check; models blocked')
class LiveIdentityTests(TestCase):
    def login(self, env, identity, user_id, *, use_new_password=False):
        public_identity = identity.prepare(user_id)
        app = {**env.ensure()['app'], 'username': public_identity['username'],
               'password': identity.secret(user_id, 'new_password' if use_new_password else 'password')}
        public = ApplicationAPI('4gaBoards', app['baseUrl'])
        token = public.request('POST', '/api/access-tokens', {
            'emailOrUsername': app['username'], 'password': app['password']})['item']
        return ApplicationAPI('4gaBoards', app['baseUrl'], {'Authorization': 'Bearer ' + token})

    def test_temporary_roles_password_change_and_reclamation(self):
        with patch('tools.model_client.ModelClient.__init__', side_effect=AssertionError('Models forbidden')):
            env = DirectEnvironment()
            run_id = str(uuid4())
            directory = Path(gettempdir()).resolve() / ('identity-smoke-' + run_id)
            directory.mkdir(parents=True)
            root = RunContext(run_id, 'identity-smoke', directory)
            sandbox = DocumentSandbox(env, root)
            ids = []
            try:
                sandbox.open()
                baseline_app = env.state['app']
                for role in ('member', 'viewer', 'admin', 'target'):
                    case_dir = directory / role
                    case_dir.mkdir()
                    context = RunContext(str(uuid4()), role, case_dir, lease_id=run_id)
                    sandbox.open_case(context)
                    identity = CaseIdentity(env, context)
                    try:
                        user_id = prepare_identity(env, context, role)
                        public = identity.prepare(user_id)
                        ids.append(public['user_id'])
                        self.assertNotEqual(identity.secret(user_id, 'password'), baseline_app['password'])
                        api = self.login(env, identity, user_id)
                        actual = api.request('GET', '/api/users/me')['item']
                        self.assertEqual(str(actual['id']), public['user_id'])
                        self.assertEqual(actual['isAdmin'], role == 'admin')
                        if role != 'target':
                            board = env.query('SELECT role FROM public.board_membership WHERE board_id='
                                              + env.state['worker']['board_id'] + ' AND user_id=' + public['user_id'])
                            self.assertEqual(board, 'viewer' if role == 'viewer' else 'editor')
                        if role == 'admin':
                            self.assertIn('items', api.request('GET', '/api/users'))
                        if role == 'member':
                            old, new = identity.secret(user_id, 'password'), identity.secret(user_id, 'new_password')
                            api.request('PATCH', '/api/users/' + public['user_id'] + '/password',
                                        {'password': new, 'currentPassword': old})
                            self.assertEqual(str(self.login(env, identity, user_id, use_new_password=True).request('GET', '/api/users/me')['item']['id']), public['user_id'])
                            identity.login_succeeded(user_id, True)
                            self.assertEqual(identity.secret(user_id, 'password'), new)
                    finally:
                        sandbox.finish_case()
                    self.assertIs(env.state['app'], baseline_app)
            finally:
                sandbox.close()
            for user_id in ids:
                self.assertEqual(env.query('SELECT count(*)::text FROM public.user_account WHERE id=' + user_id), '0')
            self.assertFalse(env.resources.lock.exists())


@skipUnless(os.environ.get('E2E_IDENTITY_BROWSER') == '1', 'Opt-in real agent-browser login; models blocked')
class LiveIdentityBrowserTests(TestCase):
    def test_anonymous_secret_fill_and_admin_browser_switch(self):
        with patch('tools.model_client.ModelClient.__init__', side_effect=AssertionError('Models forbidden')):
            env = DirectEnvironment()
            run_id = str(uuid4())
            directory = Path(gettempdir()).resolve() / ('identity-browser-' + run_id)
            directory.mkdir(parents=True)
            sandbox = DocumentSandbox(env, RunContext(run_id, 'identity-browser', directory))
            sandbox.open()
            context = RunContext(str(uuid4()), 'browser#1', directory / 'case', lease_id=run_id)
            context.evidence_dir.mkdir()
            baseline_app = env.state['app']
            sandbox.open_case(context)
            session = BrowserSession(env)
            try:
                admin_id = prepare_identity(env, context, 'admin')
                session.start(context, BrowserConfig(command_timeout=30), time.monotonic() + 180)
                self.assertFalse(session.browser.started, 'Resource setup must not launch Chrome')
                self.assertIsNone(session.status()['host_login_user_id'])
                public = env.ensure()['worker']
                username = env.ensure()['app']['username']
                session.set_session('anonymous')
                session.browser.command('open', env.ensure()['app']['baseUrl'] + '/login')
                session.browser.command('wait', 'input[name="password"]')
                session.browser.command('snapshot', '-i')
                session.browser.command('fill', 'input[name="emailOrUsername"]', username)
                anonymous_session = session.browser.session
                session.fill_identity_secret('input[name="password"]', public['user_id'], 'password')
                self.assertEqual(session.browser.session, anonymous_session, 'Filling a secret must not restart Chrome')
                session.browser.command('click', 'button[type="submit"]')
                session.browser.command('wait', '--fn', '!document.querySelector(\'input[name="password"]\')')
                self.assertNotIn('/login', session.browser.command('get', 'url'))
                admin = session.set_session('authenticated', user_id=admin_id)
                self.assertTrue(admin['browser_initialized'])
                self.assertEqual(admin['host_login_user_id'], admin_id)
                self.assertNotEqual(session.browser.session, anonymous_session, 'Actual identity switches retain fresh-session isolation')
                self.assertNotIn('/login', session.browser.command('get', 'url'))
                session.observe()
            finally:
                session.close(context)
                self.assertTrue(session.stop(context), 'Browser stop unconfirmed; retain evidence and lock: ' + str(directory))
                env.resources.release(context)
                sandbox.close()
            self.assertTrue(env.state['app'] is baseline_app, '收尾后应恢复框架配置')
            self.assertFalse(env.resources.lock.exists())
            self.assertEqual(env.stats(run_id)['ownedRows'], 0)
            print('Identity browser evidence: ' + str(directory), flush=True)
