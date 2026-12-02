import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from schemas import Assessment, BrowserResult, Decision, PreparedData
from workflow.runner import GraphOrchestrator


class DataFixture:
    """Deterministic external data service; production workflow and cleanup stay real."""
    def __init__(self, events, fail_first=False, fail_setup=False):
        self.events, self.requests = events, []
        self.fail_first, self.fail_setup = fail_first, fail_setup
        self.rows = 0

    def prepare(self, request, context):
        self.requests.append(request)
        self.events.append('plan')
        self.plan = {'status': 'FAIL', 'reason': 'set finite page size first'} if (
            self.fail_first and (len(self.requests) == 1 or self.fail_first == 'always')) else {
            'setupSql': 'INSERT fixture', 'teardownSql': 'DELETE fixture', 'expectedSetupRows': 1}
        return PreparedData('fixture')

    def describe(self, prepared):
        return dict(self.plan)

    def setup(self, prepared, context):
        self.events.append('setup')
        self.rows += 1
        if self.fail_setup:
            raise TimeoutError('uncertain external write')
        self.plan['execution'] = {'setup_status': 'PASS', 'after_setup': {'ownedRows': 1}}

    def teardown(self, prepared, context):
        self.events.append('teardown')
        self.rows = 0

    def verify_cleanup(self, prepared, context):
        return self.rows == 0


class PreparationWorkflowTests(unittest.TestCase):
    def run_fixture(self, behavior, *, needs=Decision.YES, fail_first=False, fail_setup=False):
        self.events = []
        data = DataFixture(self.events, fail_first, fail_setup)
        owner = self

        class Browser:
            manages_preconditions = True

            def supports(self, case):
                return True

            def execute(self, case, context, test_data=None):
                owner.events.append('browser')
                try:
                    status = behavior(test_data, data, context)
                    evidence = context.evidence_dir / 'observed.json'
                    evidence.write_text('{"button": "enabled"}', encoding='utf-8')
                    return BrowserResult(status, 'fixture observed', (str(evidence),), (
                        {'expectation_index': 1, 'status': status, 'confirmed': status == 'PASS',
                         'observed': 'button enabled', 'evidence_refs': [str(evidence)]},))
                finally:
                    (context.evidence_dir / 'browser-cleanup.json').write_text(json.dumps({
                        'run_id': context.run_id, 'case_id': context.case_id,
                        'worker_stopped': True, 'cleanup_status': 'CLEAN'}), encoding='utf-8')

            def stop(self, context):
                return True

            def release(self, context):
                owner.events.append('released')

        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'case.md'
            source.write_text('# Test\n功能点编码: test\n## 前置条件\nFinite page size; enough rows\n'
                              '## 用例列表\n### case\n步骤:\n1. read\n预期:\n1. button enabled\n', encoding='utf-8')
            assessor = SimpleNamespace(assess=lambda case: Assessment(Decision.YES, needs, 'fixture', 'enough rows'))
            state = GraphOrchestrator(assessor, data, Browser()).run(source, 1, Path(tmp) / 'evidence')
            self.saved_record = json.loads((Path(tmp) / 'evidence/run-record.json').read_text(encoding='utf-8'))
            return state, data

    def test_all_required_data_is_created_before_browser_preparation(self):
        def behavior(test_data, data, context):
            self.assertEqual(data.rows, 1)
            self.assertEqual(test_data['created_row_count'], 1)
            return 'PASS'
        state, data = self.run_fixture(behavior)
        self.assertEqual(state['final_result']['status'], 'PASS')
        self.assertEqual(self.events, ['plan', 'setup', 'browser', 'teardown', 'released'])
        self.assertIn('Finite page size; enough rows', data.requests[0])
        self.assertIn('1. read', data.requests[0])
        self.assertEqual(data.rows, 0)
        self.assertEqual(state['cleanup_result']['sql'], 'CLEAN')

    def test_no_data_need_skips_backend_creation(self):
        state, data = self.run_fixture(lambda *args: 'PASS', needs=Decision.NO)
        self.assertEqual(state['final_result']['status'], 'PASS')
        self.assertEqual(data.requests, [])
        self.assertEqual(state['cleanup_result']['sql'], 'NOT_REQUIRED')

    def test_unknown_data_need_stops_before_browser(self):
        state, data = self.run_fixture(lambda *args: 'PASS', needs=Decision.UNKNOWN)
        self.assertEqual(state['final_result']['status'], 'FAIL')
        self.assertNotIn('browser', self.events)
        self.assertEqual(data.requests, [])
        self.assertIn('DATA_NEED_UNKNOWN', {item['code'] for item in state['issues']})

    def test_failed_plan_stops_without_browser_or_writes(self):
        state, data = self.run_fixture(lambda *args: 'PASS', fail_first=True)
        self.assertEqual(state['final_result']['status'], 'FAIL')
        self.assertNotIn('browser', self.events)
        self.assertEqual(len(data.requests), 1)
        self.assertEqual(data.rows, 0)
        self.assertFalse(self.saved_record['setup_attempted'])

    def test_uncertain_setup_stops_browser_and_is_cleaned_without_retry(self):
        state, data = self.run_fixture(lambda *args: 'PASS', fail_setup=True)
        self.assertEqual(state['final_result']['status'], 'FAIL')
        self.assertNotIn('browser', self.events)
        self.assertIn('SETUP_RESULT_UNCERTAIN', {item['code'] for item in state['issues']})
        self.assertEqual(self.events.count('setup'), 1)
        self.assertEqual(data.rows, 0)
        self.assertEqual(state['cleanup_result']['sql'], 'CLEAN')
        self.assertTrue(self.saved_record['setup_attempted'])

    def test_browser_failure_after_setup_still_cleans_data(self):
        def behavior(test_data, data, context):
            self.assertEqual(data.rows, 1)
            raise RuntimeError('native preparation failed')
        state, data = self.run_fixture(behavior)
        self.assertEqual(state['final_result']['status'], 'FAIL')
        self.assertEqual(state['data_result']['status'], 'READY')
        self.assertEqual(state['cleanup_result']['sql'], 'CLEAN')
        self.assertEqual(data.rows, 0)


