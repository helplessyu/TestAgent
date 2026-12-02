"""Case iteration shared by sequential and parallel document execution."""


def document_results(pipeline, document, options, scope, checkpoint=None):
    if checkpoint is not None:
        for result in checkpoint.restored():
            if result.status == 'FAIL':
                scope.record.update(status='FAIL', reason='已结束的用例包含失败结果，继续后续用例')
            if result.cleanup_status not in {'CLEAN', 'NOT_REQUIRED'}:
                scope.record['cleanup_status'] = 'DIRTY'
            yield result
    start = len(checkpoint.completed) if checkpoint is not None else 0
    for case in document.cases[start:]:
        if scope.halted:
            break
        print('执行用例：{} {}'.format(case.case_id, case.name), flush=True)
        directory = options.evidence_dir()
        kwargs = {'run_id': checkpoint.begin(case, scope, directory)} if checkpoint is not None else {}
        result = pipeline.run_case(case, directory, document=document, scope=scope, **kwargs)
        isolated = bool(scope.lease_id) and any(
            item['case_id'] == case.case_id and item['run_id'] != scope.lease_id
            for item in scope.record.get('quarantined_runs', []))
        if result.status == 'FAIL' and scope.record.get('status') != 'FAIL':
            scope.record.update(status='FAIL', reason='用例失败已记录，继续后续用例')
        if result.cleanup_status not in {'CLEAN', 'NOT_REQUIRED'} and not isolated:
            scope.fail('用例清理及归属隔离未确认，无法安全启动下一条用例')
            yield result
            break
        if checkpoint is not None and not checkpoint.commit(result, isolated=isolated):
            raise RuntimeError('用例没有形成可提交的结束结果')
        yield result
