from runtime.debug_trace import debug_exception  # DEBUG_TRACE


def cleanup(state, services):
    result = {'sql': 'NOT_REQUIRED' if not services.setup_attempted else 'DIRTY',
              'ui': 'NOT_REQUIRED' if not services.browser_attempted else 'DIRTY', 'details_ref': None}
    issues = list(state['issues'])

    def fail(code, message):
        issues.append({'stage': 'CLEANUP', 'code': code, 'message': message})

    try:
        stopped = services.browser_stopped()
    except Exception as error:
        debug_exception("cleanup 节点捕获异常", error, source="workflow/nodes/cleanup.py")  # DEBUG_TRACE
        stopped = False
    if not stopped:
        result['ui'] = 'DIRTY'
        fail('WORKER_NOT_STOPPED', '无法确认测试任务停止，保留待恢复资源，未执行可能冲突的清理')
    else:
        if services.browser_attempted:
            try:
                result['ui'] = services.ui_cleanup()
                if result['ui'] == 'DIRTY':
                    fail('BROWSER_NOT_CLOSED', '浏览器或网络代理未确认停止')
            except Exception as error:
                debug_exception("cleanup 节点捕获异常", error, source="workflow/nodes/cleanup.py")  # DEBUG_TRACE
                fail('UI_CLEANUP_ERROR', '无法核对浏览器停止结果')
        if services.setup_attempted and result['ui'] == 'DIRTY':
            fail('SQL_CLEANUP_DEFERRED', '浏览器停止未完成，保留已校验 SQL，暂缓销毁造数')
        elif services.setup_attempted:
            try:
                services.data_agent.teardown(services.prepared, services.context)
                if services.data_agent.verify_cleanup(services.prepared, services.context) is not True:
                    raise RuntimeError('Cleanup verification failed')
                result['sql'] = 'CLEAN'
            except Exception as error:
                debug_exception("cleanup 节点捕获异常", error, source="workflow/nodes/cleanup.py")  # DEBUG_TRACE
                fail('SQL_CLEANUP_FAILED', '本轮 SQL 数据清理或残留检查失败')
    if stopped and all(result[key] in {'CLEAN', 'NOT_REQUIRED'} for key in ('sql', 'ui')):
        release = getattr(services.browser, 'release', None)
        if callable(release) and services.context is not None:
            try:
                release(services.context)
            except Exception as error:
                debug_exception("cleanup 节点捕获异常", error, source="workflow/nodes/cleanup.py")  # DEBUG_TRACE
                result['ui'] = 'DIRTY'
                fail('ENVIRONMENT_RELEASE_FAILED', '应用运行锁未释放')
    try:
        result['details_ref'] = services.store.write('cleanup.json', {
            'run_id': services.run_id, 'case_id': services.record['case_id'],
            'worker_stopped': stopped, **result})
        services.record['cleanup'] = result
        services.persist()
    except Exception as error:
        debug_exception("cleanup 节点捕获异常", error, source="workflow/nodes/cleanup.py")  # DEBUG_TRACE
        fail('CLEANUP_RECORD_FAILED', '无法保存清理执行记录')
    services.cleaned = True
    return {'cleanup_result': result, 'issues': issues}
