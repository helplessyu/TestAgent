"""Backend data preparation and frozen SQL registration."""
from runtime.debug_trace import debug_exception  # DEBUG_TRACE
from workflow.data_request import build_data_request
from exceptions import IntegrationError, IntegrationNotConfigured, setup_result_uncertain
from schemas import Assessment, Decision
from contracts.browser import ContractError
from contracts.data_plan import plan_hash, sql_pair
from workflow.state import issue


def prepare_data(state, services, *, board_id=None, prepared=None):
    result = {'status': 'FAIL', 'summary': '数据准备未完成', 'setup_sql': None,
              'teardown_sql': None, 'plan_ref': None, 'test_data': {},
              'cleanup_ref': str(services.store.path('run-record.json'))}
    try:
        decision = state['decision']
        if prepared is None:
            assessment = Assessment(Decision.YES, Decision.YES, decision['reason'],
                                    '\n'.join(decision['data_requirements']))
            request = build_data_request(services.case, assessment, services.context)
            if services.scope and services.scope.sandbox is not None:
                request += ('\n【用例沙箱】默认本地账号（is_admin=false，已是默认项目的 project_manager 和默认看板的 editor）、'
                            '项目、默认看板、基础列表及卡片均已在后台为本用例新建。'
                            '修改或删除仅针对本用例数据；其他缺失的前置目标数据继续用本用例 UUID 在后台创建。'
                            '创建功能本身必须留给页面执行，不能后台预先创建被测新实体来替代原步骤。'
                            '不得复用上条用例的残留数据，不得操作既有业务数据。')
            bound_board = services.scope.board_target if services.scope else None
            if bound_board is not None:
                if board_id is not None and board_id != bound_board['board_id']:
                    raise ContractError('BOARD_TARGET_MISMATCH')
                board_id = bound_board['board_id']
            target = {'board_id': board_id} if board_id is not None else {}
            fixture = bound_board.get('case_fixture') if bound_board is not None else None
            if fixture and fixture['case_id'] == services.case.case_id:
                target['list_id'] = bound_board['list_id']
            prepared = services.data_agent.prepare(request, services.context, **target)
        services.prepared = prepared
        plan = services.data_agent.describe(services.prepared)
        result['setup_sql'], result['teardown_sql'] = plan.get('setupSql'), plan.get('teardownSql')
        frozen = {'run_id': services.run_id, 'source_hash': state['input']['source_hash'],
                  'case_id': services.case.case_id, **sql_pair(plan)}
        result['plan_ref'] = services.store.write('data-plan.json', {**frozen, 'plan_hash': plan_hash(frozen)})
        services.frozen_pair = sql_pair(plan)
        if plan.get('status') == 'FAIL' or getattr(services.data_agent, 'preparation_only', False):
            result['summary'] = plan.get('reason', '当前数据适配器只生成方案，未创建数据')
            return {'data_result': result, 'issues': issue(state, 'DATA', 'DATA_NOT_READY', result['summary'])}
        if not all(isinstance(result[key], str) and result[key].strip() for key in ('setup_sql', 'teardown_sql')):
            raise ContractError('SQL_PAIR_REQUIRED')
        if sql_pair(services.data_agent.describe(services.prepared)) != services.frozen_pair:
            raise ContractError('FROZEN_PLAN_CHANGED')
        services.register_setup(frozen)
        services.data_agent.setup(services.prepared, services.context)
        executed = services.data_agent.describe(services.prepared)
        if sql_pair(executed) != services.frozen_pair:
            raise ContractError('FROZEN_PLAN_CHANGED')
        execution = executed.get('execution', {})
        count = execution.get('after_setup', {}).get('ownedRows')
        expected = plan.get('expectedSetupRows')
        if execution.get('setup_status') != 'PASS' or (expected is not None and (
                type(expected) is not int or type(count) is not int or count != expected)):
            raise ContractError('SETUP_NOT_VERIFIED')
        result.update(status='READY', summary='已实际创建并核对本轮测试数据',
                      test_data={'created_row_count': count, 'run_id': services.run_id})
        describe_data = getattr(services.data_agent, 'test_data', None)
        if callable(describe_data):
            result['test_data'] = describe_data(services.prepared)
        return {'data_result': result}
    except Exception as error:
        debug_exception("data 节点捕获异常", error, source="workflow/data_lifecycle.py")  # DEBUG_TRACE
        if isinstance(error, IntegrationNotConfigured) and not services.setup_attempted:
            code = getattr(error, 'code', 'DATA_NOT_CONFIGURED')
        elif services.setup_attempted and setup_result_uncertain(error):
            code = 'SETUP_RESULT_UNCERTAIN'
        else:
            code = (error.code if isinstance(error, IntegrationError) else
                    str(error) if isinstance(error, ContractError) else 'DATA_EXECUTION_ERROR')
        detail = str(error) if isinstance(error, (IntegrationError, IntegrationNotConfigured, ContractError)) else type(error).__name__
        result.update(status='FAIL', summary=(
            '数据写入结果未确认，需核对并清理（%s）' if code == 'SETUP_RESULT_UNCERTAIN'
            else '数据准备未成功（%s）') % detail)
        return {'data_result': result, 'issues': issue(state, 'DATA', code, result['summary'])}
