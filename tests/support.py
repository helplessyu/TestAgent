"""In-memory case execution fixtures used by sandbox and cleanup tests."""
import json
from parsers.markdown_parser import read_scenario
from schemas import Assessment, BrowserResult, Decision, PreparedData


def make_document(root):
    path=root/'scenario.md'
    path.write_text('# Shared\n功能点编码: shared\n## 前置条件\n存在基础用户\n## 用例列表\n'
                    '### First\n步骤:\n1. 查询额外用户\n预期:\n1. 可见\n'
                    '### Second\n步骤:\n1. 查询基础用户\n预期:\n1. 可见\n',encoding='utf-8')
    return read_scenario(path)


class Assessor:
    def assess(self, case):
        if case.case_id.endswith('#1'):
            return Assessment(Decision.YES, Decision.YES, 'test', 'supplement')
        return Assessment(Decision.YES, Decision.NO, 'test', '')


class MemoryData:
    preparation_only=False
    def __init__(self):self.rows={};self.prepared=[];self.plans={};self.requests=[]
    def prepare(self,request,context):
        self.requests.append(request)
        ref=PreparedData(context.run_id);self.prepared.append(ref)
        self.plans[ref.reference]={'status':'READY','reason':'test','setupSql':'insert','teardownSql':'delete','expectedSetupRows':1}
        return ref
    def describe(self,ref):return self.plans[ref.reference]
    def setup(self,ref,context):
        self.rows[context.run_id]='base'
        self.plans[ref.reference]['execution']={'setup_status':'PASS','after_setup':{'ownedRows':1}}
    def teardown(self,ref,context):self.rows.pop(context.run_id,None)
    def verify_cleanup(self,ref,context):return context.run_id not in self.rows
    def test_data(self,ref):return {'resources':{'name':'base'},'ownership_marker':ref.reference,'created_row_count':1}


class MemoryBrowser:
    def __init__(self,data,stopped=True):
        self.data=data;self.stopped=stopped
    def supports(self,case):return True
    def execute(self,case,context,test_data=None):
        path=context.evidence_dir/'evidence.txt';path.write_text('visible',encoding='utf-8')
        (context.evidence_dir/'browser-cleanup.json').write_text(json.dumps({'run_id':context.run_id,'case_id':case.case_id,'cleanup_status':'CLEAN'}),encoding='utf-8')
        status='PASS'
        return BrowserResult(status,'observed',(str(path),),({'expectation_index':1,'status':status,'observed':'visible','evidence_refs':[str(path)]},))
    def stop(self,context):return self.stopped
    def release(self,context):pass

