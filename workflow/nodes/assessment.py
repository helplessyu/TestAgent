from runtime.debug_trace import debug_exception  # DEBUG_TRACE
from exceptions import IntegrationNotConfigured
from workflow.state import issue


def assess(state, services):
    try:
        answer = services.assessor.assess(services.case)
        automation = getattr(answer, 'automation', None)
        needs = getattr(answer, 'needs_db_data', None)
        automation = getattr(automation, 'value', automation)
        needs = getattr(needs, 'value', needs)
        if automation not in {'YES', 'NO', 'UNKNOWN'} or needs not in {'YES', 'NO', 'UNKNOWN'}:
            return {'issues': issue(state, 'ASSESS', 'INCOMPLETE_DECISION', '判断字段缺失或不合法')}
        reason = getattr(answer, 'reason', '')
        requirements = getattr(answer, 'data_requirements', '')
        if not isinstance(reason, str) or not isinstance(requirements, str):
            return {'issues': issue(state, 'ASSESS', 'INCOMPLETE_DECISION', '判断说明格式不合法')}
        decision = {'automation': automation, 'needs_data': needs, 'reason': reason,
                    'data_requirements': [requirements] if requirements.strip() else [],
                    'tool_support': 'UNKNOWN', 'tool_support_reason': '尚未检查'}
        update = {'decision': decision}
        if automation != 'YES':
            update['issues'] = issue(state, 'ASSESS', 'AUTOMATION_UNAVAILABLE', reason or '尚不能确认可自动化')
        return update
    except IntegrationNotConfigured as error:
        debug_exception("assessment 节点捕获异常", error, source="workflow/nodes/assessment.py")  # DEBUG_TRACE
        return {'issues': issue(state, 'ASSESS', 'MODEL_NOT_CONFIGURED', str(error))}
    except Exception as error:
        debug_exception("assessment 节点捕获异常", error, source="workflow/nodes/assessment.py")  # DEBUG_TRACE
        return {'issues': issue(state, 'ASSESS', 'ASSESSMENT_ERROR',
                                '场景判断调用失败（%s）' % type(error).__name__)}


def check_capability(state, services):
    decision = dict(state['decision'])
    try:
        check = getattr(services.browser, 'supports', None)
        supported = callable(check) and check(services.case) is True
        decision['tool_support'] = 'SUPPORTED' if supported else 'UNSUPPORTED'
        decision['tool_support_reason'] = '所选测试后端可用' if supported else '所选测试后端不可用或用例缺少操作步骤/预期'
        update = {'decision': decision}
        if not supported:
            update['issues'] = issue(state, 'CAPABILITY', 'UNSUPPORTED_CASE', decision['tool_support_reason'])
        elif decision['needs_data'] == 'UNKNOWN':
            update['issues'] = issue(state, 'ASSESS', 'DATA_NEED_UNKNOWN', '无法确认是否需要造数')
        return update
    except IntegrationNotConfigured as error:
        decision.update(tool_support='UNSUPPORTED', tool_support_reason=str(error))
        return {'decision': decision, 'issues': issue(state, 'CAPABILITY', 'TEST_BACKEND_NOT_CONFIGURED', str(error))}
    except Exception as error:
        debug_exception("assessment 节点捕获异常", error, source="workflow/nodes/assessment.py")  # DEBUG_TRACE
        return {'decision': decision, 'issues': issue(state, 'CAPABILITY', 'CAPABILITY_ERROR',
                                                      '工具能力检查失败（%s）' % type(error).__name__)}
