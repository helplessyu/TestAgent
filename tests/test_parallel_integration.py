from tempfile import gettempdir
"""Opt-in Windows spawn + real application/database checks, without model calls."""
import json
import multiprocessing
import os
from functools import partial
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch
from uuid import uuid4

from cli import RunOptions
from parsers.scenario_source import ScenarioSource
from runtime.parallel_run import execute_document, run_parallel
from runtime.report import RunReport
from runtime.case_identity import CaseIdentity
from runtime.state_store import write_json
from schemas import Assessment, BrowserResult, Decision
from tools.direct_environment import DirectEnvironment
from tools.application_api import ApplicationAPI


class ProbeAssessor:
    def assess(self, case):
        return Assessment(Decision.YES, Decision.NO, 'Deterministic integration probe', '')


class ProbeBrowser:
    """Authenticated API probe replaces UI/model work; lifecycle stays real."""
    def __init__(self, environment, gate, dirty, role=None):
        self.environment, self.gate, self.dirty = environment, gate, dirty
        self.role, self.identity = role, None

    def supports(self, case):
        return True

    def execute(self, case, context, test_data=None):
        env = self.environment
        env.resources.acquire(context)
        app = env.ensure()['app']
        user_id = env.ensure()['worker']['user_id']
        if self.role is not None:
            from tests.test_case_identity import prepare_identity
            user_id = prepare_identity(env, context, self.role)
            self.identity = CaseIdentity(env, context)
            prepared = self.identity.prepare(user_id)
            app = {**app, 'username': prepared['username'], 'password': self.identity.secret(user_id, 'password')}
        owner = {'Cookie': 'dataControlOwner=' + env.resources.browser_owner_token(context)}
        public = ApplicationAPI('4gaBoards', app['baseUrl'], owner, timeout=15)
        phase = 'login'
        try:
            token = public.request('POST', '/api/access-tokens', {
                'emailOrUsername': app['username'], 'password': app['password']})['item']
            client = ApplicationAPI('4gaBoards', app['baseUrl'],
                                    {**owner, 'Authorization': 'Bearer ' + token}, timeout=15)
            phase = 'read-user'
            identity = client.request('GET', '/api/users/me')['item']
            target = {**test_data['board_target'], 'user_id': user_id}
            phase = 'read-board'
            board = client.request('GET', '/api/boards/' + target['board_id'])['item']
            if str(identity['id']) != target['user_id'] or str(board['id']) != target['board_id']:
                raise RuntimeError('PROBE_ACTOR_OR_BOARD_MISMATCH')
            self.gate.wait(timeout=25)
            active = int(env.query('SELECT count(*)::text FROM data_control.runs WHERE closed_at IS NULL;'))
            self.gate.wait(timeout=25)  # Both observe the overlap before either can clean up.
        except Exception as error:
            write_json({'phase': phase, 'error_type': type(error).__name__,
                        'code': getattr(error, 'code', None)}, context.evidence_dir / 'probe-failure.json')
            raise
        finally:
            # Production closes the browser and lets DataControl reclaim its own session rows.
            # Calling the logout business endpoint here tests a different lifecycle.
            write_json({'run_id': context.run_id, 'case_id': context.case_id,
                        'cleanup_status': 'CLEAN'}, context.evidence_dir / 'browser-cleanup.json')
        evidence = context.evidence_dir / 'parallel-probe.json'
        write_json({'pid': os.getpid(), 'actor': app['username'], 'active_runs': active,
                    'authenticated_user_id': str(identity['id']), 'is_admin': identity['isAdmin'], **target}, evidence)
        status = 'FAIL' if case.name == 'Expected clean failure' else 'PASS'
        return BrowserResult(status, 'Authenticated probe completed', (str(evidence),), ({
            'expectation_index': 1, 'status': status, 'observed': 'Authenticated probe completed',
            'evidence_refs': [str(evidence)]},))

    def stop(self, context):
        # Fault injection only: no browser process is launched by this probe.
        return not self.dirty

    def release(self, context):
        self.environment.resources.release(context)


def execute_probe(prefix, *, gate, dirty, role=None, **kwargs):
    # Top-level entry is picklable under Windows spawn. Replace only model/UI work.
    with patch('tools.model_client.ModelClient.__init__', side_effect=AssertionError('Model calls forbidden')), \
            patch('tools.opencode_process.OpenCodeProcess._execute', side_effect=AssertionError('OpenCode forbidden')), \
            patch('runtime.assembly.ScenarioEvaluator', return_value=ProbeAssessor()), \
            patch('tools.opencode_browser.OpenCodeBrowser',
                  side_effect=lambda environment, headed=False: ProbeBrowser(environment, gate, dirty, role)):
        return execute_document(prefix, **kwargs)


class ProbeIsolationTests(TestCase):
    def test_worker_replaces_imported_assessor_and_blocks_real_model_construction(self):
        def check(*args, **kwargs):
            from runtime.assembly import ScenarioEvaluator
            from tools.model_client import ModelClient
            self.assertIsInstance(ScenarioEvaluator(), ProbeAssessor)
            with self.assertRaisesRegex(AssertionError, 'forbidden'):
                ModelClient()
        with patch(__name__ + '.execute_document', side_effect=check) as execute:
            execute_probe(None, gate=None, dirty=False)
        execute.assert_called_once()


