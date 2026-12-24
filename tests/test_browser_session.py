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
from tools.browser_evidence import BrowserCommandError
from tools.browser_session import BrowserSession


class BrowserEntryTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.env = identity_tests.CaseIdentityTests().environment()
        self.env.state['platform'] = '4gaboards'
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
        self.factory = factory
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

    def test_failed_initialization_retries_once_with_a_new_stopped_session_before_navigation(self):
        from tools.browser_evidence import BrowserCommandError
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget = self.root, BrowserConfig()
        old = self.session.browser
        def start(**kwargs):
            old.started = True
            raise BrowserCommandError(['batch'], 'BROWSER_COMMAND_TIMEOUT')
        old.start.side_effect = start
        cli._cli(['open', '/login'])
        self.assertEqual(len(self.created), 2)
        self.assertIsNot(self.session.browser, old)
        old.close.assert_called_once()
        old.command.assert_not_called()
        self.session.browser.command.assert_called_once_with('open', 'http://localhost:1337/login')
        self.assertTrue(self.session.status()['browser_initialized'])

    def test_second_initialization_failure_aborts_and_blocks_further_attempts(self):
        from exceptions import IntegrationError
        from tools.browser_evidence import BrowserCommandError
        error = BrowserCommandError(['batch'], 'BROWSER_COMMAND_TIMEOUT')
        old = self.session.browser
        old.start.side_effect = error
        new = self.factory(self.env.ensure())
        new.start.side_effect = error
        with patch('tools.browser_session.AgentBrowserEvidence', return_value=new):
            with self.assertRaises(IntegrationError) as caught:
                self.session.ensure_browser()
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        for action in (self.session.ensure_browser, lambda: self.session.set_session('anonymous')):
            with self.assertRaises(IntegrationError):
                action()
        old.start.assert_called_once()
        new.start.assert_called_once()

    def test_unconfirmed_stop_aborts_without_creating_a_new_browser(self):
        from exceptions import IntegrationError
        from tools.browser_evidence import BrowserCommandError
        old = self.session.browser
        old.start.side_effect = BrowserCommandError(['batch'], 'BROWSER_COMMAND_TIMEOUT')
        old.close.side_effect = RuntimeError('stop not confirmed')
        with self.assertRaises(IntegrationError) as caught:
            self.session.ensure_browser()
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        with self.assertRaises(IntegrationError):
            self.session.ensure_browser()
        self.assertEqual(len(self.created), 1)
        old.start.assert_called_once()
        old.close.assert_called_once()
        self.session.close(self.context)
        self.assertFalse(self.session.stop(self.context))
        cleanup = json.loads((self.root / 'browser-cleanup.json').read_text(encoding='utf-8'))
        self.assertEqual(cleanup['cleanup_status'], 'DIRTY')

    def test_navigation_timeout_is_not_replayed_as_initialization_recovery(self):
        from tools.browser_evidence import BrowserCommandError
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget = self.root, BrowserConfig()
        self.session.browser.command.side_effect = BrowserCommandError(['open'], 'BROWSER_COMMAND_TIMEOUT')
        with self.assertRaises(BrowserCommandError):
            cli._cli(['open', '/login'])
        self.assertEqual(len(self.created), 1)
        self.session.browser.command.assert_called_once_with('open', 'http://localhost:1337/login')

    def test_nontransient_initialization_failure_is_not_retried(self):
        from exceptions import IntegrationError
        self.session.browser.start.side_effect = RuntimeError('invalid initialization result')
        with self.assertRaises(IntegrationError) as caught:
            self.session.ensure_browser()
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        self.assertEqual(len(self.created), 1)
        self.session.browser.start.assert_called_once()

    def test_expired_phase_budget_does_not_start_a_replacement_browser(self):
        from exceptions import IntegrationError
        self.session.deadline = time.monotonic() - 1
        with self.assertRaises(IntegrationError) as caught:
            self.session.ensure_browser()
        self.assertEqual(caught.exception.code, 'BROWSER_SESSION_ABORTED')
        self.assertEqual(len(self.created), 1)
        self.session.browser.start.assert_not_called()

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
        with self.assertRaisesRegex(RuntimeError, 'BROWSER_STOP_NOT_CONFIRMED'):
            self.session.set_session('authenticated', user_id='71')
        self.env.resources.execute_setup.assert_not_called()

    def test_failed_login_propagates_error_without_implicit_retry(self):
        self.session.browser.login.side_effect = RuntimeError('login rejected')
        with self.assertRaisesRegex(RuntimeError, 'HOST_LOGIN_FAILED'):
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

    def test_transient_login_timeout_retries_once_with_fresh_browser(self):
        first = self.session.browser
        first.login.side_effect = BrowserCommandError(['auth', 'login'], 'BROWSER_COMMAND_TIMEOUT')
        result = self.session.set_session('authenticated', user_id='71')
        self.assertTrue(result['browser_initialized'])
        self.assertEqual(result['host_login_user_id'], '71')
        self.assertEqual(len(self.created), 2)
        first.close.assert_called_once()
        self.created[1].start.assert_called_once()
        self.created[1].login.assert_called_once()
        self.env.resources.execute_setup.assert_called_once()

    def test_repeated_login_timeout_records_sanitized_diagnostic_without_secrets(self):
        err = BrowserCommandError(['auth', 'login'], 'BROWSER_COMMAND_TIMEOUT')
        original_new = self.session._new_browser

        def make_failing():
            original_new()
            self.session.browser.login.side_effect = err

        self.session.browser.login.side_effect = err
        with patch.object(self.session, '_new_browser', side_effect=make_failing):
            with self.assertRaises(RuntimeError) as caught:
                self.session.set_session('authenticated', user_id='71')
        self.assertIn('HOST_LOGIN_FAILED: BROWSER_COMMAND_TIMEOUT; auth.login', str(caught.exception))
        saved = json.loads((self.root / 'browser-state.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['failure'], 'HOST_LOGIN_FAILED')
        self.assertEqual(saved['failure_detail'], {'code': 'BROWSER_COMMAND_TIMEOUT', 'cause': 'auth.login'})
        self.assertNotIn('secret', json.dumps(saved))

    def test_non_transient_login_error_keeps_sanitized_type_only(self):
        self.session.browser.login.side_effect = RuntimeError('raw-secret-password')
        with self.assertRaises(RuntimeError) as caught:
            self.session.set_session('authenticated', user_id='71')
        self.assertIn('HOST_LOGIN_FAILED: RuntimeError', str(caught.exception))
        self.assertNotIn('raw-secret-password', str(caught.exception))
        saved = json.loads((self.root / 'browser-state.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['failure_detail'], {'error': 'RuntimeError'})

    def test_browser_cli_allows_drag_with_two_targets_and_rejects_bad_args(self):
        cli = BrowserCLI()
        cli.tools, cli.environment, cli.context = self.session, self.env, self.context
        cli.directory, cli.budget = self.root, BrowserConfig()
        cli._cli(['drag', '@e1', '@e2'])
        cli._cli(['drag', '@e1', '@e2', '--human'])
        self.session.browser.command.assert_any_call('drag', '@e1', '@e2')
        self.session.browser.command.assert_any_call('drag', '@e1', '@e2', '--human')
        for bad in (['drag'], ['drag', '@e1'], ['drag', '@e1', '@e2', '@e3'],
                    ['drag', ' ', '@e2'], ['drag', '-1', '@e2'],
                    ['drag', '@e1', '@e2', '--force'], ['drag', '@e1', '@e2', '--session', 'x']):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                cli._cli(bad)


class ObservationFallbackTests(TestCase):
    setUp = BrowserEntryTests.setUp

    def configure(self, *, snapshot_error=None, overrides=None):
        from tools.browser_evidence import BrowserCommandError
        error = snapshot_error or BrowserCommandError(['snapshot'], 'BROWSER_COMMAND_FAILED', returncode=1)
        self.session.initialized = self.session.browser.started = True
        overrides = overrides or {}
        def command(*args):
            if args in overrides:
                value = overrides[args]
                if isinstance(value, Exception):
                    raise value
                return value
            if args[0] == 'snapshot':
                raise error
            if args == ('get', 'url'):
                return 'http://localhost:1337/boards/15'
            if args == ('get', 'title'):
                return 'Large board'
            if args[:2] == ('get', 'text'):
                return 'Board toolbar and export control'
            if args[0] == 'screenshot':
                Path(args[1]).write_bytes(b'actual screenshot')
                return 'Saved'
            raise AssertionError(args)
        self.session.browser.command.side_effect = command

    def test_snapshot_failure_keeps_url_screenshot_and_marked_local_text_evidence(self):
        self.configure()
        result = self.session.observe()
        self.assertTrue(result['snapshot_unavailable'])
        self.assertEqual(result['snapshot'], '')
        self.assertIn('Large board', result['fallback_text'])
        self.assertIn('export control', result['fallback_text'])
        self.assertEqual(result['snapshot_error']['code'], 'BROWSER_COMMAND_FAILED')
        self.assertIn('exit_code=1', result['snapshot_error']['cause'])
        saved = json.loads(Path(result['evidence_refs'][0]).read_text(encoding='utf-8'))
        self.assertTrue(saved['snapshot_unavailable'])
        self.assertEqual(saved['fallback_text'], result['fallback_text'])
        self.assertTrue(Path(result['evidence_refs'][1]).stat().st_size)
        calls = [call.args for call in self.session.browser.command.call_args_list]
        self.assertEqual(calls.count(('snapshot', '-c')), 1)
        self.assertIn(('get', 'text', 'header'), calls)
        self.assertNotIn(('get', 'text', 'body'), calls)

    def test_scoped_snapshot_fallback_reads_only_the_requested_selector(self):
        self.configure()
        result = self.session.observe(selector='#export-dialog')
        self.assertEqual(result['text_selector'], '#export-dialog')
        self.session.browser.command.assert_any_call('get', 'text', '#export-dialog')
        self.assertNotIn(('get', 'text', 'header'), [c.args for c in self.session.browser.command.call_args_list])

    def test_fallback_is_bounded_even_when_full_observation_is_requested(self):
        self.configure(overrides={('get', 'text', 'header'): 'visible ' * 5000})
        self.session.config = BrowserConfig(snapshot_chars=1000)
        result = self.session.observe(full=True)
        self.assertLessEqual(len(result['fallback_text']), 1000)
        self.assertTrue(result['truncated'])

    def test_session_start_timeout_and_unknown_errors_do_not_trigger_fallback(self):
        from tools.browser_evidence import BrowserCommandError
        for error in (BrowserCommandError(['snapshot'], 'BROWSER_COMMAND_TIMEOUT'),
                      BrowserCommandError(['snapshot'], 'BROWSER_COMMAND_START_FAILED'), RuntimeError('unknown failure')):
            with self.subTest(error=str(error)):
                self.configure(snapshot_error=error)
                self.session.browser.command.reset_mock()
                with self.assertRaises(type(error)):
                    self.session.observe()
                self.session.browser.command.assert_called_once_with('snapshot', '-c')

    def test_optional_missing_text_does_not_prevent_evidence_capture(self):
        from tools.browser_evidence import BrowserCommandError
        self.configure(overrides={('get', 'text', 'header'): BrowserCommandError(['get'], 'BROWSER_COMMAND_FAILED')})
        result = self.session.observe()
        self.assertTrue(result['snapshot_unavailable'])
        self.assertIn('Large board', result['fallback_text'])
        self.assertTrue(result['fallback_errors'])

    def test_optional_read_timeout_is_not_hidden_as_missing_text(self):
        from tools.browser_evidence import BrowserCommandError
        self.configure(overrides={('get', 'title'): BrowserCommandError(['get'], 'BROWSER_COMMAND_TIMEOUT')})
        with self.assertRaises(BrowserCommandError) as caught:
            self.session.observe()
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_TIMEOUT')

    def test_url_and_valid_screenshot_remain_required(self):
        from tools.browser_evidence import BrowserCommandError
        self.configure(overrides={('get', 'url'): BrowserCommandError(['get'], 'BROWSER_COMMAND_FAILED')})
        with self.assertRaises(BrowserCommandError):
            self.session.observe()
        self.configure()
        command = self.session.browser.command.side_effect
        def no_screenshot(*args):
            return 'not saved' if args[0] == 'screenshot' else command(*args)
        self.session.browser.command.side_effect = no_screenshot
        with self.assertRaisesRegex(RuntimeError, '截图'):
            self.session.observe()


@skipUnless(os.environ.get('E2E_LOCAL_BROWSER') == '1', 'Opt-in real Chrome against a local fixture; no database/models')
class LocalBrowserEntryTests(TestCase):
    def test_real_large_page_can_save_degraded_evidence_when_snapshot_is_unavailable(self):
        from tools.browser_evidence import AgentBrowserEvidence, BrowserCommandError
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                body = ('<title>Large local board</title><header>Board export tools</header><main>'
                        + '<article>' + ('card ' * 220 + '</article><article>') * 1001 + '</article></main>')
                data = body.encode('utf-8')
                self.send_response(200); self.send_header('Content-Type', 'text/html')
                self.end_headers(); self.wfile.write(data)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        with TemporaryDirectory() as tmp:
            address = 'http://127.0.0.1:' + str(server.server_port)
            browser = AgentBrowserEvidence({'app': {'baseUrl': address}})
            session = BrowserSession(Mock())
            session.context = RunContext(identity_tests.CHILD, 'local-large#1', Path(tmp))
            session.config, session.browser = BrowserConfig(), browser
            session.ensure_browser = lambda: None
            command = browser.command
            def snapshot_unavailable(*args, **kwargs):
                if args[0] == 'snapshot':
                    raise BrowserCommandError(args, 'BROWSER_COMMAND_FAILED', returncode=1)
                return command(*args, **kwargs)
            try:
                browser.started = True; browser.command('open', address)
                with patch.object(browser, 'command', side_effect=snapshot_unavailable):
                    result = session.observe()
                self.assertTrue(result['snapshot_unavailable'])
                self.assertIn('Large local board', result['fallback_text'])
                self.assertIn('Board export tools', result['fallback_text'])
                self.assertTrue(Path(result['evidence_refs'][1]).stat().st_size)
            finally:
                browser.close(); server.shutdown(); server.server_close(); thread.join(timeout=5)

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
            env.state['platform'] = '4gaboards'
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
                self.assertTrue(all('dataControlOwner=local-owner-token' in cookie for _, cookie in requests))
                env.resources.execute_setup.assert_not_called()
            finally:
                session.close(context)
                server.shutdown()
                server.server_close()
                thread.join(timeout=5)
            self.assertTrue(session.stop(context))
