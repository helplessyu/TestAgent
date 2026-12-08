from runtime.debug_trace import debug_exception  # DEBUG_TRACE
import inspect
from dataclasses import asdict

from exceptions import IntegrationError, IntegrationNotConfigured
from contracts.browser import ContractError, validate_checks
from workflow.state import issue


def execute_test(state, services):
    result = {'status': 'FAIL', 'checks': [], 'summary': '测试尚未完成', 'actions_ref': None,
              'cleanup_ref': str(services.store.path('browser-cleanup.json'))}
    try:
        data = (state['data_result'] or {}).get('test_data', {})
        if services.resource_plan is not None:
            data = {**data, 'scheduled_resources': services.resource_plan}
        if services.scope and services.scope.board_target:
            target = services.scope.board_target
            prepared = data.get('board_target', {})
            data = {**data, 'board_target': {**target, **prepared, 'board_id': target['board_id']}}
            if services.scope.sandbox is not None:
                data['sandbox'] = {'target': target,
                    'rules': '本沙箱数据已在后台为当前用例独立创建。删除/修改仅操作本用例数据，缺失前置目标数据则记录前置失败，禁止通过页面补造数据；创建功能必须由页面执行。用例结束按登记主键统一回收。'}
                data['actor'] = {'user_id': target['user_id'], 'protected': False,
                    'is_admin': False, 'project_role': 'project_manager', 'board_role': 'editor',
                    'rules': '默认可用账号为本用例新建的非全站管理员（is_admin=false），已是默认项目的 project_manager 和默认看板的 editor，尚不表示浏览器已登录；可按原始步骤修改或删除，所有业务关联也必须属于本用例。'}
        services.store.write('browser-input.json', {
            'run_id': services.run_id, 'source_hash': state['input']['source_hash'],
            'case': state['input']['case'], 'test_data': data})
        services.register_browser()
        method = services.browser.execute
        kwargs = {'test_data': data} if 'test_data' in inspect.signature(method).parameters else {}
        browser = method(services.case, services.context, **kwargs)
        result['actions_ref'] = services.store.write('browser-result.json', {
            'run_id': services.run_id, 'case_id': services.case.case_id, **asdict(browser)})
        result['status'], result['checks'] = validate_checks(services.case, browser, services.store.directory)
        result['summary'] = browser.observation
        update = {'test_result': result}
        if result['status'] == 'FAIL':
            failed_check = next((check['observed'] for check in result['checks'] if check['status'] == 'FAIL'), '')
            reason = (browser.observation if browser.status == 'FAIL' else failed_check) or failed_check
            result['summary'] = reason[:1200] or '测试未通过，详见阶段记录'
            update['issues'] = issue(state, 'TEST', 'TEST_FAILED', result['summary'])
        return update
    except Exception as error:
        debug_exception("test 节点捕获异常", error, source="workflow/nodes/test.py")  # DEBUG_TRACE
        result['status'] = 'FAIL'
        code = str(error) if isinstance(error, ContractError) else getattr(error, 'code', 'BROWSER_EXECUTION_ERROR')
        detail = str(error) if isinstance(error, (IntegrationError, IntegrationNotConfigured)) else '测试调用未完成（%s；%s）' % (type(error).__name__, code)
        result['summary'] = detail
        return {'test_result': result,
            'issues': issue(state, 'TEST', code, detail)}
