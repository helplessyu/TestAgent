import json
import hashlib
import time
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from schemas import RunContext
from tools.planning_browser import PlanningBrowserProbe


class PlanningBrowserTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', Path(self.tmp.name))
        self.env = Mock()
        self.env.query.return_value = 'true'
        self.env.ensure.return_value = {'app': {'baseUrl': 'http://127.0.0.1:1337'}, 'worker': {'user_id': '11'}}
        self.tools = Mock()
        self.tools.browser.state = {'app': {'baseUrl': 'http://127.0.0.1:1337'}}
        self.tools.browser.command.return_value = 'page size: 25'
        self.guide = '## The core loop\n' + 'full guide\n' * 4000
        self.reader = patch('tools.planning_browser.AgentBrowserEvidence').start()
        self.reader.return_value.command.return_value = self.guide
        self.tools.stop.return_value = True
        self.probe = PlanningBrowserProbe(self.env, self.context,
            self.context.evidence_dir / 'browser-probe', time.monotonic() + 180,
            board_target={'board_id': '15'})
        self.factory = patch('tools.planning_browser.BrowserSession', return_value=self.tools).start()
        self.addCleanup(patch.stopall)

    def test_temporary_guide_reader_is_closed_on_success_and_failure(self):
        guide = self.guide
        class Reader:
            active = True
            def command(self, *args):
                if self.fail:
                    raise RuntimeError('guide read failed')
                return guide
            def close(self):
                self.active = False
        for fail in (False, True):
            reader = Reader()
            reader.fail = fail
            self.reader.return_value = reader
            with self.subTest(fail=fail):
                if fail:
                    with self.assertRaisesRegex(RuntimeError, 'guide read failed'):
                        self.probe.run({'args': ['skills', 'get', 'core']})
                else:
                    self.probe.run({'args': ['skills', 'get', 'core']})
                self.assertFalse(reader.active)

    def test_browser_is_lazy_and_navigation_uses_owned_target_and_same_deadline(self):
        self.factory.assert_not_called()
        guide = self.probe.run({'args': ['skills', 'get', 'core']})
        self.factory.assert_not_called()
        self.assertLess(len(guide['output']), 1600)
        self.assertIn('network request', guide['output'])
        saved = json.loads((self.probe.directory / 'core-guide.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['output'], self.guide)
        self.assertEqual(saved['sha256'], hashlib.sha256(self.guide.encode('utf-8')).hexdigest())
        self.assertEqual(saved['model_sha256'], hashlib.sha256(guide['output'].encode('utf-8')).hexdigest())
        self.probe.run({'args': ['snapshot', '-i']})
        self.factory.assert_called_once_with(self.env)
        args = self.tools.start.call_args.args
        self.assertEqual(args[0].run_id, self.context.run_id)
        self.assertEqual(args[0].evidence_dir, self.probe.directory)
        self.assertEqual(args[2], self.probe.deadline)
        self.assertEqual(self.tools.start.call_args.kwargs, {})
        self.tools.set_session.assert_called_once_with('authenticated', user_id='11')
        self.assertEqual(self.tools.browser.command.call_args_list[0].args,
                         ('open', 'http://127.0.0.1:1337/boards/15'))
        self.tools.browser.command.assert_any_call('snapshot', '-i')
        self.assertTrue(self.probe.close())
        self.tools.release.assert_not_called()

    def test_dom_and_network_evidence_are_kept_separate_from_verification(self):
        self.probe.run({'args': ['skills', 'get', 'core']})
        dom = self.probe.run({'args': ['snapshot', '-c']})
        self.assertIn('25', dom['output'])
        self.tools.browser.command.return_value = '{"success":true,"data":{"requests":[]}}'
        network = self.probe.run({'args': ['network', 'requests', '--filter', '/actions']})
        self.assertTrue(Path(network['evidence_ref']).name.startswith('network-requests-'))
        self.probe.run({'args': ['network', 'request', 'req-1']})
        self.tools.browser.command.assert_any_call('network', 'request', 'req-1', '--json')
        records = [json.loads(line) for line in (self.probe.directory / 'browser-calls.jsonl').read_text().splitlines()]
        self.assertEqual(records[-1]['args'], ['network', 'request', 'req-1'])
        self.assertFalse((self.context.evidence_dir / 'browser-checks.json').exists())
        for args in (['network', 'route', '*', '--abort'], ['eval', 'document.cookie'],
                     ['open', 'http://other.invalid'], ['snapshot', '--session', 'other']):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.probe.run({'args': args})

    def test_guide_is_required_and_unowned_navigation_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'core'):
            self.probe.run({'args': ['snapshot']})
        self.probe.run({'args': ['skills', 'get', 'core']})
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '本用例'):
            self.probe.run({'args': ['open', '/boards/99']})

    def test_expired_budget_does_not_start_browser(self):
        self.probe.deadline = time.monotonic() - 1
        with self.assertRaises(TimeoutError):
            self.probe.run({'args': ['skills', 'get', 'core']})
        self.factory.assert_not_called()

    def test_initial_target_is_validated_before_login_and_opens_only_once(self):
        target = 'http://127.0.0.1:1337/boards/15'
        self.probe.run({'args': ['skills', 'get', 'core']})
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '本用例'):
            self.probe.run({'args': ['snapshot', '-i']})
        self.factory.assert_not_called()
        self.env.query.return_value = 'true'
        self.probe.run({'args': ['snapshot', '-i']})
        opens = [call.args for call in self.tools.browser.command.call_args_list if call.args[0] == 'open']
        self.assertEqual(opens, [('open', target)])

    def test_failure_during_start_is_closed_and_failed_stop_is_not_accepted(self):
        self.tools.start.side_effect = RuntimeError('login failed')
        self.probe.run({'args': ['skills', 'get', 'core']})
        with self.assertRaises(RuntimeError):
            self.probe.run({'args': ['snapshot', '-i']})
        self.tools.stop.return_value = False
        self.assertFalse(self.probe.close())
        self.tools.close.assert_called_once()

    def test_failed_authentication_cannot_be_bypassed_by_next_probe(self):
        self.probe.run({'args': ['skills', 'get', 'core']})
        self.tools.set_session.side_effect = RuntimeError('login failed')
        with self.assertRaisesRegex(RuntimeError, 'login failed'):
            self.probe.run({'args': ['snapshot', '-i']})
        self.tools.set_session.side_effect = None
        with self.assertRaisesRegex(RuntimeError, '初始化'):
            self.probe.run({'args': ['snapshot', '-i']})
        self.tools.browser.command.assert_not_called()

    def test_network_output_is_preserved_in_model_output_and_evidence(self):
        self.probe.run({'args': ['skills', 'get', 'core']})
        self.tools.browser.command.return_value = json.dumps({
            'headers': {'Authorization': 'Bearer private-value', 'Cookie': 'private-cookie'},
            'response': {'pageSize': 25}})
        result = self.probe.run({'args': ['network', 'request', 'request-1']})
        self.assertEqual(json.loads(result['output'])['response']['pageSize'], 25)
        evidence = (self.probe.directory / 'browser-calls.jsonl').read_text(encoding='utf-8')
        for value in ('private-value', 'private-cookie'):
            self.assertIn(value, result['output'])
            self.assertIn(value, evidence)


