import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from runtime.report import RunReport
from tests.support import Assessor, MemoryData, MemoryBrowser, make_document
from workflow.runner import GraphOrchestrator


class DirtyContinueTests(TestCase):
    def test_checkpointed_dirty_case_renews_owner_before_next_case(self):
        from cli import RunOptions
        from runtime.case_checkpoint import CaseCheckpoint
        from runtime.document_run import document_results
        with TemporaryDirectory() as directory:
            root = Path(directory)
            document = make_document(root)
            class BoundData(MemoryData):
                def prepare(self, request, context, **kwargs):
                    return super().prepare(request, context)
            data = BoundData()
            old, new = Mock(), Mock()
            old.open_case.return_value = new.open_case.return_value = {
                'user_id': '11', 'project_id': '21', 'board_id': '15', 'list_id': '31'}
            old.finish_case.side_effect = RuntimeError('owned attachment retained')
            pipeline = GraphOrchestrator(Assessor(), data, MemoryBrowser(data),
                                         sandbox_factory=Mock(side_effect=[old, new]))
            options = RunOptions(Path(document.source_path), root / 'report.json')
            scope = pipeline.document_scope(document, root / 'scope')
            with CaseCheckpoint(document, options) as checkpoint:
                checkpoint.bind_scope(scope)
                def verify_owner_intent():
                    self.assertIn(new.context.run_id, checkpoint.data['owners'])
                new.open.side_effect = verify_owner_intent
                with scope:
                    results = list(document_results(pipeline, document, options, scope, checkpoint))
                self.assertTrue(checkpoint.finished)
                self.assertEqual(len(checkpoint.data['owners']), 2)
                self.assertEqual(checkpoint.data['retained'][0]['owner'], old.context.run_id)
            self.assertEqual([result.status for result in results], ['FAIL', 'PASS'])
            self.assertFalse(scope.halted)
            self.assertEqual(scope.record['cleanup_status'], 'DIRTY')

    def test_dirty_cleanup_is_recorded_and_next_case_uses_a_new_lease(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp); doc=make_document(root)
            class BoundData(MemoryData):
                def prepare(self, request, context, **kwargs):
                    return super().prepare(request, context)
            data=BoundData()
            first=Mock(); second=Mock()
            first.open_case.return_value=second.open_case.return_value={'user_id':'11','project_id':'21','board_id':'15','list_id':'31'}
            first.finish_case.side_effect=RuntimeError('attachment cleanup unavailable')
            factory=Mock(side_effect=[first, second])
            pipeline=GraphOrchestrator(Assessor(),data,MemoryBrowser(data),sandbox_factory=factory)
            with pipeline.document_scope(doc,root/'scope') as scope:
                owner=scope.lease_id
                result=pipeline.run_case(doc.cases[0],root/'first',doc,scope=scope)
                self.assertEqual(result.cleanup_status,'DIRTY')
                self.assertFalse(scope.halted)
                self.assertNotEqual(scope.lease_id,owner)
                result2=pipeline.run_case(doc.cases[1],root/'second',doc,scope=scope)
                self.assertEqual(result2.status,'PASS')
                first.quarantine.assert_called_once()
            self.assertEqual(scope.record['cleanup_status'],'DIRTY')
            self.assertTrue(scope.record['quarantined_runs'])

    def test_dirty_report_does_not_mean_dispatch_halted(self):
        from schemas import ScenarioCase, CaseResult
        report=RunReport(Mock())
        report.start_document(Mock(source_path='scene.md',source_hash='hash',scenario_id='scene',title='scene',cases=[]))
        result=CaseResult(ScenarioCase('scene#1','scene','test','','step','expected'), 'run', None)
        result.status='FAIL'; result.cleanup_status='DIRTY'
        report.add_result(result)
        report.finish_document({'status':'FAIL','cleanup_status':'DIRTY'})
        self.assertFalse(report.halted)

    def test_unsafe_browser_gets_replaced_before_the_next_case(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp); doc=make_document(root)
            class BoundData(MemoryData):
                def prepare(self, request, context, **kwargs):
                    return super().prepare(request, context)
            old_data, new_data=BoundData(),BoundData()
            old_browser,new_browser=MemoryBrowser(old_data,stopped=False),MemoryBrowser(new_data)
            first,second=Mock(),Mock()
            first.open_case.return_value=second.open_case.return_value={'user_id':'11','project_id':'21','board_id':'15','list_id':'31'}
            replacement=GraphOrchestrator(Assessor(),new_data,new_browser,sandbox_factory=lambda *_:second)
            pipeline=GraphOrchestrator(Assessor(),old_data,old_browser,sandbox_factory=lambda *_:first,
                                       renew_factory=lambda:replacement)
            with pipeline.document_scope(doc,root/'scope') as scope:
                result=pipeline.run_case(doc.cases[1],root/'first',doc,scope=scope)
                self.assertEqual(result.cleanup_status,'DIRTY')
                self.assertFalse(scope.halted)
                self.assertIs(pipeline.browser,new_browser)
                self.assertIs(pipeline.data_agent,new_data)
                self.assertEqual(pipeline.run_case(doc.cases[0],root/'second',doc,scope=scope).status,'PASS')

    def test_fresh_environment_does_not_share_mutable_worker_credentials(self):
        from tools.direct_environment import DirectEnvironment
        env=DirectEnvironment()
        env.state={'mode':'direct','app':{'baseUrl':'http://localhost:1337','username':'actor','password':'private'},
                   'worker':{'user_id':'11'}}
        fresh=env.fresh()
        state=fresh.ensure()
        env.state['app']['username']='late-old-callback'
        env.state['worker']['user_id']='99'
        self.assertEqual(state['app']['username'],'actor')
        self.assertEqual(state['worker']['user_id'],'11')
        self.assertIsNot(fresh.resources,env.resources)

    def test_unstopped_untagged_owner_cannot_be_detached_as_if_isolated(self):
        from tools.direct_environment import DirectEnvironment
        from schemas import RunContext
        env=DirectEnvironment()
        env.resources.lease_run='11111111-1111-4111-8111-111111111111'
        env.resources.data_control=Mock(record={'scope':'exclusive_local_database_inserts'})
        context=RunContext(env.resources.lease_run,'probe',Path('.'))
        with self.assertRaisesRegex(Exception,'签名'):
            env.resources.quarantine(context,'dirty',worker_stopped=False)
        env.resources.data_control.quarantine.assert_not_called()



