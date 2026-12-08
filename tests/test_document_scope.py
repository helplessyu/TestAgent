import json
import os
from dataclasses import replace
from parsers.scenario_source import ScenarioSource
from runtime.report import RunReport
from runtime.state_store import JsonRunStore
from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import data_control_teardown_sql, validate_data_plan

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from cli import parse_options
from tests.support import Assessor, MemoryBrowser, MemoryData, make_document
from workflow.runner import GraphOrchestrator


class DocumentScopeTests(unittest.TestCase):
    def test_document_without_sandbox_never_prepares_shared_data(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            document = make_document(root)
            assessor, data = Assessor(), MemoryData()
            assessor.plan_document = Mock(side_effect=AssertionError('Retired shared planner'))
            pipeline = GraphOrchestrator(assessor, data, MemoryBrowser(data))
            with pipeline.document_scope(document, root / 'scope') as scope:
                self.assertIsNone(scope.lease_id)
                self.assertEqual(data.prepared, [])
                for index, case in enumerate(document.cases):
                    result = pipeline.run_case(case, root / str(index), document, scope=scope)
                    self.assertEqual(result.status, 'PASS')
                    self.assertEqual(data.rows, {})
            assessor.plan_document.assert_not_called()
            self.assertEqual(scope.record['cleanup_status'], 'NOT_REQUIRED')

    def test_shared_data_option_is_rejected(self):
        with TemporaryDirectory() as directory:
            document = make_document(Path(directory))
            with patch('sys.stderr'), self.assertRaises(SystemExit):
                parse_options([document.source_path, '--no-shared-data'])


class CaseBoundaryTests(unittest.TestCase):
    def test_blocked_case_reports_missing_spec_before_assessment_or_browser(self):
        source = Path(__file__).resolve().parents[1] / 'data/scenarios/list/fc-list-edit.md'
        with TemporaryDirectory() as directory:
            assessor, data, browser = Mock(), Mock(), Mock()
            pipeline = GraphOrchestrator(assessor, data, browser)
            state = pipeline.run(source, 3, Path(directory) / 'evidence')
        self.assertEqual(state['input']['case']['case_id'], 'fc-list-edit#3')
        self.assertEqual(state['issues'][0]['code'], 'CASE_BLOCKED')
        self.assertIn('未定义列表名称的最大字符数', state['final_result']['summary'])
        self.assertIsNone(state['test_result'])
        assessor.assess.assert_not_called()
        browser.execute.assert_not_called()

    def test_record_write_retries_when_windows_temporarily_locks_destination(self):
        with TemporaryDirectory() as directory:
            store = JsonRunStore(Path(directory))
            store.write('state.json', {'attempt': 1})
            replace_file = os.replace
            error = PermissionError('sharing violation')
            error.winerror = 32
            with patch('runtime.state_store.os.replace') as replace:
                def retry_once(source, target):
                    if replace.call_count == 1:
                        raise error
                    return replace_file(source, target)

                replace.side_effect = retry_once
                store.write('state.json', {'attempt': 2})
                self.assertEqual(replace.call_count, 2)
            self.assertEqual(store.read('state.json'), {'attempt': 2})

    def test_scoped_cleanup_checks_all_data_control_registered_tables(self):
        with TemporaryDirectory() as directory:
            root=Path(directory)
            env=Mock(spec=['stats'])
            env.stats.return_value={'ownedRows':1}
            agent=DirectDataAgent(env, Mock())
            context=RunContext('11111111-1111-4111-8111-111111111111','shared',root,lease_id='11111111-1111-4111-8111-111111111111')
            prepared=PreparedData('plan')
            agent.plans['plan']={'plan':{'execution':{'environment_id':'direct','data_source_id':1}},
                                 'context':context,'tables':['items'],'frozen':{},'setup_started':True}
            self.assertFalse(agent.verify_cleanup(prepared,context),'registered rows must prevent CLEAN')

    def test_child_can_borrow_but_cannot_release_parent_lease(self):
        with TemporaryDirectory() as directory, patch('tools.data_control.DataControl._cleanup_files'):
            env=DirectEnvironment(); env.resources.lock=Path(directory)/'lease.json'; env.state={'app':{}}
            parent=RunContext('11111111-1111-4111-8111-111111111111','shared',Path(directory))
            child=RunContext('22222222-2222-4222-8222-222222222222','case',Path(directory),lease_id=parent.run_id)
            env.query=Mock(side_effect=[json.dumps({'run_id':parent.run_id,'status':'ACTIVE'}),
                                       json.dumps({'run_id':parent.run_id,'creator_run_id':child.run_id,'status':'ACTIVE'}),
                                       json.dumps({'run_id':parent.run_id,'creator_run_id':child.run_id,'status':'CLEAN','remaining':0}),
                                       json.dumps({'run_id':parent.run_id,'status':'CLEAN','remaining':0})])
            env.resources.acquire(parent); env.resources.acquire(child); env.resources.release(child)
            self.assertTrue(env.resources.lock.exists())
            with self.assertRaises(Exception):
                env.resources.acquire(replace(child,lease_id=None))
            env.resources.release(parent)
            self.assertFalse(env.resources.lock.exists())

    def test_policy_exposes_tables_for_data_control_scoped_verification(self):
        marker='11111111-1111-4111-8111-111111111111'
        plan={'setupSql':f"INSERT INTO public.items (name) VALUES ('base-{marker}');",
              'teardownSql':data_control_teardown_sql(marker),'expectedSetupRows':1}
        value=validate_data_plan(plan,marker,{'items'})
        self.assertEqual(value['tables'], ['items'])

    def test_document_cleanup_failure_changes_exit_code(self):
        with TemporaryDirectory() as directory:
            root=Path(directory);document=make_document(root)
            report=RunReport(ScenarioSource(Path(document.source_path)));report.start_document(document)
            report.finish_document({'status':'FAIL','cleanup_status':'DIRTY','reason':'cleanup failed'})
            self.assertEqual(report.save(root/'report.json'),1)
            self.assertEqual(report.data['summary']['failed_scenarios'],1)
            self.assertFalse(report.halted)
