from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from exceptions import IntegrationError
from schemas import RunContext, ScenarioCase
from tools.opencode_browser import OpenCodeBrowser


class BrowserProgressTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.tools = Mock()
        self.a = OpenCodeBrowser(SimpleNamespace(), tools=self.tools)
        self.a.phase = 'execution'
        self.a.case = ScenarioCase('case#1', 'case', 'test', '', 'click', '1. first\n2. second')
        self.a.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', Path(self.tmp.name))
        self.a.budget = replace(self.a.budget, timeout=100)
        self.a.preparation = {'status': 'READY'}
        self.a.checks, self.a.data = {}, {}
        self.cli = patch.object(self.a, '_cli', return_value={'output': 'unchanged', 'truncated': False}).start()
        self.addCleanup(patch.stopall)

    def observe(self, *args):
        return self.a._dispatch('browser_cli', {'args': list(args or ('snapshot', '-c'))})

    def test_single_and_changed_observations_have_no_hint(self):
        for value in ('first', 'second', 'third'):
            self.cli.return_value = {'output': value, 'truncated': False}
            self.assertNotIn('host_hint', self.observe())

    def test_repeated_observations_across_ineffective_actions_get_generic_hint(self):
        self.assertNotIn('host_hint', self.observe())
        self.observe('click', '@e1')
        self.assertNotIn('host_hint', self.observe())
        self.observe('wait', '--text', 'ready')
        result = self.observe()
        self.assertIn('host_hint', result)
        self.assertIn('事实', result['host_hint'])
        for specific in ('4gaBoards', 'inputError', 'get attr', 'get html'):
            self.assertNotIn(specific, result['host_hint'])
        self.assertEqual(result['output'], 'unchanged')
        self.assertEqual(self.a.checks, {})
        self.assertNotIn('host_hint', self.observe())
        self.assertNotIn('host_hint', self.observe())
        self.assertIn('host_hint', self.observe())

    def test_text_and_network_observations_use_separate_repeat_keys(self):
        for args in (('get', 'text', '@e1'), ('network', 'requests', '--filter', 'api')):
            with self.subTest(args=args):
                self.assertNotIn('host_hint', self.observe(*args))
                self.assertNotIn('host_hint', self.observe(*args))
                self.assertIn('host_hint', self.observe(*args))

    def test_rejected_identity_change_does_not_reset_observations(self):
        self.observe()
        self.observe()
        self.tools.set_session.side_effect = ValueError('identity rejected')
        with self.assertRaises(ValueError):
            self.a._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
        self.assertIn('host_hint', self.observe())

    def test_new_snapshot_resets_other_observation_streaks(self):
        for _ in range(2): self.observe('get', 'text', '@e1')
        self.cli.return_value = {'output': 'new page', 'truncated': False}
        self.observe()
        self.cli.return_value = {'output': 'unchanged', 'truncated': False}
        self.assertNotIn('host_hint', self.observe('get', 'text', '@e1'))

    def test_switching_identity_and_recording_checks_reset_repeats(self):
        self.tools.set_session.return_value = {'browser_started': True}
        for _ in range(2): self.observe()
        self.a._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
        self.assertNotIn('host_hint', self.observe())
        self.observe()
        with patch.object(self.a, '_capture', return_value=(
                {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'}, [])):
            self.a._dispatch('record_check', {'expectation_index': 1, 'status': 'PASS', 'observed': 'visible'})
        self.assertNotIn('host_hint', self.observe())

    def test_time_hint_is_throttled_and_stops_after_all_checks(self):
        self.a._phase_deadline = 100.0
        with patch('tools.opencode_browser.time.monotonic', return_value=81.0):
            hint = self.observe()['host_hint']
            self.assertIn('19', hint)
            self.assertIn('record_check', hint)
            self.assertNotIn('轮', hint)
            self.assertNotIn('host_hint', self.observe('get', 'text', '@e2'))
        self.a.checks = {1: {}, 2: {}}
        with patch('tools.opencode_browser.time.monotonic', return_value=90.0):
            self.assertNotIn('host_hint', self.observe('get', 'text', '@e3'))

    def test_preparation_time_hint_names_the_correct_recording_tool(self):
        self.a.phase, self.a.preparation, self.a._phase_deadline = 'preparation', None, 100.0
        with patch('tools.opencode_browser.time.monotonic', return_value=81.0):
            hint = self.observe()['host_hint']
        self.assertIn('record_preparation', hint)
        self.assertNotIn('record_check', hint)

    def test_each_phase_resets_previous_observations(self):
        for _ in range(3): self.observe()
        self.a.directory = Path(self.tmp.name)
        self.a.provenance, self.a.events = {}, []
        self.a.tools.browser = SimpleNamespace()
        def run(prompt, directory):
            self.assertNotIn('host_hint', self.observe())
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        bridge = Mock()
        bridge.close.return_value = True
        with patch('tools.opencode_browser.OpenCodeToolBridge', return_value=bridge), \
                patch.object(self.a, '_run', side_effect=run):
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                self.a._run_phase('execution', 'test')