class PreparationReportTests(unittest.TestCase):
    def test_native_check_can_complete_unconfirmed_failure_but_cannot_erase_confirmed_failure(self):
        import os
        import shutil
        import subprocess
        from config import _settings
        home = Path(_settings().get('TESTERARMY_HOME', str(Path(__file__).resolve().parents[2] / 'testerarmy_e2e')))
        node = shutil.which('node')
        if not node or not (home / 'node_modules/e2e/package.json').is_file():
            self.skipTest('Native TesterArmy dependencies are not installed')
        config = Path(__file__).resolve().parents[1] / 'tools/testerarmy/e2e.config.ts'
        script = r'''
import assert from 'node:assert/strict';
import { readFileSync, existsSync } from 'node:fs';
import { pathToFileURL } from 'node:url';
const { default: config } = await import(pathToFileURL(process.env.NATIVE_CONFIG).href);
let text = 'first page';
const options = { [Symbol.for('e2e.tool-context.v1')]: { observe: async () => ({ tree: { text } }) } };
const laterOptions = { [Symbol.for('e2e.tool-context.v1')]: { observe: async () => {
  await new Promise(resolve => setTimeout(resolve, 20));
  return {tree:{text:'later observation'}};
} } };
const prepare = config.agents.preparation.tools.record_preparation.tool;
const prepared = await Promise.allSettled([
  prepare.execute({status:'READY',observed:'ready'}, options),
  prepare.execute({status:'FAIL',observed:'duplicate final result'}, laterOptions),
]);
assert.equal(prepared[0].status, 'fulfilled');
assert.equal(prepared[1].status, 'rejected');
const record = config.agents.default.tools.record_check.tool;
await record.execute({expectation_index:1,status:'FAIL',confirmed:false,observed:'before action'}, options);
text = 'second page';
await record.execute({expectation_index:1,status:'PASS',observed:'after action'}, options);
await record.execute({expectation_index:2,status:'FAIL',confirmed:false,observed:'awaiting evidence'}, options);
const concurrent = await Promise.allSettled([
  record.execute({expectation_index:2,status:'FAIL',observed:'confirmed failure'}, options),
  record.execute({expectation_index:2,status:'PASS',observed:'concurrent overwrite'}, laterOptions),
]);
assert.equal(concurrent[0].status, 'fulfilled');
assert.equal(concurrent[1].status, 'rejected');
await assert.rejects(record.execute({expectation_index:2,status:'PASS',observed:'erase failure'}, options));
const checks = JSON.parse(readFileSync('checks.json','utf8')).checks;
assert.equal(checks.length, 2);
assert.equal(checks[0].status, 'PASS');
assert.equal(checks[0].evidence_refs.length, 2);
assert.equal(checks[1].status, 'FAIL');
assert.equal(JSON.parse(readFileSync('check-1.json','utf8')).status, 'FAIL');
assert.equal(JSON.parse(readFileSync('check-1-2.json','utf8')).status, 'PASS');
assert.equal(JSON.parse(readFileSync('check-2-2.json','utf8')).status, 'FAIL');
assert.equal(existsSync('check-2-3.json'), false);
'''
        with TemporaryDirectory() as tmp:
            (Path(tmp) / 'input.json').write_text(json.dumps({'run_id': 'run', 'case_id': 'case#1',
                'source_hash': 'source', 'case': {}, 'expected': ['page two', 'enabled'],
                'test_data': {}}), encoding='utf-8')
            env = {**os.environ, 'TESTERARMY_HOME': str(home), 'NATIVE_CONFIG': str(config),
                   'TESTERARMY_MODEL_KEY': 'fixture-key', 'TESTERARMY_MODEL': 'fixture-model'}
            result = subprocess.run([node, '--input-type=module', '-e', script], cwd=tmp, env=env,
                                    capture_output=True, text=True, encoding='utf-8', timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)

    def test_missing_or_failed_preparation_cannot_pass_with_formal_pass_checks(self):
        from schemas import RunContext, ScenarioCase
        from tools.testerarmy_browser import result_from_run
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            native = root / 'testerarmy'
            (native / 'output').mkdir(parents=True)
            case = ScenarioCase('case#1', 'case', 'test', 'ready', 'read', '1. visible')
            context = RunContext('run', 'case#1', root, 'source')
            identity = {'run_id': 'run', 'case_id': 'case#1', 'source_hash': 'source'}
            (native / 'output/report.json').write_text(json.dumps({'run': {
                'results': [{'selected': True, 'file': 'scenario.e2e.ts', 'titlePath': ['case#1'], 'status': 'passed'}],
                'status': 'passed', 'exitCode': 0, 'errors': []}}))
            (native / 'check-1.json').write_text('{"observed":"visible"}')
            (native / 'checks.json').write_text(json.dumps({**identity, 'checks': [{
                'expectation_index': 1, 'status': 'PASS', 'observed': 'visible', 'evidence_refs': ['check-1.json']}]}))
            self.assertEqual(result_from_run(case, context, 0).status, 'FAIL')
            preparation = native / 'preparation.json'
            preparation.write_text(json.dumps({**identity, 'status': 'FAIL', 'observed': 'missing rows'}))
            self.assertEqual(result_from_run(case, context, 0).status, 'FAIL')
            preparation.write_text(json.dumps({**identity, 'status': 'READY', 'observed': 'ready', 'observation': {'tree': 'visible'}}))
            self.assertEqual(result_from_run(case, context, 0).status, 'PASS')
            preparation.write_text(json.dumps({**identity, 'status': 'READY', 'observed': 'ready'}))
            self.assertEqual(result_from_run(case, context, 0).status, 'FAIL')
            preparation.write_text(json.dumps({**identity, 'run_id': 'other', 'status': 'READY', 'observed': 'ready', 'observation': {}}))
            self.assertEqual(result_from_run(case, context, 0).status, 'FAIL')


if __name__ == '__main__':
    unittest.main()
