"""Run all documents in dedicated account slots; record DIRTY without stopping independent work."""

import os
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait
from dataclasses import replace
from functools import partial
from uuid import uuid4

from config import _settings
from exceptions import IntegrationError, IntegrationNotConfigured
from parsers.markdown_parser import read_scenario
from runtime.assembly import build_pipeline
from runtime.document_run import document_results
from runtime.case_checkpoint import CaseCheckpoint, start_batch_checkpoint
from runtime.metrics import timestamp
from runtime.worker_accounts import load_worker_accounts, verify_worker_accounts
from tools.data_control import signing_secret
from tools.direct_environment import DirectEnvironment


SAFE_CLEANUP = {'CLEAN', 'NOT_REQUIRED'}


def execute_document(prefix, *, options, state, chat2db_config, batch_id, signing_key, limit):
    started_at = timestamp()
    try:
        document = read_scenario(prefix.path, prefix=prefix)
    except (OSError, ValueError) as error:
        return None, [], {'status': 'FAIL', 'cleanup_status': 'NOT_REQUIRED', 'reason': str(error)}
    if limit is not None:
        document = replace(document, cases=document.cases[:limit])
    environment = DirectEnvironment(runtime_state=state, chat2db_config=chat2db_config,
                                    batch_id=batch_id, signing_key=signing_key)
    pipeline = build_pipeline(options, environment=environment)
    results = []
    scope = pipeline.document_scope(document, options.evidence_dir())
    try:
        with CaseCheckpoint(document, options) as checkpoint:
            if checkpoint.finished:
                results.extend(document_results(pipeline, document, options, scope, checkpoint))
            else:
                checkpoint.bind_scope(scope, environment)
                with scope:
                    for result in document_results(pipeline, document, options, scope, checkpoint):
                        results.append(result)
                        print(f'结果：{result.case.case_id} {result.status}；清理：{result.cleanup_status}', flush=True)
    except Exception as error:
        scope.record.update(status='FAIL', reason='文档执行异常（%s）；' % type(error).__name__ + scope.record['reason'])
    if environment.resources.lease_run is not None:
        scope.record.update(status='FAIL', cleanup_status='DIRTY',
                            reason='文档或用例的数据归属未确认结束。' + scope.record['reason'])
    scope.record.update(worker_pid=os.getpid(), worker_account=state['app']['username'],
                        project_ids=[target['project_id'] for target in scope.record.get('case_sandboxes', {}).values()],
                        started_at=started_at, ended_at=timestamp())
    return document, results, scope.record


def _run_documents(source, options, executor, execute, report, batch, accounts):
    running, finished = {}, []
    remaining = options.limit
    dirty = False
    paths = iter(enumerate(source.paths()))

    def collect(*, block=True):
        nonlocal remaining, dirty
        done = (wait(running, return_when=FIRST_COMPLETED).done if block else
                [future for future in running if future.done()])
        for future in done:
            index, prefix, account = running.pop(future)
            try:
                document, results, scope = future.result()
            except Exception as error:
                document, results = None, []
                scope = {'status': 'FAIL', 'cleanup_status': 'DIRTY',
                         'reason': '文档子进程异常（%s）' % type(error).__name__}
            scope['worker_account'] = account.record()
            scope['execution_mode'] = 'parallel'
            finished.append((index, prefix, document, results, scope))
            if remaining is not None and document is not None:
                remaining -= len(document.cases)
            dirty = dirty or scope.get('cleanup_status') not in SAFE_CLEANUP

    try:
        for index, path in paths:
            collect(block=False)
            if remaining == 0:
                break
            prefix = source.read_prefix(path)
            if prefix is None:
                continue
            if prefix.resources is not None:
                report.data['input_errors'].append({'source': str(path),
                    'error': 'e2e-resources 调度声明已停用，请使用账号池配置'})
                continue
            capacity = 1 if remaining is not None else len(accounts)
            while running and len(running) >= capacity:
                collect()
            used = {account.state['worker']['user_id'] for _, _, account in running.values()}
            account = next(account for account in accounts if account.state['worker']['user_id'] not in used)
            state = {**account.state, 'worker': dict(account.state['worker'])}
            try:
                future = executor.submit(execute, prefix, state=state, limit=remaining)
            except (RuntimeError, OSError):
                batch['not_started'].append({'source': str(path.resolve())})
                batch['not_started'].extend({'source': str(item.resolve())} for _, item in paths)
                dirty = True
                break
            running[future] = index, prefix, account
            if remaining is not None:
                collect()
    finally:
        while running:
            collect()
        for _, prefix, document, results, scope in sorted(finished, key=lambda item: item[0]):
            if document is None:
                report.data['input_errors'].append({'source': str(prefix.path), 'error': scope['reason'], **scope})
                continue
            report.start_document(document)
            report.finish_document(scope)
            for result in results:
                report.add_result(result)
            batch['not_started'].extend({'source': document.source_path, 'case_id': case.case_id}
                                        for case in document.cases[len(results):])
        report.checkpoint(options.output)
    return dirty


def run_parallel(source, options, report):
    environment = DirectEnvironment(options.runtime)
    resources = environment.resources
    batch_id, batch = str(uuid4()), None
    try:
        signing_key = _settings().get('DATA_CONTROL_SIGNING_KEY')
        if not signing_key:
            raise IntegrationNotConfigured('并行运行需要设置 DATA_CONTROL_SIGNING_KEY')
        signing_secret(signing_key)
        state = environment.ensure()
        accounts = load_worker_accounts(options.worker_accounts, state, options.workers)
        resources.verify_parallel_target(signing_key)
        verify_worker_accounts(accounts, environment)
        chat2db_config = environment.connect().config
        execute = partial(execute_document, options=options, chat2db_config=chat2db_config,
                          batch_id=batch_id, signing_key=signing_key)
        workers = 1 if options.limit is not None else options.workers
        with ProcessPoolExecutor(max_workers=workers) as executor:
            start_batch_checkpoint(options, batch_id, environment)
            resources.reserve_batch(batch_id)
            batch = {'id': batch_id, 'workers': workers, 'status': 'ACTIVE', 'not_started': [],
                     'accounts': [account.record() for account in accounts]}
            report.data['parallel_batch'] = batch
            resources.parallel_batch(batch_id, start=True)
            dirty = _run_documents(source, options, executor, execute, report, batch, accounts)
        resources.release_batch(batch_id, dirty=dirty)
        batch['status'] = 'DIRTY' if dirty else 'CLEAN'
    except (Exception, KeyboardInterrupt) as error:
        reason = (str(error) if isinstance(error, (IntegrationError, IntegrationNotConfigured, OSError, ValueError))
                  else type(error).__name__)
        if batch is None:
            report.data['input_errors'].append({'source': str(options.source), 'error': reason})
            print('并行预检失败。' + reason, flush=True)
            return
        report.data['halted'] = True
        batch.update(status='DIRTY', error=reason, lock=str(resources.lock))
        print('并行批次已暂停并保留应用锁。' + reason, flush=True)
