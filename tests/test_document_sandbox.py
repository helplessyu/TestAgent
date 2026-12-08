import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from runtime.document_sandbox import DocumentSandbox
from runtime.attachment_cleanup import cleanup_attachments
from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tests.support import Assessor, MemoryBrowser, MemoryData, make_document
from workflow.runner import GraphOrchestrator
from uuid import UUID, uuid4
from runtime.assembly import build_pipeline


RUN = '11111111-1111-4111-8111-111111111111'
CASE = '22222222-2222-4222-8222-222222222222'
TARGET = {'user_id': str((UUID(CASE).int & ((1 << 63) - 1)) or 1),
          'project_id': '21', 'board_id': '31', 'list_id': '41', 'list_name': 'fixture'}


class DocumentSandboxTests(TestCase):
    def test_pipeline_creates_sandbox_for_global_and_unknown_documents(self):
        with TemporaryDirectory() as tmp, \
                patch('tools.opencode_browser.OpenCodeBrowser'), \
                patch('runtime.assembly.ScenarioEvaluator'), \
                patch('runtime.assembly._settings', return_value={'DATA_CONTROL_SIGNING_KEY':'1'*64}):
            env = self.environment()
            pipeline = build_pipeline(Mock(browser_backend='agent-browser'), environment=env)
            for scenario in ('fc-admin-users-list', 'new-unreviewed-scene'):
                sandbox = pipeline.sandbox_factory(Mock(scenario_id=scenario), RunContext(RUN, scenario, Path(tmp)))
                self.assertIsInstance(sandbox, DocumentSandbox)
                self.assertIs(sandbox.environment, env)

    def environment(self):
        env = DirectEnvironment()
        env.state = {'app': {}, 'worker': {'user_id': '11', 'project_id': '12', 'board_id': '13'}}
        env.resources = Mock(lease_run=RUN)
        env.query = Mock(side_effect=['true', json.dumps(TARGET)])
        return env

    def test_capture_precedes_fixture_writes_and_slot_identity_is_restored(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            previous = env.state['worker']
            sandbox = DocumentSandbox(env, RunContext(RUN, 'doc#sandbox', Path(tmp)))
            order = Mock()
            order.attach_mock(env.resources.acquire, 'capture')
            order.attach_mock(env.resources.execute_setup, 'setup')
            sandbox.open()
            child = RunContext(CASE, 'case#1', Path(tmp), lease_id=RUN)
            self.assertEqual(sandbox.open_case(child), TARGET)
            self.assertEqual([call[0] for call in order.mock_calls], ['capture', 'capture', 'setup'])
            sql = env.resources.execute_setup.call_args.args[0]
            self.assertIn(CASE, sql)
            self.assertNotIn('DELETE', sql)
            self.assertEqual(env.state['worker']['project_id'], '21')
            self.assertIn('INSERT INTO public.project_manager', sql)
            self.assertIn("'editor'", sql)
            sandbox.close()
            self.assertEqual([call.args[0] for call in env.resources.release.call_args_list], [child, sandbox.context])
            self.assertIs(env.state['worker'], previous)

    def test_sandbox_role_baseline_matches_assessment_and_data_request(self):
        prompt = (Path(__file__).resolve().parents[1] / 'prompts/assessment.txt').read_text(encoding='utf-8')
        for token in ('is_admin=false', 'project_manager', 'editor', 'is_admin=true'):
            self.assertIn(token, prompt)

        class BoundData(MemoryData):
            def prepare(self, request, context, *, board_id=None):
                return super().prepare(request, context)

        seen_test_data = []

        class CapturingBrowser(MemoryBrowser):
            def execute(self, case, context, test_data=None):
                seen_test_data.append(test_data)
                return super().execute(case, context, test_data=test_data)

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            document = make_document(root)
            data = BoundData()
            sandbox = Mock()
            sandbox.open_case.return_value = TARGET
            pipeline = GraphOrchestrator(Assessor(), data, CapturingBrowser(data), sandbox_factory=lambda *_: sandbox)
            with pipeline.document_scope(document, root / 'scope') as scope:
                result = pipeline.run_case(document.cases[0], root / 'case', document, scope=scope)
                self.assertEqual(result.status, 'PASS')
                result2 = pipeline.run_case(document.cases[1], root / 'case2', document, scope=scope)
                self.assertEqual(result2.status, 'PASS')
        self.assertEqual(len(data.requests), 1)
        for token in ('is_admin=false', 'project_manager', 'editor'):
            self.assertIn(token, data.requests[0])
        self.assertEqual(len(seen_test_data), 2)
        for handed in seen_test_data:
            actor = handed['actor']
            self.assertIs(actor['is_admin'], False)
            self.assertEqual(actor['project_role'], 'project_manager')
            self.assertEqual(actor['board_role'], 'editor')
            for token in ('is_admin=false', 'project_manager', 'editor'):
                self.assertIn(token, actor['rules'])

    def test_uncertain_creation_is_reclaimed_and_foreign_target_is_rejected(self):
        with TemporaryDirectory() as tmp:
            for response in (RuntimeError('response lost'), json.dumps({**TARGET, 'user_id': '99'})):
                env = self.environment()
                if isinstance(response, Exception):
                    env.resources.execute_setup.side_effect = response
                else:
                    env.query.side_effect = ['true', response]
                sandbox = DocumentSandbox(env, RunContext(RUN, 'doc#sandbox', Path(tmp)))
                sandbox.open()
                with self.assertRaises(RuntimeError):
                    sandbox.open_case(RunContext(CASE, 'case#1', Path(tmp), lease_id=RUN))
                sandbox.close()
                self.assertEqual(env.resources.release.call_count, 2)

    def test_old_database_fails_before_acquiring_or_creating_resources(self):
        with TemporaryDirectory() as tmp:
            env = self.environment()
            env.query.side_effect = ['false']
            sandbox = DocumentSandbox(env, RunContext(RUN, 'doc#sandbox', Path(tmp)))
            with self.assertRaisesRegex(Exception, 'tools/data_control.sql'):
                sandbox.open()
            env.resources.acquire.assert_not_called()
            env.resources.execute_setup.assert_not_called()

    def test_document_lease_is_borrowed_even_without_shared_data_planning(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            document = make_document(root)
            data = MemoryData()
            sandbox = Mock()
            sandbox.open_case.return_value = TARGET
            assessor = Assessor()
            assessor.plan_document = Mock(side_effect=AssertionError('No model needed for sandbox'))
            pipeline = GraphOrchestrator(assessor, data, MemoryBrowser(data),
                                         sandbox_factory=lambda *_: sandbox)
            with pipeline.document_scope(document, root / 'scope') as scope:
                pipeline.run_case(document.cases[0], root / 'case', document, scope=scope)
                self.assertEqual(scope.lease_id, scope.record['run_id'])
                self.assertEqual(scope.record['mode'], 'sandbox')
            sandbox.close.assert_called_once()
            self.assertEqual(scope.record['cleanup_status'], 'CLEAN')

    def test_live_browser_and_cleanup_failure_are_dirty_without_halting(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            document = make_document(root)
            for live in (True, False):
                data = MemoryData()
                sandbox = Mock()
                sandbox.open_case.return_value = TARGET
                sandbox.close.side_effect = RuntimeError('residue')
                pipeline = GraphOrchestrator(Assessor(), data, MemoryBrowser(data, stopped=not live),
                                             sandbox_factory=lambda *_: sandbox)
                with pipeline.document_scope(document, root / str(live)) as scope:
                    pipeline.run_case(document.cases[1], root / ('case' + str(live)), document, scope=scope)
                self.assertFalse(scope.halted)
                self.assertEqual(scope.record['cleanup_status'], 'DIRTY')
                sandbox.quarantine.assert_called()

    def test_each_case_gets_fresh_targets_and_cleans_before_the_next_case(self):
        class BoundData(MemoryData):
            def prepare(self, request, context, *, board_id=None):
                return super().prepare(request, context)

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            document = make_document(root)
            data = BoundData()
            sandbox = Mock()
            sandbox.open_case.side_effect = [TARGET, {**TARGET, 'project_id': '22', 'board_id': '32'}]
            assessor = Assessor()
            assessor.plan_document = Mock(side_effect=AssertionError('No shared mutable fixtures'))
            pipeline = GraphOrchestrator(assessor, data, MemoryBrowser(data), sandbox_factory=lambda *_: sandbox)
            with pipeline.document_scope(document, root / 'scope') as scope:
                for index, case in enumerate(document.cases):
                    result = pipeline.run_case(case, root / str(index), document, scope=scope)
                    self.assertEqual(result.status, 'PASS')
                    self.assertIsNone(scope.board_target)
                    self.assertEqual(sandbox.finish_case.call_count, index + 1)
                    self.assertEqual(data.rows, {})
                self.assertEqual({target['project_id'] for target in scope.record['case_sandboxes'].values()}, {'21', '22'})


class AttachmentCleanupTests(TestCase):
    def test_only_registered_directory_is_removed_and_confirmation_follows_removal(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            owned = root / 'owned-123'
            owned.mkdir()
            (owned / 'thumbnail').touch()
            keep = root / 'unrelated'
            keep.mkdir()
            env = Mock()

            def query(sql):
                if 'confirm_attachment_cleanup' in sql:
                    self.assertFalse(owned.exists())
                    self.assertIn(CASE, sql)
                    return RUN
                return json.dumps([{'dirname': owned.name, 'shared': False}])

            env.query.side_effect = query
            cleanup_attachments(env, root, RUN, CASE)
            self.assertTrue(keep.exists())

    def test_shared_and_escaping_paths_are_rejected_before_deleting_anything(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            owned = root / 'owned'
            owned.mkdir()
            for bad in ({'dirname': '../outside', 'shared': False},
                        {'dirname': 'shared', 'shared': True},
                        {'dirname': '.', 'shared': False}):
                env = Mock()
                env.query.return_value = json.dumps([{'dirname': 'owned', 'shared': False}, bad])
                with self.assertRaises(ValueError):
                    cleanup_attachments(env, root, RUN)
                self.assertTrue(owned.exists())
                self.assertEqual(env.query.call_count, 1)

    def test_missing_files_can_be_retried_but_bad_confirmation_stays_failed(self):
        with TemporaryDirectory() as tmp:
            env = Mock()
            env.query.side_effect = [json.dumps([{'dirname': 'already-removed', 'shared': False}]), 'wrong-owner']
            with self.assertRaisesRegex(RuntimeError, 'NOT_VERIFIED'):
                cleanup_attachments(env, Path(tmp), RUN)


@skipUnless(os.environ.get('E2E_SANDBOX_INTEGRATION') == '1', 'Opt-in local database check; no model calls')
class LiveDocumentSandboxTests(TestCase):
    def test_real_fixture_case_ownership_and_document_reclamation(self):
        env = DirectEnvironment()
        previous = env.ensure().get('worker')
        projects = []
        for _ in range(2):
            run_id = str(uuid4())
            directory = Path(gettempdir()).resolve() / ('sandbox-smoke-' + run_id)
            directory.mkdir(parents=True)
            context = RunContext(run_id, 'sandbox-smoke', directory)
            sandbox = DocumentSandbox(env, context)
            try:
                sandbox.open()
                child = RunContext(str(uuid4()), 'case#1', directory / 'case', lease_id=run_id)
                child.evidence_dir.mkdir()
                target = sandbox.open_case(child)
                projects.append(target['project_id'])
                self.assertEqual(env.boards.list_context(target['board_id'])['project_id'], target['project_id'])
                env.resources.execute_setup(
                    'INSERT INTO public.card (board_id,list_id,name,created_by_id) '
                    f"VALUES ({target['board_id']},{target['list_id']},'{child.run_id}',{target['user_id']});", child)
                env.resources.execute_setup('DELETE FROM public.list WHERE id=' + target['list_id'], child)
                self.assertEqual(env.query('SELECT count(*)::text FROM public.card WHERE board_id=' + target['board_id']), '2')
                sandbox.finish_case()
                self.assertEqual(env.stats(child.run_id)['ownedRows'], 0)
                self.assertEqual(env.query('SELECT count(*)::text FROM public.project WHERE id=' + target['project_id']), '0')
            finally:
                sandbox.close()
            self.assertIs(env.state.get('worker'), previous)
            self.assertEqual(env.stats(run_id)['ownedRows'], 0)
            self.assertIsNone(env.resources.lease_run)
            self.assertEqual(json.loads((directory / 'data-control.json').read_text())['status'], 'CLEAN')
        self.assertNotEqual(*projects)
