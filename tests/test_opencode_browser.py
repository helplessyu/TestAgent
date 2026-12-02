import json
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from schemas import ScenarioCase, RunContext
from exceptions import IntegrationError


def events(directory, loaded=True, answer=None):
    def event(kind, **part):
        return {'type':kind,'sessionID':'native-session','timestamp':1000,
                'part':{'messageID':'message-1',**part}}
    result=[event('step_start')]
    if loaded:
        skill=directory/'.opencode/skills/agent-browser'
        result.append(event('tool_use',tool='skill',state={'status':'completed',
            'input':{'name':'agent-browser'},'output':'<skill_content name="agent-browser">existing skill</skill_content>',
            'metadata':{'name':'agent-browser','truncated':False,'dir':str(skill)}}))
    if answer is None:
        answer = json.dumps({'status':'PASS','summary':'所有原文预期已核对'})
    result.extend([event('text',text=answer),
                   event('step_finish',reason='stop',tokens={'input':100,'output':20,'reasoning':0,'cache':{'read':0,'write':0}})])
    return '\n'.join(json.dumps(value) for value in result),'',0


class NativeBrowserTests(unittest.TestCase):
    def setUp(self):
        from tools.opencode_browser import OpenCodeBrowser
        self.tmp=TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.directory=Path(self.tmp.name)
        self.context=RunContext('11111111-1111-4111-8111-111111111111','case#1',self.directory,'source')
        self.case=ScenarioCase('case#1','case','翻页','已登录','1. 点击下一页','1. 显示第二页\n2. 上一页可用')
        self.tools=MemoryTools()
        self.adapter=OpenCodeBrowser(SimpleNamespace(ensure=lambda: {
            'app': {'baseUrl': 'http://127.0.0.1:1337'}}),tools=self.tools)

    def run_native(self,callback,loaded=True,answer=None,preparation=None):
        def run(prompt,directory):
            self.adapter._dispatch('browser_cli',{'args':['skills','get','core']})
            if self.adapter.phase == 'preparation':
                (preparation or self.ready)()
            else:
                callback()
            return events(directory,loaded,answer)
        with patch.object(self.adapter,'_run',side_effect=run):
            return self.adapter.execute(self.case,self.context,test_data={'resources':{'name':'public'}})

    def ready(self):
        if self.adapter.phase == 'execution':
            return self.adapter.preparation
        return self.adapter._dispatch('record_preparation',{'status':'READY','observed':'已登录并确认前置条件'})

    def check(self,index,status='PASS',**metadata):
        return self.adapter._dispatch('record_check',{'expectation_index':index,'status':status,'observed':'真实现场可见',**metadata})

    def test_native_skill_and_independently_captured_checks_produce_pass(self):
        def work():
            self.ready();self.check(1);self.check(2)
        result=self.run_native(work)
        self.assertEqual(result.status,'PASS')
        self.assertEqual(len(result.checks),2)
        self.assertTrue(all(Path(ref).is_file() for check in result.checks for ref in check['evidence_refs']))
        index=json.loads((self.directory/'screenshot-index.json').read_text(encoding='utf-8'))
        self.assertEqual([item['stage'] for item in index['screenshots']],['preparation','verification','verification'])
        self.assertTrue(self.adapter.stop(self.context))

    def test_owned_identity_can_change_after_ready(self):
        self.tools.set_session = Mock(return_value={'browser_started': True})
        def work():
            self.adapter._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
            self.check(1);self.check(2)
        self.assertEqual(self.run_native(work).status, 'PASS')
        self.tools.set_session.assert_called_once()

    def run_on_page(self, url, *, work=None, account=False):
        observe = self.tools.observe
        if account:
            self.tools.set_session = Mock(return_value={'browser_started': True})

        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            command = self.tools.browser.command
            self.tools.browser.command = lambda *args: url if args == ('get', 'url') else command(*args)
            if account and self.adapter.phase == 'preparation':
                self.adapter._dispatch('browser_session', {'mode': 'authenticated', 'user_id': '71'})
            with patch.object(self.tools, 'observe', side_effect=lambda **kwargs: {**observe(), 'url': url}):
                if self.adapter.phase == 'preparation':
                    if work:
                        work()
                    else:
                        self.ready()
                else:
                    self.check(1)
                    self.check(2)
            return events(directory)

        with patch.object(self.adapter, '_run', side_effect=run):
            return self.adapter.execute(self.case, self.context,
                                        test_data={'board_target': {'board_id': '15'}})

    def test_card_detail_uses_database_board_for_preparation_and_checks(self):
        self.adapter.environment.query = Mock(side_effect=lambda sql: '15' if 'SELECT board_id' in sql else 'true')
        result = self.run_on_page('http://127.0.0.1:1337/cards/71')
        self.assertEqual(result.status, 'PASS')
        self.assertEqual(self.adapter.environment.query.call_count, 3)
        self.assertIn('71', self.adapter.environment.query.call_args.args[0])

    def test_owned_card_can_be_verified_without_binding_its_board(self):
        self.adapter.environment.query = Mock(return_value='true')
        self.assertEqual(self.run_on_page('http://127.0.0.1:1337/cards/71').status, 'PASS')

    def test_missing_card_cannot_confirm_preparation(self):
        self.adapter.environment.query = Mock(return_value='')
        result = self.run_on_page('http://127.0.0.1:1337/cards/71')
        self.assertEqual(result.status, 'FAIL')
        self.assertEqual(self.adapter.preparation['status'], 'FAIL')

    def test_card_query_error_cannot_be_reported_as_pass(self):
        self.adapter.environment.query = Mock(side_effect=IntegrationError('Chat2DB', 'NETWORK_ERROR'))
        result = self.run_on_page('http://127.0.0.1:1337/cards/71')
        self.assertEqual(result.status, 'FAIL')
        self.assertIn('NETWORK_ERROR', result.observation)

    def test_account_profile_page_does_not_require_board_url_or_query(self):
        self.adapter.environment.query = Mock(side_effect=AssertionError('Account pages do not resolve a board'))
        result = self.run_on_page('http://127.0.0.1:1337/settings/profile', account=True)
        self.assertEqual(result.status, 'PASS')
        self.adapter.environment.query.assert_not_called()

    def test_external_account_page_cannot_supply_passing_evidence(self):
        result = self.run_on_page('http://other.invalid/settings/users', account=True)
        self.assertEqual(result.status, 'FAIL')
        self.assertEqual(self.adapter.preparation['status'], 'FAIL')

    def test_external_card_url_does_not_resolve_or_accept_its_id(self):
        self.adapter.environment.query = Mock(side_effect=lambda sql: '15' if 'SELECT board_id' in sql else 'true')
        result = self.run_on_page('http://127.0.0.1:1338/cards/71')
        self.assertEqual(result.status, 'FAIL')
        self.adapter.environment.query.assert_not_called()

    def test_current_app_page_can_confirm_original_preconditions(self):
        result = self.run_on_page('http://127.0.0.1:1337/settings/users')
        self.assertEqual(result.status, 'PASS')
        self.assertEqual(self.adapter.preparation['status'], 'READY')

    def test_secret_tool_returns_only_fill_confirmation(self):
        self.tools.fill_identity_secret = Mock(return_value={'filled': True})
        def work():
            result = self.adapter._dispatch('fill_identity_secret', {'selector': '@password', 'user_id': '71', 'field': 'password'})
            self.assertEqual(result, {'filled': True})
            self.ready()
            self.check(1)
            self.check(2)
        self.assertEqual(self.run_native(work).status, 'PASS')

    def test_final_pass_without_loaded_existing_skill_is_rejected(self):
        with self.assertRaisesRegex(IntegrationError,'SKILL_NOT_LOADED'):
            self.run_native(lambda:(self.ready(),self.check(1),self.check(2)),loaded=False)
        self.assertTrue(self.adapter.stop(self.context))

    def test_loading_only_skill_stub_without_live_core_guide_is_incomplete(self):
        def run(prompt,directory):
            self.ready()
            return events(directory)
        with patch.object(self.adapter,'_run',side_effect=run):
            with self.assertRaisesRegex(IntegrationError,'GUIDE_NOT_LOADED'):
                self.adapter.execute(self.case,self.context)

    def test_final_claim_does_not_replace_missing_checks(self):
        result=self.run_native(lambda:(self.ready(),self.check(1)))
        self.assertEqual(result.status,'FAIL')
        self.assertEqual(result.checks[1]['status'],'FAIL')
        self.assertIn('未返回',result.observation)

    def test_final_json_after_explanation_preserves_failure_and_evidence(self):
        summary = '预期显示 0 张，实际显示 3 张。'
        answer = '两个预期均记录为 FAIL。最终结果：\n\n' + json.dumps({'status': 'FAIL', 'summary': summary})
        result = self.run_native(lambda: (self.ready(), self.check(1, 'FAIL'), self.check(2, 'FAIL')), answer=answer)
        self.assertEqual(result.status, 'FAIL')
        self.assertEqual(result.observation, summary)
        self.assertEqual([check['status'] for check in result.checks], ['FAIL', 'FAIL'])
        self.assertTrue(all(Path(ref).is_file() for check in result.checks for ref in check['evidence_refs']))

    def test_fenced_final_json_still_requires_all_checks(self):
        answer = '```json\n' + json.dumps({'status': 'PASS', 'summary': '两项通过。'}) + '\n```'
        result = self.run_native(lambda: (self.ready(), self.check(1)), answer=answer)
        self.assertEqual(result.status, 'FAIL')
        self.assertEqual(result.checks[1]['status'], 'FAIL')

    def test_multiple_final_objects_are_rejected(self):
        answer = '\n'.join(json.dumps({'status': status, 'summary': '结论'}) for status in ('FAIL', 'PASS'))
        with self.assertRaisesRegex(IntegrationError, 'INVALID_BROWSER_OUTPUT'):
            self.run_native(lambda: (self.ready(), self.check(1), self.check(2)), answer=answer)

    def test_malformed_final_json_preserves_recorded_checks(self):
        answer = '{"status":"PASS","summary":"两项预期通过。"]}'
        result = self.run_native(lambda: (self.check(1), self.check(2)), answer=answer)
        self.assertEqual(result.status, 'PASS')
        self.assertEqual(result.observation, '两项预期通过。')
        self.assertTrue(all(check['evidence_refs'] for check in result.checks))

    def test_repaired_final_json_cannot_replace_missing_checks(self):
        result = self.run_native(lambda: self.check(1),
            answer='```json\n{status: "PASS", summary: "完成",}\n```')
        self.assertEqual(result.status, 'FAIL')
        self.assertFalse(result.checks[1]['confirmed'])

    def test_repaired_final_json_keeps_result_schema_validation(self):
        from tools.opencode_browser import OpenCodeBrowser
        for answer in ('{status:"PASS",}', '{status:"PASS",summary:[],}',
                       '{status:"UNKNOWN",summary:"完成",}'):
            with self.subTest(answer=answer), self.assertRaises(IntegrationError):
                OpenCodeBrowser._parse_final_answer(answer)

    def test_turn_limit_preserves_recorded_evidence_and_marks_missing_checks(self):
        self.adapter.budget = replace(self.adapter.budget, max_turns=2)

        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            if self.adapter.phase == 'preparation':
                self.ready()
                return events(directory)
            self.check(1)
            stdout, stderr, code = events(directory, answer='The browser turn limit was reached.')
            records = [json.loads(line) for line in stdout.splitlines()]
            first_finish = {**records[-1], 'part': {**records[-1]['part'], 'reason': 'tool-calls'}}
            records[2:2] = [first_finish, records[0]]
            return '\n'.join(json.dumps(record) for record in records), stderr, code

        with patch.object(self.adapter, '_run', side_effect=run):
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'FAIL')
        self.assertIn('轮数上限', result.observation)
        self.assertEqual([check['status'] for check in result.checks], ['PASS', 'FAIL'])
        self.assertTrue(result.checks[0]['evidence_refs'])
        self.assertFalse(result.checks[1]['confirmed'])
        saved = json.loads((self.directory / 'browser-checks.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['checks'], list(result.checks))

    def test_unconfirmed_failure_can_be_completed_without_overwriting_confirmed_checks(self):
        def work():
            self.ready();self.check(1,'FAIL',confirmed=False);self.check(1)
            with self.assertRaises(ValueError):self.check(1,'FAIL')
            with self.assertRaises(ValueError):self.check(2,confirmed=False)
            self.check(2)
        self.assertEqual(self.run_native(work).status,'PASS')

    def test_deviation_evidence_cannot_pass_or_be_overwritten(self):
        def work():
            self.ready()
            self.check(1)
            recorded = self.adapter._dispatch('record_check', {
                'expectation_index': 1, 'status': 'PASS', 'basis': 'step_deviation',
                'observed': '勾选了原步骤未要求的仅显示选定日期选项，才得到当天结果。',
            })
            self.assertEqual(recorded['status'], 'FAIL')
            with self.assertRaises(ValueError):
                self.check(1)
            self.check(2)

        result = self.run_native(work)
        self.assertEqual(result.status, 'FAIL')
        self.assertEqual(result.checks[0]['basis'], 'step_deviation')
        self.assertFalse(result.checks[0]['confirmed'])
        self.assertEqual(result.checks[1]['status'], 'PASS')
        self.assertIn('原步骤未要求', result.observation)

    def test_browser_cannot_request_data_in_either_phase(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            with self.assertRaises(ValueError):
                self.adapter._dispatch('prepare_data', {'requirements': 'missing target'})
            if self.adapter.phase == 'preparation':
                self.ready()
            else:
                self.check(1);self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            result = self.adapter.execute(self.case, self.context)
        self.assertEqual(result.status, 'PASS')
        self.assertFalse((self.directory / 'opencode-browser/.opencode/tools/prepare_data.ts').exists())

    def test_initial_board_hint_does_not_restrict_final_page(self):
        def run(prompt, directory):
            self.adapter._dispatch('browser_cli', {'args': ['skills', 'get', 'core']})
            self.assertFalse(any(call[0] == 'open' for call in self.tools.browser.calls))
            if self.adapter.phase == 'preparation':
                self.ready()
            else:
                self.check(1);self.check(2)
            return events(directory)
        with patch.object(self.adapter, '_run', side_effect=run):
            result = self.adapter.execute(self.case, self.context, test_data={'board_target': {'board_id': '15'}})
        self.assertEqual(result.status, 'PASS')

    def test_cli_is_real_argument_forwarding_but_cannot_escape_session_origin_or_files(self):
        def work():
            self.adapter._dispatch('browser_cli',{'args':['snapshot','-i']})
            self.adapter._dispatch('browser_cli',{'args':['click','@e3']})
            self.assertEqual(self.tools.browser.calls[-2:],[('snapshot','-i'),('click','@e3')])
            for args in [['--session','someone-else','close'],['open','http://127.0.0.1:10825'],
                         ['screenshot','C:/outside.png'],['auth','list'],['eval','fetch("/secret")'],
                         ['download','/file'],['close'],['snapshot','--session','other']]:
                with self.subTest(args=args),self.assertRaises(ValueError):
                    self.adapter._dispatch('browser_cli',{'args':args})
            self.ready();self.check(1);self.check(2)
        self.assertEqual(self.run_native(work).status,'PASS')

    def test_browser_commands_cannot_mutate_after_formal_checks_finish(self):
        def prepare():
            with self.assertRaises(ValueError):self.check(1)
            self.ready()
        def work():
            self.check(1);self.check(2)
            # Final evidence remains the captured check, not a model-provided path.
            self.assertTrue((self.directory/'check-1.json').exists())
        self.assertEqual(self.run_native(work, preparation=prepare).status,'PASS')

    def test_worker_stop_failure_prevents_sql_cleanup_permission(self):
        with patch.object(self.adapter,'_run',side_effect=IntegrationError('OpenCode','STOP_NOT_CONFIRMED')):
            with self.assertRaises(IntegrationError):self.adapter.execute(self.case,self.context)
        self.assertFalse(self.adapter.stop(self.context))

    def test_timeout_retains_returned_usage_but_excludes_private_reasoning(self):
        from runtime.metrics import collect_metrics
        def run(prompt,directory):
            error=IntegrationError('OpenCode','TIMEOUT_OR_CANCELLED')
            error.stdout=events(directory)[0]+'\n'+json.dumps({'type':'reasoning','part':{'text':'private thought'}})
            raise error
        with collect_metrics() as tracker:
            with patch.object(self.adapter,'_run',side_effect=run),self.assertRaises(IntegrationError):
                self.adapter.execute(self.case,self.context)
        self.assertEqual(tracker.snapshot()['model_usage']['total_tokens'],120)
        public=json.loads((self.directory/'opencode-browser/events.json').read_text(encoding='utf-8'))
        self.assertNotIn('reasoning',[event['type'] for event in public])

    def test_wait_scripts_and_unapproved_global_options_cannot_reach_cli(self):
        def work():
            for args in [['wait','--fn','(document.body.innerHTML="forged",true)'],['wait','-f','true'],
                         ['snapshot','--init-script','C:/local.js'],['get','url','--session-name','other'],
                         ['click','@e1','--provider','another']]:
                with self.subTest(args=args),self.assertRaises(ValueError):
                    self.adapter._dispatch('browser_cli',{'args':args})
            self.ready();self.check(1);self.check(2)
        self.assertEqual(self.run_native(work).status,'PASS')

    def test_explicit_navigation_cannot_open_another_cases_record(self):
        self.adapter.environment.query = Mock(side_effect=lambda sql: 'false' if 'row_id=99' in sql else 'true')

        def work():
            for args in (['open', '/boards/99'], ['tab', 'new', 'http://127.0.0.1:1337/boards/99']):
                with self.assertRaisesRegex(ValueError, '不属于本用例'):
                    self.adapter._cli(args)
            self.adapter._cli(['open', '/boards/15'])
            self.assertIn(('open', 'http://127.0.0.1:1337/boards/15'), self.tools.browser.calls)
            self.assertFalse(any('/boards/99' in arg for args in self.tools.browser.calls for arg in args))
            self.ready()
            self.check(1)
            self.check(2)

        self.assertEqual(self.run_native(work).status, 'PASS')

    def test_cli_screenshot_cannot_overwrite_confirmed_host_evidence(self):
        def work():
            self.ready();self.check(1)
            image=self.directory/'observation-2.png';before=image.read_bytes()
            original=self.tools.browser.command
            def command(*args):
                if args[0]=='screenshot':Path(args[1]).write_bytes(b'replaced')
                return original(*args)
            self.tools.browser.command=command
            with self.assertRaises(ValueError):
                self.adapter._dispatch('browser_cli',{'args':['screenshot',str(image)]})
            self.assertEqual(image.read_bytes(),before)
            self.check(2)
        self.assertEqual(self.run_native(work).status,'PASS')


class MemoryTools:
    def __init__(self):
        self.headed=False;self.counter=0;self.browser=None
    def start(self,context,config,deadline):
        self.context=context
        self.browser=SimpleNamespace(state={'app':{'baseUrl':'http://127.0.0.1:1337'}},calls=[],started=False)
        self.browser.command=lambda *args:self.browser.calls.append(args) or (
            'http://127.0.0.1:1337/settings/users' if args == ('get', 'url') else 'real CLI output')
    def ensure_browser(self):
        self.browser.started=True
    def status(self):
        return {'browser_started': self.browser.started,
                'browser_initialized': self.browser.started, 'host_login_user_id': None}
    def observe(self,selector=None):
        self.counter+=1
        text=self.context.evidence_dir/f'observation-{self.counter}.txt'
        image=text.with_suffix('.png');text.write_text('current DOM');image.write_bytes(b'png evidence')
        return {'url':'http://127.0.0.1:1337/settings/users','snapshot':'current DOM',
                'evidence_refs':[str(text),str(image)]}
    def close(self,context):
        (context.evidence_dir/'browser-cleanup.json').write_text(json.dumps({
            'run_id':context.run_id,'case_id':context.case_id,'worker_stopped':True,'cleanup_status':'CLEAN'}))
    def stop(self,context):
        return (context.evidence_dir/'browser-cleanup.json').exists()
    def release(self,context):pass


class NativeBridgeTests(unittest.TestCase):
    def test_callback_retains_workflow_metrics_context(self):
        from contextvars import ContextVar
        from urllib.request import Request,urlopen
        from tools.opencode_tool_bridge import OpenCodeToolBridge
        identity=ContextVar('test_scope',default='lost');identity.set('current-case')
        bridge=OpenCodeToolBridge(lambda name,args:identity.get())
        try:
            request=Request(bridge.url,data=json.dumps({'tool':'record_check','args':{}}).encode(),
                            headers={'Authorization':'Bearer '+bridge.token,'Content-Type':'application/json'})
            with urlopen(request,timeout=3) as response:
                result=json.load(response)
            self.assertEqual(result,{'ok':True,'data':'current-case'})
        finally:
            self.assertTrue(bridge.close())
