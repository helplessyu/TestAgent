"""Derive the final workflow outcome from test, issues and cleanup."""

def final_result(state):
    cleanup, test = state['cleanup_result'], state['test_result']
    if state['issues']:
        return {'status': 'FAIL', 'summary': state['issues'][0]['message']}
    if any(cleanup[key] not in {'CLEAN', 'NOT_REQUIRED'} for key in ('sql', 'ui')):
        return {'status': 'FAIL', 'summary': '收尾未完成，详见清理记录'}
    if test and test['status'] == 'PASS' and test['checks'] and all(
            check['status'] == 'PASS' for check in test['checks']):
        return {'status': 'PASS', 'summary': '原文预期全部通过，收尾检查完成'}
    if test and test['summary']:
        return {'status': 'FAIL', 'summary': test['summary']}
    return {'status': 'FAIL', 'summary': '流程没有形成合法的测试结束结果'}