class PlanningBrowserCleanupTests(unittest.TestCase):
    def test_failed_planning_browser_stop_blocks_workflow_resource_release(self):
        from runtime.state_store import JsonRunStore
        from workflow.runtime import RunServices
        with TemporaryDirectory() as directory:
            services = RunServices(Mock(), Mock(), Mock(), JsonRunStore(Path(directory)), 'run-1')
            services.store.write('planning-browser.json', {
                'run_id': 'run-1', 'case_id': 'case#1', 'worker_stopped': False})
            self.assertFalse(services.browser_stopped())
            from workflow.nodes.cleanup import cleanup
            result = cleanup({'issues': []}, services)
            self.assertEqual(result['cleanup_result']['ui'], 'DIRTY')
            services.browser.release.assert_not_called()
            services.data_agent.teardown.assert_not_called()

    def test_checkpoint_recovery_stops_planning_browser_before_removing_data(self):
        from runtime.case_checkpoint import recover_owner
        with TemporaryDirectory() as directory:
            root = Path(directory)
            evidence = root / 'opencode-session' / 'browser-probe'
            evidence.mkdir(parents=True)
            owner = '11111111-1111-4111-8111-111111111111'
            (evidence / 'browser-state.json').write_text(json.dumps({
                'run_id': owner, 'session': 'planning-session'}))
            env = Mock()
            env.query.side_effect = ['{"status":"DIRTY"}', '{"status":"CLEAN","remaining":0}']
            stopped = []
            def query(sql):
                if 'cleanup_resources' in sql:
                    self.assertEqual(stopped, ['planning-session'])
                    return '{"status":"CLEAN","remaining":0}'
                return '{"status":"DIRTY"}'
            env.query.side_effect = query
            browser = Mock()
            browser.close.side_effect = lambda: stopped.append(browser.session)
            with patch('runtime.case_checkpoint.DataControl'), \
                 patch('tools.browser_evidence.AgentBrowserEvidence', return_value=browser):
                recover_owner(env, owner, root, {'owner': owner, 'run_id': owner, 'artifacts_dir': str(root)})
