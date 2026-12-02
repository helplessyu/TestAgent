import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory

from schemas import RunContext, ScenarioCase
from contracts.browser import validate_checks
from tools.testerarmy_browser import result_from_run, TesterArmyBrowser


class NativeReportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.context = RunContext('test-run', 'case#1', self.root, 'source-hash')
        self.case = ScenarioCase('case#1', 'case', 'sample', 'ready', '1. click',
                                 '1. title visible\n2. counter updated')
        self.native = self.root / 'testerarmy'
        self.native.mkdir()
        (self.native / 'output').mkdir()

    def report(self, checks, status='passed', exit_code=0, run_id='test-run'):
        (self.native / 'preparation.json').write_text(json.dumps({
            'run_id': run_id, 'case_id': 'case#1', 'source_hash': 'source-hash',
            'status': 'READY', 'observed': 'target ready', 'observation': {'tree': 'target'},
            'page_url': 'http://127.0.0.1:1337/boards/15'}), encoding='utf-8')
        records = []
        for index, verdict in checks:
            evidence = self.native / f'check-{index}.json'
            evidence.write_text('{"observation":"actual screen"}', encoding='utf-8')
            records.append({'expectation_index': index, 'status': verdict,
                            'observed': 'visible in captured screen',
                            'evidence_refs': [evidence.name]})
        (self.native / 'checks.json').write_text(json.dumps({
            'run_id': run_id, 'case_id': 'case#1', 'source_hash': 'source-hash',
            'checks': records}), encoding='utf-8')
        (self.native / 'output/report.json').write_text(json.dumps({
            'run': {'status': status, 'exitCode': exit_code, 'errors': [],
                    'results': [{'status': status, 'selected': True, 'file': 'scenario.e2e.ts',
                                 'titlePath': ['case#1']}]}}), encoding='utf-8')

    def test_all_checks_and_native_success_are_required(self):
        self.report([(1, 'PASS'), (2, 'PASS')])
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(validate_checks(self.case, result, self.root)[0], 'PASS')

    def test_evidence_can_use_any_owned_board_but_not_another_case(self):
        run_id='11111111-1111-4111-8111-111111111111'
        self.context=RunContext(run_id,'case#1',self.root,'source-hash')
        self.report([(1,'PASS'),(2,'PASS')],run_id=run_id)
        environment=Mock()
        environment.ensure.return_value={'app':{'baseUrl':'http://127.0.0.1:1337'}}
        environment.query.return_value='true'
        for index,board in [(1,15),(2,16)]:
            (self.native/f'check-{index}.json').write_text(json.dumps({
                'observation':'actual screen','page_url':f'http://127.0.0.1:1337/boards/{board}'}),encoding='utf-8')
        result=result_from_run(self.case,self.context,0,environment)
        self.assertEqual([c['status'] for c in result.checks],['PASS','PASS'])
        environment.query.side_effect=lambda sql:'false' if 'row_id=16' in sql else 'true'
        result=result_from_run(self.case,self.context,0,environment)
        self.assertEqual([c['status'] for c in result.checks],['PASS','FAIL'])
        self.assertIn('不属于本用例',result.observation)

    def test_success_without_complete_coverage_fails(self):
        self.report([(1, 'PASS')])
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(validate_checks(self.case, result, self.root)[0], 'FAIL')

    def test_wrong_run_identity_and_missing_report_fail(self):
        self.report([(1, 'PASS'), (2, 'PASS')], run_id='other')
        self.assertEqual(result_from_run(self.case, self.context, 0).status, 'FAIL')
        (self.native / 'output/report.json').unlink()
        self.assertEqual(result_from_run(self.case, self.context, 0).status, 'FAIL')

    def test_runner_failure_cannot_be_hidden_by_pass_checks(self):
        self.report([(1, 'PASS'), (2, 'PASS')], status='failed', exit_code=1)
        self.assertEqual(result_from_run(self.case, self.context, 1).status, 'FAIL')

    def test_native_report_must_belong_to_the_current_case(self):
        self.report([(1, 'PASS'), (2, 'PASS')])
        path = self.native / 'output/report.json'
        report = json.loads(path.read_text())
        report['run']['results'][0]['titlePath'] = ['another-case#1']
        path.write_text(json.dumps(report))
        self.assertEqual(result_from_run(self.case, self.context, 0).status, 'FAIL')

    def test_explicit_failure_keeps_its_evidence(self):
        self.report([(1, 'FAIL')], status='failed', exit_code=1)
        result = result_from_run(self.case, self.context, 1)
        self.assertEqual(validate_checks(self.case, result, self.root)[0], 'FAIL')

    def test_unknown_error_code_and_escaped_evidence_never_pass(self):
        self.report([(1, 'PASS'), (2, 'PASS')])
        self.assertEqual(result_from_run(self.case, self.context, 3).status, 'FAIL')
        path = self.native / 'checks.json'
        records = json.loads(path.read_text())
        records['checks'][0]['evidence_refs'] = ['../outside.json']
        path.write_text(json.dumps(records))
        self.assertEqual(result_from_run(self.case, self.context, 0).status, 'FAIL')

    def test_cannot_release_or_report_stopped_before_cleanup(self):
        browser = TesterArmyBrowser(object())
        self.assertFalse(browser.stop(self.context))

    def test_unconfirmed_timeout_does_not_restore_database(self):
        import subprocess
        module = sys.modules[TesterArmyBrowser.__module__]
        env = Mock()
        env.ensure.return_value = {'app': {'baseUrl': 'http://127.0.0.1:1338',
                                           'username': 'test-user', 'password': 'test-pass'}}
        env.capture_browser_state.return_value = {'snapshot': True}
        context = RunContext('timeout-run', 'case#1', self.root / 'timeout', 'source-hash')
        context.evidence_dir.mkdir()
        browser = TesterArmyBrowser(env)
        process = Mock()
        process.wait.side_effect = subprocess.TimeoutExpired(['node'], 1)
        process.poll.return_value = None
        model = SimpleNamespace(api_key='private-test-key', base_url='http://model.invalid', model='test')
        with patch.object(browser, '_runtime', return_value=(self.root, self.root / 'cli.js', 'node', model)), \
             patch.object(module, 'OriginProxy'), \
             patch.object(module.subprocess, 'Popen', return_value=process), \
             patch.object(browser, '_terminate', return_value=False):
            result = browser.execute(self.case, context)
        self.assertEqual(result.status, 'FAIL')
        env.restore_browser_state.assert_not_called()
        cleanup = json.loads((context.evidence_dir / 'browser-cleanup.json').read_text())
        self.assertEqual(cleanup['cleanup_status'], 'DIRTY')
        self.assertFalse(browser.stop(context))

    def test_stop_command_failure_is_unconfirmed_instead_of_raising(self):
        module = sys.modules[TesterArmyBrowser.__module__]
        browser = TesterArmyBrowser(object())
        browser.process = Mock()
        with patch.object(module.subprocess, 'run', side_effect=OSError('stop failed')):
            self.assertFalse(browser._terminate())


if __name__ == '__main__':
    unittest.main()
