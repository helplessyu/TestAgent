import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch


class HeadedBrowserTests(unittest.TestCase):

    def test_agent_browser_launch_receives_headed_flag(self):
        from tools.browser_evidence import AgentBrowserEvidence
        for headed in (False, True):
            with self.subTest(headed=headed), patch('tools.browser_evidence.shutil.which', return_value='agent-browser'), \
                 patch('tools.browser_evidence.BrowserProcessTree.run', return_value=SimpleNamespace(returncode=0)) as run:
                browser = AgentBrowserEvidence({}, headed=headed)
                browser._command('open', 'about:blank')
                self.assertEqual('--headed' in run.call_args.args[0], headed)


class BrowserStartupFailureTests(unittest.TestCase):
    def browser(self):
        from tools.browser_evidence import AgentBrowserEvidence
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'):
            return AgentBrowserEvidence({'platform': '4gaboards', 'app': {'baseUrl': 'http://127.0.0.1:1337',
                                                 'username': 'private-user', 'password': 'private-password'}})

    def test_failed_auth_command_keeps_safe_operation_and_exit_code_without_debug(self):
        from exceptions import IntegrationError
        browser = self.browser()
        with patch('tools.browser_evidence.BrowserProcessTree.run', return_value=SimpleNamespace(returncode=7)):
            with self.assertRaises(IntegrationError) as caught:
                browser.command('auth', 'login', 'private-profile')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_FAILED')
        self.assertIn('auth.login', str(caught.exception))
        self.assertIn('7', str(caught.exception))
        self.assertNotIn('private-profile', str(caught.exception))
        self.assertNotIn('private-user', str(caught.exception))
        self.assertNotIn('private-password', str(caught.exception))

    def test_auth_timeout_does_not_expose_command_or_stdin(self):
        import subprocess
        from exceptions import IntegrationError
        browser = self.browser()
        timeout = subprocess.TimeoutExpired(['auth', 'save', 'private-user', 'private-password'], 1)
        with patch('tools.browser_evidence.BrowserProcessTree.run', side_effect=timeout):
            with self.assertRaises(IntegrationError) as caught:
                browser.command('auth', 'save', 'private-profile', stdin='private-password')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_TIMEOUT')
        self.assertIn('auth.save', str(caught.exception))
        self.assertNotIn('private-', str(caught.exception))
        self.assertTrue(caught.exception.__suppress_context__)

    def test_expired_budget_is_timeout_and_does_not_launch_a_command(self):
        import time
        from exceptions import IntegrationError
        browser = self.browser()
        browser.deadline = time.monotonic() - 1
        with patch('tools.browser_evidence.BrowserProcessTree.run') as run:
            with self.assertRaises(IntegrationError) as caught:
                browser.command('snapshot')
        self.assertEqual(caught.exception.code, 'BROWSER_COMMAND_TIMEOUT')
        run.assert_not_called()

    def test_vault_cleanup_failure_does_not_replace_original_login_failure(self):
        browser = self.browser()
        browser.started = True
        original = RuntimeError('original login failure')
        cleanup = RuntimeError('vault cleanup failure')
        browser.command = Mock(side_effect=[None, original, cleanup])
        with self.assertRaisesRegex(RuntimeError, 'original login failure'):
            browser.login()
        self.assertEqual(browser.command.call_args.args[:2], ('auth', 'delete'))

    def test_vault_cleanup_failure_after_success_still_fails(self):
        browser = self.browser()
        browser.started = True
        browser.command = Mock(side_effect=[None, None, None, RuntimeError('vault cleanup failure')])
        with self.assertRaisesRegex(RuntimeError, 'vault cleanup failure'):
            browser.login()


if __name__ == '__main__':
    unittest.main()