@skipUnless(os.environ.get('E2E_DIRTY_CONTINUE_INTEGRATION')=='1','Opt-in local Data Control lifecycle, models forbidden')
class LiveDirtyContinueTests(TestCase):
    def test_quarantined_data_stays_dirty_while_new_owner_runs_and_batch_unlocks(self):
        from uuid import uuid4
        from config import _settings
        from runtime.document_sandbox import DocumentSandbox
        from tools.direct_environment import DirectEnvironment
        from runtime.state_store import write_json
        from schemas import RunContext
        from exceptions import IntegrationError
        batch,old_owner,new_owner=[str(uuid4()) for _ in range(3)]
        directory=Path(gettempdir()).resolve()/('dirty-continue-'+batch)
        directory.mkdir()
        env=DirectEnvironment(batch_id=batch,signing_key=_settings()['DATA_CONTROL_SIGNING_KEY'])
        root=RunContext(old_owner,'dirty-probe',directory/'old');root.evidence_dir.mkdir()
        old=DocumentSandbox(env,root)
        new=None
        with patch('tools.model_client.ModelClient.__init__',side_effect=AssertionError('Models forbidden')):
            env.resources.reserve_batch(batch)
            try:
                env.resources.parallel_batch(batch,start=True)
                old.open()
                first=RunContext(str(uuid4()),'probe#1',directory/'case1',lease_id=old_owner)
                first.evidence_dir.mkdir()
                old.open_case(first)
                old.quarantine('injected cleanup failure')
                saved=json.loads(env.query(f"SELECT result::text FROM data_control.runs WHERE id='{old_owner}'::uuid;"))
                self.assertEqual(saved['status'],'DIRTY')
                self.assertGreater(saved['retained_resources'],0)
                fresh=env.fresh()
                context=RunContext(new_owner,'next-owner',directory/'new');context.evidence_dir.mkdir()
                new=DocumentSandbox(fresh,context);new.open()
                second=RunContext(str(uuid4()),'probe#2',directory/'case2',lease_id=new_owner)
                second.evidence_dir.mkdir()
                target=new.open_case(second)
                refs=fresh.reference_ids('user_account',context=second)
                self.assertEqual({r['id'] for r in refs},{target['user_id']})
                with self.assertRaises(IntegrationError):
                    env.resources.execute_setup("INSERT INTO public.project (name) VALUES ('late old worker');",first)
                self.assertEqual(json.loads(env.query(f"SELECT result::text FROM data_control.runs WHERE id='{old_owner}'::uuid;"))['status'],'DIRTY')
                new.close();new=None
                env.resources.release_batch(batch,dirty=True)
                self.assertFalse(env.resources.lock.exists())
                write_json({'old_owner':old_owner,'new_owner':new_owner,'old_status':'DIRTY',
                    'retained_resources':saved['retained_resources'],'second_owner_completed':True,
                    'old_owner_writes_rejected':True,'batch_unlocked':True},directory/'verification.json')
            finally:
                if new is not None:new.close()
                if env.resources.lock.exists():env.resources.release_batch(batch,dirty=True)
                # This fixture removes its own generated rows; it does not alter the recorded DIRTY result.
                env.query(f"SELECT data_control.cleanup_resources('{old_owner}'::uuid,NULL::uuid)::text;")
        print('Dirty continuation evidence: '+str(directory))
