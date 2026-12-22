from pathlib import Path
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from adapters.fourgaboards.browser import LeasedBrowserSession, build_leased_browser
from schemas import RunContext


class LeasedBrowserTests(TestCase):
    def test_existing_authenticated_session_path_uses_lease_credentials(self):
        identity = str(uuid4())
        env = Mock()
        env.ensure.return_value = {'app': {'baseUrl': 'http://127.0.0.1:1337'}}
        session = LeasedBrowserSession(env, identity)
        session.context = RunContext(identity, 'case', Path('.'))
        session.browser = Mock(started=False)
        session.initialized = False
        session.ensure_browser = Mock()
        session._save_state = Mock()
        credentials = session._identities()
        credentials.accounts['1'] = {'password': 'memory-only'}
        credentials._owned_user = Mock(return_value={'user_id': '1', 'username': 'actor'})
        credentials.prepare = Mock(return_value={'user_id': '1', 'username': 'actor'})
        session.identities = None  # BrowserSession.start resets this each case.
        result = session.set_session('authenticated', user_id='1')
        self.assertEqual(result['host_login_user_id'], '1')
        session.browser.login.assert_called_once()

    def test_credentials_survive_case_sessions_but_context_is_updated(self):
        identity = str(uuid4())
        session = LeasedBrowserSession(Mock(), identity)
        session.context = RunContext(identity, 'case#1', Path('.'))
        credentials = session._identities()
        credentials.accounts['1'] = {'password': 'memory-only'}
        session.context = RunContext(identity, 'case#2', Path('.'))
        self.assertIs(session._identities(), credentials)
        self.assertIs(session.identities, credentials)
        self.assertEqual(credentials.context.case_id, 'case#2')
        self.assertEqual(credentials.accounts['1']['password'], 'memory-only')

    def test_adapter_cannot_release_or_borrow_another_database_lease(self):
        env = Mock()
        session = LeasedBrowserSession(env, str(uuid4()))
        context = RunContext(str(uuid4()), 'case', Path('.'))
        with self.assertRaises(RuntimeError):
            session.release(context)
        with self.assertRaises(ValueError):
            session.start(context, Mock(), 1)
        env.resources.acquire.assert_not_called()
        env.resources.release.assert_not_called()

    def test_factory_rejects_inactive_database_run_before_constructing_browser(self):
        identity = str(uuid4())
        env = Mock()
        env.query.return_value = '{}'
        with patch('adapters.fourgaboards.browser.DirectEnvironment', return_value=env), \
                patch('adapters.fourgaboards.browser._settings', return_value={'DATA_CONTROL_SIGNING_KEY': 'ab' * 32}):
            with self.assertRaises(ValueError):
                build_leased_browser({'status': 'ACTIVE', 'lease_id': identity, 'document_id': 'doc'},
                                     {'document_id': 'doc', 'source_hash': 'hash'}, Path('.'))
