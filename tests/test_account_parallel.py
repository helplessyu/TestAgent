from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Lock
from unittest import TestCase
from unittest.mock import Mock, patch

from cli import RunOptions
from parsers.markdown_parser import read_scenario, read_scenario_prefix
from parsers.scenario_source import ScenarioSource
from runtime.parallel_run import _run_documents, execute_document
from runtime.report import RunReport
from runtime.worker_accounts import WorkerAccount
from schemas import Assessment, CaseResult


class AccountParallelTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name)
        self.options = RunOptions(self.directory, self.directory / 'report.json', workers=2)
        self.source = ScenarioSource(self.directory)
        self.report = RunReport(self.source)
        self.accounts = [WorkerAccount({'mode': 'direct', 'app': {'username': f'worker{i}'},
                                       'worker': {'user_id': str(i), 'project_id': str(i + 10),
                                                  'board_id': str(i + 20)}}) for i in (1, 2)]
        self.batch = {'workers': 2, 'not_started': []}

    def document(self, name, scenario='fc-list-collapse'):
        path = self.directory / (name + '.md')
        path.write_text(f'# {name}\n功能点编码: {scenario}\n\n## 用例列表\n'
                        '\n### 一个用例\n步骤:\n查看页面\n预期:\n页面显示\n', encoding='utf-8')

    def run_batch(self, execute):
        with ThreadPoolExecutor(max_workers=2) as executor:
            return _run_documents(self.source, self.options, executor, execute,
                                  self.report, self.batch, self.accounts)

    def run_completed(self, execute):
        def submit(function, *args, **kwargs):
            future = Future()
            try:
                future.set_result(function(*args, **kwargs))
            except Exception as error:
                future.set_exception(error)
            return future
        executor = Mock()
        executor.submit.side_effect = submit
        return _run_documents(self.source, self.options, executor, execute,
                              self.report, self.batch, self.accounts)

    def test_parallel_documents_use_different_accounts_and_reuse_idle_slot(self):
        for name in ('one', 'two', 'three', 'four'):
            self.document(name)
        gate, guard = Barrier(2, timeout=3), Lock()
        active, seen = set(), []

        def execute(prefix, *, state, limit):
            user = state['app']['username']
            with guard:
                self.assertNotIn(user, active)
                active.add(user)
                seen.append(user)
            gate.wait()
            with guard:
                active.remove(user)
            return read_scenario(prefix.path, prefix=prefix), [], {'status': 'PASS', 'cleanup_status': 'CLEAN'}

        self.assertFalse(self.run_batch(execute))
        self.assertEqual(len(seen), 4)
        self.assertEqual(set(seen), {'worker1', 'worker2'})
        self.assertEqual(len(self.report.data['documents']), 4)

    def test_global_and_unknown_documents_share_parallel_slots(self):
        self.document('a-global', 'fc-admin-users-list')
        self.document('b-unknown', 'new-unreviewed-scene')
        gate, guard = Barrier(2, timeout=3), Lock()
        seen = []

        def execute(prefix, *, state, limit):
            self.assertNotIn('exclusive', state['worker'])
            with guard:
                seen.append(state['app']['username'])
            gate.wait()
            return read_scenario(prefix.path, prefix=prefix), [], {'status': 'PASS', 'cleanup_status': 'CLEAN'}

        self.assertFalse(self.run_batch(execute))
        self.assertEqual(set(seen), {'worker1', 'worker2'})
        self.assertTrue(all(doc['document_run']['execution_mode'] == 'parallel'
                            for doc in self.report.data['documents']))

    def test_clean_failure_does_not_stop_later_documents(self):
        for name in ('a-failed', 'b-next', 'c-next'):
            self.document(name, 'new-unreviewed-scene')
        execute = Mock(side_effect=lambda prefix, **kw: (
            read_scenario(prefix.path, prefix=prefix), [], {'status': 'FAIL', 'cleanup_status': 'CLEAN'}))
        self.assertFalse(self.run_completed(execute))
        self.assertEqual(execute.call_count, 3)
        self.assertEqual(len(self.report.data['documents']), 3)

    def test_dirty_worker_does_not_stop_other_documents(self):
        self.document('a-global', 'fc-admin-users-list')
        self.document('b-local')
        execute = Mock(side_effect=lambda prefix, **kw: (
            read_scenario(prefix.path, prefix=prefix), [], {'status': 'FAIL', 'cleanup_status': 'DIRTY'}))
        self.assertTrue(self.run_completed(execute))
        self.assertEqual(execute.call_count, 2)
        self.assertEqual(len(self.batch['not_started']), 2)
        self.assertTrue(all('case_id' in row for row in self.batch['not_started']))

    def test_global_limit_is_respected_across_documents(self):
        self.document('a-local')
        self.document('b-local')
        self.options = replace(self.options, limit=1)
        execute = Mock(side_effect=lambda prefix, **kw: (
            read_scenario(prefix.path, prefix=prefix), [], {'status': 'PASS', 'cleanup_status': 'CLEAN'}))
        self.assertFalse(self.run_batch(execute))
        self.assertEqual(execute.call_count, 1)

    def test_worker_crash_marks_dirty_and_preserves_partial_report(self):
        self.document('a-global', 'fc-admin-users-list')
        self.document('b-local')
        self.assertTrue(self.run_completed(Mock(side_effect=RuntimeError('private failure'))))
        self.assertEqual(len(self.report.data['input_errors']), 2)
        self.assertEqual(len(self.batch['not_started']), 0)

    def test_changed_document_fails_before_acquiring_data_resources(self):
        self.document('changed')
        path = self.directory / 'changed.md'
        prefix = read_scenario_prefix(path)
        path.write_text(path.read_text(encoding='utf-8') + '\nchanged', encoding='utf-8')
        with patch('runtime.parallel_run.DirectEnvironment') as environment:
            document, results, scope = execute_document(prefix, options=self.options,
                state=self.accounts[0].state, chat2db_config=None, batch_id='batch', signing_key='key', limit=None)
        environment.assert_not_called()
        self.assertIsNone(document)
        self.assertEqual(scope['cleanup_status'], 'NOT_REQUIRED')

    def test_execution_exception_uses_verified_document_cleanup_status(self):
        self.document('failure')
        prefix = read_scenario_prefix(self.directory / 'failure.md')
        pipeline = Mock()
        scope = pipeline.document_scope.return_value
        scope.record = {'status': 'PASS', 'cleanup_status': 'DIRTY', 'reason': '',
                        'run_id': '11111111-1111-4111-8111-111111111111', 'artifacts_dir': str(self.directory)}
        scope.lease_id = None
        scope.halted = False
        scope.__enter__ = Mock(return_value=scope)
        scope.__exit__ = Mock(side_effect=lambda *_: scope.record.update(cleanup_status='CLEAN'))
        pipeline.run_case.side_effect = PermissionError('private failure')
        with patch('runtime.parallel_run.DirectEnvironment') as environment, \
                patch('runtime.parallel_run.build_pipeline', return_value=pipeline):
            environment.return_value.resources.lease_run = None
            environment.return_value.query.return_value = '{"installation":"db","database_oid":"1"}'
            document, results, record = execute_document(prefix, options=self.options,
                state=self.accounts[0].state, chat2db_config=None, batch_id='batch', signing_key='key', limit=None)
        self.assertIsNotNone(document)
        self.assertEqual(results, [])
        self.assertEqual((record['status'], record['cleanup_status']), ('FAIL', 'CLEAN'))

    def test_successful_worker_executes_every_case_in_the_document(self):
        self.document('success')
        path = self.directory / 'success.md'
        with path.open('a', encoding='utf-8') as stream:
            stream.write('\n### 第二条用例\n步骤:\n查看页面\n预期:\n页面显示\n')
        prefix = read_scenario_prefix(path)
        pipeline = Mock()
        scope = pipeline.document_scope.return_value
        scope.record = {'status': 'PASS', 'cleanup_status': 'CLEAN', 'reason': '',
                        'run_id': '11111111-1111-4111-8111-111111111111', 'artifacts_dir': str(self.directory)}
        scope.lease_id = None
        scope.halted = False
        scope.__enter__ = Mock(return_value=scope)
        scope.__exit__ = Mock(return_value=False)
        pipeline.run_case.side_effect = lambda case, *args, **kwargs: CaseResult(
            case, kwargs['run_id'], Assessment(), status='PASS', cleanup_status='CLEAN')
        with patch('runtime.parallel_run.DirectEnvironment') as environment, \
                patch('runtime.parallel_run.build_pipeline', return_value=pipeline):
            environment.return_value.resources.lease_run = None
            environment.return_value.query.return_value = '{"installation":"db","database_oid":"1"}'
            document, results, record = execute_document(prefix, options=self.options,
                state=self.accounts[0].state, chat2db_config=None, batch_id='batch', signing_key='key', limit=None)
        self.assertEqual(len(results), len(document.cases))
        self.assertEqual(record['status'], 'PASS')

    def test_finished_failed_checkpoint_restores_failed_document_without_execution(self):
        from runtime.case_checkpoint import CaseCheckpoint
        self.document('failed')
        path = self.directory / 'failed.md'
        document = read_scenario(path)
        with CaseCheckpoint(document, self.options) as checkpoint:
            checkpoint.commit(CaseResult(document.cases[0], '11111111-1111-4111-8111-111111111111',
                                         Assessment(), status='FAIL', cleanup_status='CLEAN'))
        pipeline = Mock()
        scope = pipeline.document_scope.return_value
        scope.record = {'status': 'PASS', 'cleanup_status': 'NOT_REQUIRED', 'reason': ''}
        scope.halted = False
        with patch('runtime.parallel_run.DirectEnvironment') as environment, \
                patch('runtime.parallel_run.build_pipeline', return_value=pipeline):
            environment.return_value.resources.lease_run = None
            _, results, record = execute_document(read_scenario_prefix(path),
                options=replace(self.options, resume=self.options.output), state=self.accounts[0].state,
                chat2db_config=None, batch_id='batch', signing_key='key', limit=None)
        self.assertEqual(results[0].status, 'FAIL')
        self.assertEqual(record['status'], 'FAIL')
        pipeline.run_case.assert_not_called()
