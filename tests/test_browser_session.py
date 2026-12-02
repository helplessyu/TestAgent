import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from config import BrowserConfig
from schemas import RunContext
from tests import test_case_identity as identity_tests
from tools.browser_cli import BrowserCLI
from tools.browser_session import BrowserSession


class BrowserEntryTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = identity_tests.CaseIdentityTests().environment()
        self.env.query = Mock(return_value=json.dumps({
            'user_id': '71', 'username': 'target', 'is_admin': True, 'has_password': False}))
        self.context = RunContext(identity_tests.CHILD, 'case#1', self.root, lease_id=identity_tests.RUN)
        self.created = []

        def factory(state, headed=False):
            browser = Mock(state=state, started=False, session='session-' + str(len(self.created)))
            browser.start.side_effect = lambda **kwargs: setattr(browser, 'started', True)
            browser.login.side_effect = lambda **kwargs: setattr(browser, 'started', True)
            browser.close.side_effect = lambda: setattr(browser, 'started', False)
            browser.command.return_value = 'page output'
            self.created.append(browser)
            return browser
        self.addCleanup(patch.stopall)
        patch('tools.browser_session.AgentBrowserEvidence', side_effect=factory).start()
        self.proxy = patch('tools.browser_session.OriginProxy').start().return_value
        self.session = BrowserSession(self.env)
        self.session.start(self.context, BrowserConfig(), time.monotonic() + 60)

    def test_start_only_prepares_resources(self):
        self.env.resources.acquire.assert_called_once_with(self.context)
        self.session.browser.login.assert_not_called()
        self.session.browser.command.assert_not_called()
        self.env.resources.browser_owner_token.assert_not_called()
        self.assertFalse(self.session.status()['browser_started'])
        self.assertEqual(self.session.status(), {
            'browser_started': False, 'browser_initialized': False, 'host_login_user_id': None})

    def test_first_open_starts_anonymous_browser_and_installs_owner_before_navigation(self):
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget, cli.provenance = self.root, BrowserConfig(), {}
        calls = []
        self.session.browser.start.side_effect = lambda **kwargs: (
            calls.append('initialize'), setattr(self.session.browser, 'started', True))
        self.session.browser.command.side_effect = lambda *args: calls.append(args) or 'opened'
        self.env.resources.browser_owner_token.return_value = 'owner-token'
        cli._cli(['open', '/login'])
        self.assertEqual(calls, ['initialize', ('open', 'http://localhost:1337/login')])
        self.session.browser.start.assert_called_once_with(owner_token='owner-token')
        self.session.browser.login.assert_not_called()

    def test_failed_cookie_initialization_is_retried_before_navigation(self):
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget = self.root, BrowserConfig()
        attempts = []
        def start(**kwargs):
            self.session.browser.started = True
            attempts.append('start')
            if len(attempts) == 1:
                raise RuntimeError('owner cookie not confirmed')
        self.session.browser.start.side_effect = start
        with self.assertRaises(RuntimeError):
            cli._cli(['open', '/login'])
        self.session.browser.command.assert_not_called()
        cli._cli(['open', '/login'])
        self.assertEqual(attempts, ['start', 'start'])
        self.session.browser.command.assert_called_once_with('open', 'http://localhost:1337/login')

    def test_observation_initializes_owned_browser_before_page_commands(self):
        def command(*args):
            if args[0] == 'screenshot':
                Path(args[1]).write_bytes(b'png evidence')
            return 'http://localhost:1337/login' if args == ('get', 'url') else 'snapshot'
        self.session.browser.command.side_effect = command
        self.session.observe()
        self.session.browser.start.assert_called_once()
        self.assertTrue(self.session.status()['browser_started'])

    def test_filling_target_password_does_not_change_browser_or_environment_identity(self):
        original_app, original_worker = self.env.state['app'], self.env.state['worker']
        browser = self.session.browser
        browser.started = True
        self.session.initialized = True
        result = self.session.fill_identity_secret('@password', '71', 'password')
        self.assertTrue(result['filled'])
        self.assertEqual(result['user_id'], '71')
        browser.login.assert_not_called()
        browser.close.assert_not_called()
        browser.command.assert_not_called()
        self.assertIs(self.session.browser, browser)
        self.assertIs(self.env.state['app'], original_app)
        self.assertIs(self.env.state['worker'], original_worker)
        self.assertIsNone(self.session.status()['host_login_user_id'])
        saved = json.loads((self.root / 'browser-state.json').read_text(encoding='utf-8'))
        self.assertIsNone(saved['host_login_user_id'])
        self.assertNotIn('authentication', saved)
        secret = browser.fill_secret.call_args.args[1]
        self.assertNotIn(secret, json.dumps(result))
        self.env.resources.execute_setup.assert_called_once()

    def test_authenticated_entry_logs_in_requested_account_without_board_navigation(self):
        result = self.session.set_session('authenticated', user_id='71')
        self.assertTrue(result['browser_initialized'])
        self.assertEqual(result['host_login_user_id'], '71')
        self.assertNotIn('authentication', result)
        self.session.browser.login.assert_called_once()
        self.session.browser.command.assert_not_called()
        self.assertEqual(self.session.browser.state['app']['username'], 'target')
        self.assertEqual(self.env.state['app']['username'], 'worker')

    def test_filling_another_accounts_secret_preserves_host_login_record(self):
        self.session.set_session('authenticated', user_id='71')
        self.env.query.return_value = json.dumps({
            'user_id': '11', 'username': 'worker', 'is_admin': False, 'has_password': True})
        result = self.session.fill_identity_secret('@password', '11', 'password')
        self.assertEqual(result['user_id'], '11')
        self.assertEqual(result['browser_state']['host_login_user_id'], '71')
        self.assertEqual(set(result['browser_state']), {
            'browser_started', 'browser_initialized', 'host_login_user_id'})
        self.session.browser.login.assert_called_once()

    def test_new_anonymous_browser_has_no_host_login_record(self):
        self.session.set_session('authenticated', user_id='71')
        previous = self.session.browser
        result = self.session.set_session('anonymous')
        self.assertIsNot(self.session.browser, previous)
        self.assertIsNone(result['host_login_user_id'])
        self.session.browser.command.assert_not_called()

    def test_failed_browser_stop_does_not_initialize_new_account_password(self):
        self.session.browser.started = True
        self.session.browser.close.side_effect = RuntimeError('still running')
        with self.assertRaisesRegex(RuntimeError, 'still running'):
            self.session.set_session('authenticated', user_id='71')
        self.env.resources.execute_setup.assert_not_called()

    def test_failed_login_propagates_error_without_implicit_retry(self):
        self.session.browser.login.side_effect = RuntimeError('login rejected')
        with self.assertRaisesRegex(RuntimeError, 'login rejected'):
            self.session.set_session('authenticated', user_id='71')
        self.session.browser.login.assert_called_once()
        self.assertIsNone(self.session.status()['host_login_user_id'])

    def test_page_actions_do_not_track_login_or_rewrite_lifecycle_state(self):
        self.session.set_session('authenticated', user_id='71')
        self.assertNotIn('authentication', self.session.status())
        state_path = self.root / 'browser-state.json'
        before = state_path.read_bytes()
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget = self.root, BrowserConfig()
        for args in (['open', '/login'], ['get', 'url'], ['fill', '@name', 'value'], ['click', '@submit']):
            result = cli._cli(args)
            self.assertNotIn('authentication', result['browser_state'])
            self.assertEqual(result['browser_state']['host_login_user_id'], '71')
        self.assertEqual(state_path.read_bytes(), before)
        self.session.browser.login.assert_called_once()
        self.assertEqual(len(self.created), 1)

    def test_close_before_browser_was_used_still_stops_proxy(self):
        self.session.close(self.context)
        self.assertTrue(self.session.stop(self.context))
        self.proxy.close.assert_called_once()

    def test_invalid_authentication_target_is_rejected_before_browser_changes(self):
        for mode, kwargs in [('anonymous', {'user_id': '71'}),
                             ('authenticated', {}), ('authenticated', {'user_id': '../71'})]:
            with self.subTest(mode=mode, kwargs=kwargs), self.assertRaises(ValueError):
                self.session.set_session(mode, **kwargs)
        self.session.browser.close.assert_not_called()
        self.session.browser.login.assert_not_called()


