"""Project canonical State into the existing JSON/HTML report model."""
from schemas import Assessment, BrowserResult, CaseResult, Decision
from contracts.browser import expectation_items


def to_case_result(state, case):
    decision = state['decision'] or {}
    assessment = Assessment(Decision(decision.get('automation', 'UNKNOWN')),
                            Decision(decision.get('needs_data', 'UNKNOWN')),
                            decision.get('reason', ''), '\n'.join(decision.get('data_requirements', [])))
    result = CaseResult(case, state['run']['run_id'], assessment)
    if decision.get('automation') != 'YES':
        result.route = 'PENDING' if decision.get('automation') in {None, 'UNKNOWN'} else 'FAIL'
    elif decision.get('tool_support') != 'SUPPORTED':
        result.route = 'FAIL'
    else:
        result.route = {'YES': 'CHAT2DB', 'NO': 'BROWSER'}.get(decision.get('needs_data'), 'PENDING')
    result.status = state['final_result']['status']
    statuses = [state['cleanup_result'][key] for key in ('sql', 'ui')]
    result.cleanup_status = ('DIRTY' if 'DIRTY' in statuses else 'UNKNOWN' if 'NOT_RUN' in statuses
                             else 'CLEAN' if 'CLEAN' in statuses else 'NOT_REQUIRED')
    result.error = '; '.join(item['message'] for item in state['issues'] if item['stage'] != 'CLEANUP') or None
    result.cleanup_error = '; '.join(item['message'] for item in state['issues'] if item['stage'] == 'CLEANUP') or None
    data = state['data_result']
    if data:
        result.data_plan = {'status': data['status'], 'setupSql': data['setup_sql'],
                            'teardownSql': data['teardown_sql'], 'test_data': data['test_data'],
                            'plan_ref': data['plan_ref'], 'cleanup_ref': data['cleanup_ref']}
    test = state['test_result']
    if test:
        expected = expectation_items(case.expected)
        checks = tuple({'expected': expected[check['expectation_index'] - 1],
                        'passed': check['status'] == 'PASS', 'status': check['status'],
                        'confirmed': check.get('confirmed', True),
                        'observation': check['observed'], 'evidence': check['evidence_refs'],
                        'method': check.get('method', ''), 'basis': check.get('basis', 'original_expected'),
                        'observation_ids': check.get('observation_ids', [])}
                       for check in test['checks'])
        evidence = tuple(dict.fromkeys(ref for check in test['checks'] for ref in check['evidence_refs']))
        result.browser_result = BrowserResult(test['status'], test.get('summary', '逐项结果见 Graph State'), evidence, checks)
    result.metrics = state['run'].get('metrics')
    result.graph_state = state
    return result