@skipUnless(os.environ.get('E2E_PARALLEL_INTEGRATION') == '1',
            'Requires local app, Chat2DB, two provisioned accounts and Data Control; no models')
class LiveParallelTests(TestCase):
    def run_probe(self, dirty, role=None):
        directory = Path(gettempdir()).resolve() / ('parallel-smoke-' + str(uuid4()))
        source_dir = directory / 'scenarios'
        source_dir.mkdir(parents=True)
        for index in range(4):
            title = 'Expected clean failure' if index == 0 and not dirty else 'Probe'
            (source_dir / f'{index}.md').write_text(
                f'# Probe {index}\n功能点编码: new-parallel-probe-{index}\n## 用例列表\n'
                f'### {title}\n步骤:\n检查隔离的测试看板\n预期:\n看板可以访问\n', encoding='utf-8')
        options = RunOptions(source_dir, directory / 'report.json', workers=2,
                             debug=False)
        report = RunReport(ScenarioSource(source_dir), mode='SMOKE')
        env = DirectEnvironment()
        baseline = env.query('SELECT count(*)::text FROM data_control.runs WHERE closed_at IS NULL;')
        self.assertEqual(baseline, '0', 'Do not run this check alongside another test batch')
        try:
            with multiprocessing.get_context('spawn').Manager() as manager:
                execute = partial(execute_probe, gate=manager.Barrier(2), dirty=dirty, role=role)
                with patch('runtime.parallel_run.execute_document', execute):
                    run_parallel(ScenarioSource(source_dir), options, report)
            report.save(options.output)
            batch = report.data.get('parallel_batch')
            self.assertIsNotNone(batch, str(report.data['input_errors']))
            docs = report.data['documents']
            self.assertEqual(len(docs), 4, str(report.data['input_errors']))
            records = [doc['document_run'] for doc in docs]
            self.assertEqual(len({row['worker_pid'] for row in records[:2]}), 2)
            self.assertEqual(len({row['worker_account']['username'] for row in records[:2]}), 2)
            targets = [target for row in records for target in row['case_sandboxes'].values()]
            self.assertEqual(len({target['project_id'] for target in targets}), len(records))
            probes = [json.loads(path.read_text(encoding='utf-8'))
                      for path in directory.rglob('parallel-probe.json')]
            self.assertEqual(len(probes), len(docs), str([
                json.loads(path.read_text(encoding='utf-8')) for path in directory.rglob('probe-failure.json')]))
            self.assertTrue(all(probe['active_runs'] == 2 for probe in probes))
            if role == 'admin':
                self.assertTrue(all(probe['is_admin'] is True for probe in probes))
                self.assertEqual(len({probe['authenticated_user_id'] for probe in probes}), len(docs))
            self.assertEqual(report.data['metrics']['model_usage']['requests'], 0)
            if dirty:
                self.assertEqual(batch['status'], 'DIRTY')
                self.assertFalse(report.halted)
                self.assertFalse(env.resources.lock.exists())
                self.assertEqual(batch['not_started'], [])
                self.assertTrue(all(row['cleanup_status'] == 'DIRTY' for row in records))
                self.assertEqual(env.query('SELECT count(*)::text FROM data_control.runs WHERE closed_at IS NULL;'), '0')
            else:
                self.assertEqual(batch['status'], 'CLEAN')
                self.assertFalse(report.halted)
                self.assertFalse(env.resources.lock.exists())
                self.assertEqual(docs[0]['cases'][0]['status'], 'FAIL')
                self.assertEqual(docs[-1]['cases'][0]['status'], 'PASS')
                self.assertTrue(all(row['cleanup_status'] == 'CLEAN' for row in records))
                actors = [row['worker_account']['username'] for row in records]
                self.assertEqual(set(actors[:2]), set(actors[2:]))
        finally:
            batch = report.data.get('parallel_batch')
            if batch:
                if env.resources.lock.exists():
                    env.resources.release_batch(batch['id'], dirty=True)
                if dirty:
                    # Fixture teardown only: keep DIRTY results and remove this probe's generated rows.
                    for path in directory.rglob('scenario-data.json'):
                        record = json.loads(path.read_text(encoding='utf-8'))
                        env.query("SELECT data_control.cleanup_resources('%s'::uuid,NULL::uuid)::text;" % record['run_id'])
        self.assertEqual(env.query('SELECT count(*)::text FROM data_control.runs WHERE closed_at IS NULL;'), '0')
        self.assertFalse(env.resources.lock.exists())
        self.assertEqual(env.query("SELECT count(*)::text FROM data_control.parallel_batch;"), '0')
        for path in directory.rglob('scenario-data.json'):
            record = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(env.stats(record['run_id'])['ownedRows'], 0)
            self.assertEqual(env.query("SELECT count(*)::text FROM data_control.resources "
                                       f"WHERE run_id='{record['run_id']}'::uuid AND NOT retired;"), '0')
        print('Parallel probe evidence: ' + str(directory), flush=True)

    def test_clean_failure_reuses_account_slots_and_releases_batch(self):
        self.run_probe(dirty=False)

    def test_dirty_cleanup_continues_all_documents_and_releases_batch(self):
        self.run_probe(dirty=True)

    def test_parallel_admin_identities_are_distinct_and_reclaimed(self):
        self.run_probe(dirty=False, role='admin')