@skipUnless(os.environ.get('E2E_LOCAL_BROWSER') == '1', 'Opt-in real Chrome against a local fixture; no database/models')
class LocalBrowserEntryTests(TestCase):
    def test_anonymous_entry_secret_fill_and_explicit_authentication(self):
        requests = []
        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append((self.path, self.headers.get('Cookie', '')))
                content = (b'<html><body>Authenticated</body></html>' if self.path == '/done' else
                    b'<html><body><form action="/session" method="post">'
                    b'<input name="emailOrUsername"><input name="password" type="password">'
                    b'<button type="submit">Log in</button></form></body></html>')
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.send_header('Content-Length', str(len(content)))
                self.end_headers()
                self.wfile.write(content)

            def do_POST(self):
                self.rfile.read(int(self.headers.get('Content-Length', 0)))
                requests.append((self.path, self.headers.get('Cookie', '')))
                self.send_response(303)
                self.send_header('Location', '/done')
                self.send_header('Content-Length', '0')
                self.end_headers()

            def log_message(self, *args):
                pass

        with TemporaryDirectory(prefix='browser-entry-live-') as folder:
            server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            env = identity_tests.CaseIdentityTests().environment()
            env.state['app']['baseUrl'] = 'http://127.0.0.1:' + str(server.server_port)
            env.query = Mock(return_value=json.dumps({
                'user_id': '11', 'username': 'worker', 'is_admin': False, 'has_password': True}))
            env.resources.browser_owner_token.return_value = 'local-owner-token'
            context = RunContext(identity_tests.CHILD, 'local-browser#1', Path(folder), lease_id=identity_tests.RUN)
            session = BrowserSession(env)
            cli = BrowserCLI()
            cli.tools, cli.environment, cli.context = session, env, context
            cli.directory, cli.budget, cli.provenance = Path(folder), BrowserConfig(command_timeout=30), {}
            try:
                session.start(context, cli.budget, time.monotonic() + 120)
                self.assertFalse(session.browser.started)
                self.assertEqual(requests, [])
                cli._cli(['open', '/login'])
                first_session = session.browser.session
                cli._cli(['snapshot', '-i'])
                cli._cli(['fill', 'input[name="emailOrUsername"]', 'worker'])
                filled = session.fill_identity_secret('input[name="password"]', '11', 'password')
                self.assertEqual(session.browser.session, first_session)
                self.assertTrue(filled['filled'])
                self.assertNotIn('worker-secret', json.dumps(filled))
                self.assertFalse(any(path == '/session' for path, _ in requests))
                cli._cli(['click', 'button[type="submit"]'])
                cli._cli(['wait', '--url', '**/done'])
                self.assertNotIn('authentication', session.status())
                self.assertIsNone(session.status()['host_login_user_id'])
                session.set_session('authenticated', user_id='11')
                self.assertNotEqual(session.browser.session, first_session)
                self.assertTrue(session.status()['browser_initialized'])
                self.assertEqual(session.status()['host_login_user_id'], '11')
                session.observe()
                self.assertTrue(requests)
                self.assertTrue(all('e2eRopeOwner=local-owner-token' in cookie for _, cookie in requests))
                env.resources.execute_setup.assert_not_called()
            finally:
                session.close(context)
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)
            self.assertTrue(session.stop(context))
