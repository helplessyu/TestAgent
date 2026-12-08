import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from cli import RunOptions, parse_options
from runtime.case_checkpoint import CaseCheckpoint, checkpoint_directory, recover_checkpoints, recover_owner, start_batch_checkpoint
from runtime.document_run import document_results
from schemas import Assessment, CaseResult
from tests.support import make_document
from tests.support import Assessor, MemoryBrowser, MemoryData
from workflow.runner import GraphOrchestrator
import main


class CaseCheckpointTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.document = make_document(self.root)
        self.options = RunOptions(Path(self.document.source_path), self.root / 'report.json')

    def result(self, case, status='PASS', cleanup='CLEAN'):
        return CaseResult(case, '11111111-1111-4111-8111-111111111111',
                          Assessment(), status=status, cleanup_status=cleanup)

    def scope(self):
        return Mock(halted=False, lease_id=None, record={'run_id': '22222222-2222-4222-8222-222222222222',
                    'artifacts_dir': str(self.root / 'scope')})

    def test_resume_skips_only_successfully_cleaned_prefix(self):
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            checkpoint.commit(self.result(self.document.cases[0]))
        resumed = replace(self.options, resume=self.options.output)
        pipeline = Mock()
        pipeline.run_case.side_effect = lambda case, *args, **kwargs: self.result(case)
        with CaseCheckpoint(self.document, resumed) as checkpoint:
            results = list(document_results(pipeline, self.document, resumed, self.scope(), checkpoint))
        self.assertEqual(len(results), len(self.document.cases))
        self.assertEqual([c.args[0] for c in pipeline.run_case.call_args_list], list(self.document.cases[1:]))

    def test_failed_clean_case_is_recorded_and_next_case_runs_without_retry_on_resume(self):
        pipeline, scope = Mock(), self.scope()
        pipeline.run_case.side_effect = [self.result(self.document.cases[0], 'FAIL'),
                                         self.result(self.document.cases[1])]
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            results = list(document_results(pipeline, self.document, self.options, scope, checkpoint))
            self.assertTrue(checkpoint.finished)
            self.assertIsNone(checkpoint.data['pending'])
        self.assertEqual([r.status for r in results], ['FAIL', 'PASS'])
        self.assertEqual(pipeline.run_case.call_count, 2)
        scope.fail.assert_not_called()
        resumed = replace(self.options, resume=self.options.output)
        pipeline.run_case.reset_mock()
        with CaseCheckpoint(self.document, resumed) as checkpoint:
            restored = list(document_results(pipeline, self.document, resumed, self.scope(), checkpoint))
        self.assertEqual([r.status for r in restored], ['FAIL', 'PASS'])
        pipeline.run_case.assert_not_called()

    def test_dirty_case_without_verified_isolation_stops_without_advancing(self):
        pipeline = Mock()
        pipeline.run_case.return_value = self.result(self.document.cases[0], 'FAIL', 'DIRTY')
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            list(document_results(pipeline, self.document, self.options, self.scope(), checkpoint))
            self.assertEqual(checkpoint.completed, [])
        self.assertEqual(pipeline.run_case.call_count, 1)

    def test_isolated_dirty_case_advances_but_retains_its_cleanup_manifest(self):
        pipeline, scope = Mock(), self.scope()
        owner = '22222222-2222-4222-8222-222222222222'
        scope.lease_id = owner
        def run(case, *args, **kwargs):
            if case == self.document.cases[0]:
                scope.record['quarantined_runs'] = [{'run_id': owner, 'case_id': case.case_id}]
                scope.lease_id = '33333333-3333-4333-8333-333333333333'
                return self.result(case, 'FAIL', 'DIRTY')
            return self.result(case)
        pipeline.run_case.side_effect = run
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            results = list(document_results(pipeline, self.document, self.options, scope, checkpoint))
            self.assertTrue(checkpoint.finished)
            self.assertEqual(checkpoint.data['retained'][0]['owner'], owner)
            self.assertEqual(checkpoint.data['retained'][0]['case_id'], self.document.cases[0].case_id)
        self.assertEqual([r.status for r in results], ['FAIL', 'PASS'])

    def test_main_continues_cases_and_documents_and_restores_fail_results(self):
        other = self.root / 'other'
        other.mkdir()
        make_document(other)
        options = replace(self.options, source=self.root)
        class FailingFirstData(MemoryData):
            def prepare(self, request, context):
                raise RuntimeError('injected data preparation failure')
        data = FailingFirstData()
        browser = MemoryBrowser(data)
        browser.execute = Mock(wraps=browser.execute)
        pipeline = GraphOrchestrator(Assessor(), data, browser)
        with patch('main.parse_options', return_value=options), patch('main.build_pipeline', return_value=pipeline):
            self.assertEqual(main.main(), 1)
        report = json.loads(options.output.read_text(encoding='utf-8'))
        self.assertFalse(report['halted'])
        self.assertEqual(report['summary']['cases'], 4)
        self.assertEqual(report['summary']['failed'], 2)
        self.assertEqual(report['summary']['failed_scenarios'], 2)
        for document in report['documents']:
            self.assertEqual([r['status'] for r in document['cases']], ['FAIL', 'PASS'])
        browser.execute.reset_mock()
        with patch('main.parse_options', return_value=replace(options, resume=options.output)), \
                patch('main.build_pipeline', return_value=pipeline), patch('main.recover_checkpoints'):
            self.assertEqual(main.main(), 1)
        browser.execute.assert_not_called()
        restored = json.loads(options.output.read_text(encoding='utf-8'))
        self.assertEqual(restored['summary']['failed_scenarios'], 2)
        self.assertTrue(all(document['document_run']['status'] == 'FAIL' for document in restored['documents']))

    def test_retained_dirty_owner_is_recovered_with_its_original_browser_manifest(self):
        owner = '22222222-2222-4222-8222-222222222222'
        manifest = {'owner': owner, 'run_id': '11111111-1111-4111-8111-111111111111',
                    'case_id': self.document.cases[0].case_id, 'artifacts_dir': str(self.root / 'old-case')}
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            checkpoint.track_owner(owner, self.root / 'scope')
            checkpoint.data.update(database={'installation': 'db', 'database_oid': '1'}, retained=[manifest])
            checkpoint.save()
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.query.side_effect = ['{"installation":"db","database_oid":"1"}', '[]']
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env), \
                patch('runtime.case_checkpoint.recover_owner') as recover:
            recover_checkpoints(replace(self.options, resume=self.options.output))
        self.assertEqual(recover.call_args.args[-1], manifest)

    def test_changed_source_and_concurrent_access_are_rejected(self):
        with CaseCheckpoint(self.document, self.options):
            with self.assertRaisesRegex(Exception, '运行|占用'):
                with CaseCheckpoint(self.document, replace(self.options, resume=self.options.output)):
                    pass
        changed = replace(self.document, source_hash='changed')
        with self.assertRaisesRegex(ValueError, '原文'):
            with CaseCheckpoint(changed, replace(self.options, resume=self.options.output)):
                pass

    def test_crash_preserves_attempt_and_restarts_with_new_id(self):
        pipeline = Mock()
        pipeline.run_case.side_effect = KeyboardInterrupt
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            with self.assertRaises(KeyboardInterrupt):
                list(document_results(pipeline, self.document, self.options, self.scope(), checkpoint))
            old_id = checkpoint.data['pending']['run_id']
            self.assertEqual(checkpoint.completed, [])
        resumed = replace(self.options, resume=self.options.output)
        pipeline.run_case.side_effect = lambda case, *args, **kwargs: self.result(case)
        with CaseCheckpoint(self.document, resumed) as checkpoint:
            list(document_results(pipeline, self.document, resumed, self.scope(), checkpoint))
        self.assertNotEqual(old_id, pipeline.run_case.call_args_list[-len(self.document.cases)].kwargs['run_id'])

    def test_cli_resume_reuses_report_destination(self):
        with CaseCheckpoint(self.document, self.options):
            pass
        parsed = parse_options([self.document.source_path, '--resume', str(self.options.output)])
        self.assertEqual(parsed.output, self.options.output.resolve())
        self.assertEqual(parsed.resume, self.options.output.resolve())

    def test_failed_recovery_keeps_pending_manifest_and_application_lock(self):
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            checkpoint.track_owner('22222222-2222-4222-8222-222222222222', self.root / 'scope')
            checkpoint.data['database'] = {'installation': 'db', 'database_oid': '1'}
            checkpoint.save()
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.resources.lock.write_text(json.dumps({'run_id': '22222222-2222-4222-8222-222222222222'}))
        env.query.side_effect = [json.dumps({'installation': 'db', 'database_oid': '1'}),
                                 '["22222222-2222-4222-8222-222222222222"]']
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env), \
                patch('runtime.case_checkpoint.recover_owner', side_effect=RuntimeError('cleanup failed')):
            with self.assertRaisesRegex(RuntimeError, 'cleanup failed'):
                recover_checkpoints(replace(self.options, resume=self.options.output))
        self.assertTrue(env.resources.lock.exists())
        with CaseCheckpoint(self.document, replace(self.options, resume=self.options.output)) as checkpoint:
            self.assertTrue(checkpoint.data['owners'])

    def test_successful_recovery_cleans_before_releasing_lock(self):
        owner = '22222222-2222-4222-8222-222222222222'
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            checkpoint.track_owner(owner, self.root / 'scope')
            checkpoint.data['database'] = {'installation': 'db', 'database_oid': '1'}
            checkpoint.save()
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.resources.lock.write_text(json.dumps({'run_id': owner}))
        env.query.side_effect = ['{"installation":"db","database_oid":"1"}', '["' + owner + '"]']
        def cleanup(*args):
            self.assertTrue(env.resources.lock.exists())
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env), \
                patch('runtime.case_checkpoint.recover_owner', side_effect=cleanup) as recover:
            recover_checkpoints(replace(self.options, resume=self.options.output))
        recover.assert_called_once()
        self.assertFalse(env.resources.lock.exists())
        with CaseCheckpoint(self.document, replace(self.options, resume=self.options.output)) as checkpoint:
            self.assertEqual(checkpoint.data['owners'], {})

    def test_recovery_seals_owner_then_stops_browser_before_deleting_data(self):
        owner = '22222222-2222-4222-8222-222222222222'
        pending = {'run_id': owner, 'owner': owner, 'artifacts_dir': str(self.root)}
        (self.root / 'browser-state.json').write_text(json.dumps({'run_id': owner, 'session': 'old-session'}))
        env = Mock()
        env.query.side_effect = ['{"status":null}',
            '{"run_id":"' + owner + '","status":"DIRTY"}', '{"status":"CLEAN","remaining":0}']
        order = Mock()
        order.attach_mock(env.query, 'query')
        with patch('tools.browser_evidence.AgentBrowserEvidence') as browser, \
                patch('tools.data_control.DataControl._cleanup_files') as files:
            order.attach_mock(browser.return_value.close, 'stop_browser')
            order.attach_mock(files, 'files')
            recover_owner(env, owner, self.root, pending)
        self.assertEqual([call[0] for call in order.mock_calls], ['query', 'query', 'stop_browser', 'files', 'query'])
        self.assertIn('quarantine_run', env.query.call_args_list[1].args[0])

    def test_unconfirmed_recovered_browser_prevents_data_cleanup(self):
        from tools.browser_evidence import AgentBrowserEvidence, BrowserCommandError
        owner = '22222222-2222-4222-8222-222222222222'
        pending = {'run_id': owner, 'owner': owner, 'artifacts_dir': str(self.root)}
        (self.root / 'browser-state.json').write_text(json.dumps({'run_id': owner, 'session': 'old-session'}))
        with patch('tools.browser_evidence.shutil.which', return_value='agent-browser'):
            browser = AgentBrowserEvidence({})
        browser.command = Mock(side_effect=BrowserCommandError(['close'], 'BROWSER_COMMAND_TIMEOUT'))
        env = Mock()
        env.query.side_effect = ['{"status":null}', '{"run_id":"' + owner + '","status":"DIRTY"}']
        with patch('tools.browser_evidence.AgentBrowserEvidence', return_value=browser), \
                patch('tools.data_control.DataControl._cleanup_files') as files:
            with self.assertRaisesRegex(RuntimeError, 'BROWSER_STOP_NOT_CONFIRMED'):
                recover_owner(env, owner, self.root, pending)
        self.assertTrue(browser.started)
        files.assert_not_called()
        self.assertEqual(env.query.call_count, 2)

    def test_main_resume_runs_only_interrupted_case_from_start(self):
        data = MemoryData()
        browser = MemoryBrowser(data)
        pipeline = GraphOrchestrator(Assessor(), data, browser)
        execute = browser.execute
        def interrupt(case, *args, **kwargs):
            if case == self.document.cases[1]:
                raise KeyboardInterrupt
            return execute(case, *args, **kwargs)
        browser.execute = Mock(side_effect=interrupt)
        with patch('main.parse_options', return_value=self.options), patch('main.build_pipeline', return_value=pipeline):
            self.assertEqual(main.main(), 1)
        browser.execute = Mock(side_effect=execute)
        resumed = replace(self.options, resume=self.options.output)
        with patch('main.parse_options', return_value=resumed), \
                patch('main.build_pipeline', return_value=pipeline), patch('main.recover_checkpoints') as recover:
            self.assertEqual(main.main(), 0)
        recover.assert_called_once()
        self.assertEqual([call.args[0].case_id for call in browser.execute.call_args_list],
                         [self.document.cases[1].case_id])
        report = json.loads(self.options.output.read_text(encoding='utf-8'))
        self.assertEqual(report['summary']['passed'], 2)

    def test_batch_can_recover_before_any_document_has_started(self):
        directory = checkpoint_directory(self.options)
        directory.mkdir()
        batch = {'id': 'old-batch', 'database': {'installation': 'db', 'database_oid': '1'}}
        (directory / 'batch.json').write_text(json.dumps(batch))
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.resources.lock.write_text(json.dumps({'batch_id': 'old-batch'}))
        env.query.side_effect = ['{"installation":"db","database_oid":"1"}', '[]', '["old-batch"]']
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env):
            recover_checkpoints(replace(self.options, resume=self.options.output))
        env.resources.parallel_batch.assert_called_once_with('old-batch', start=False)
        self.assertFalse(env.resources.lock.exists())

    def test_batch_database_mismatch_cannot_release_original_lock(self):
        directory = checkpoint_directory(self.options)
        directory.mkdir()
        (directory / 'batch.json').write_text(json.dumps({'id': 'old-batch',
            'database': {'installation': 'old-db', 'database_oid': '1'}}))
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.resources.lock.write_text(json.dumps({'batch_id': 'old-batch'}))
        env.query.return_value = '{"installation":"other-db","database_oid":"1"}'
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env):
            with self.assertRaisesRegex(ValueError, '数据库身份'):
                recover_checkpoints(replace(self.options, resume=self.options.output))
        self.assertTrue(env.resources.lock.exists())
        env.resources.parallel_batch.assert_not_called()

    def test_accidental_restart_does_not_overwrite_old_batch_identity(self):
        directory = checkpoint_directory(self.options)
        directory.mkdir()
        original = {'id': 'old-batch', 'database': {'installation': 'db', 'database_oid': '1'}}
        path = directory / 'batch.json'
        path.write_text(json.dumps(original))
        with self.assertRaisesRegex(ValueError, '--resume'):
            start_batch_checkpoint(self.options, 'new-batch', Mock())
        self.assertEqual(json.loads(path.read_text()), original)

    def test_recovery_does_not_remove_a_new_unrelated_application_lock(self):
        owner = '22222222-2222-4222-8222-222222222222'
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            checkpoint.track_owner(owner, self.root / 'scope')
            checkpoint.data['database'] = {'installation': 'db', 'database_oid': '1'}
            checkpoint.save()
        env = Mock()
        env.resources.lock = self.root / 'app.lock'
        env.query.side_effect = ['{"installation":"db","database_oid":"1"}', '["' + owner + '"]']
        def new_run(*args):
            env.resources.lock.write_text('{"run_id":"another-run"}')
        with patch('runtime.case_checkpoint.DirectEnvironment', return_value=env), \
                patch('runtime.case_checkpoint.recover_owner', side_effect=new_run):
            recover_checkpoints(replace(self.options, resume=self.options.output))
        self.assertTrue(env.resources.lock.exists())

    def test_unscoped_case_records_its_own_run_as_resource_owner(self):
        with CaseCheckpoint(self.document, self.options) as checkpoint:
            run_id = checkpoint.begin(self.document.cases[0], self.scope(), self.root / 'case')
            self.assertEqual(checkpoint.data['pending']['owner'], run_id)
            self.assertIn(run_id, checkpoint.data['owners'])
