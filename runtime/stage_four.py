"""Replaceable stage④ wrapper around the existing browser executor."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict
from threading import Event, Lock, Thread
from time import monotonic, perf_counter, sleep
from uuid import uuid4

from contracts.browser import lease_unit, validate_checks
from contracts.data_plan import plan_hash
from runtime.execution_report import ExecutionReport, error_code
from runtime.resource_client import ResourceAPIError
from runtime.resource_locks import ResourceOccupancy, member_claims, module_resources, tag_resources
from runtime.state_store import write_json
from schemas import RunContext, ScenarioCase
from workflow.resource_analysis import parallel_batches, recommend_order


def dispatch_plan(public):
    # Group by the published API pair. Batch and wave numbers are local scheduling hints.
    plan = {'documents': [], 'groups': {}}
    for scenario in public['documents']:
        identity = scenario['document_id']
        grouped, unit = lease_unit(scenario)
        cases = tuple(ScenarioCase(scenario_id=scenario['scenario_id'], **case) for case in scenario['cases'])
        case_ids = [case.case_id for case in cases]
        if not cases or len(set(case_ids)) != len(cases):
            raise ValueError('S′ 缺少用例或用例重复')
        item = dict(document_id=identity, platform=scenario['platform'], scenario_id=scenario['scenario_id'],
                    title=scenario['title'], cases=cases, case_ids=case_ids, status='PLANNED',
                    scenario_digest=plan_hash(scenario), requires_setup='auxiliary_api' in scenario,
                    resources=module_resources(scenario.get('dependency_modules', ())))
        if grouped:
            item['group_id'] = unit
            plan['groups'].setdefault(unit, {'members': []})['members'].append(identity)
        plan['documents'].append(item)
    recommend_order(plan)
    plan['batches'] = parallel_batches(plan['documents'])
    return plan


def case_test_data(lease, case_id):
    targets = lease.get('target_conditions', [])
    owners = dict(lease.get('case_data_owners', {}))
    owners.update({t['key']: t['case_ids'] for t in targets if t['scope'] == 'ROW'})
    data = {key: ref for key, ref in lease.get('test_data', {}).items()
            if key not in owners or case_id in owners[key]}
    if targets:
        data['allocated_targets'] = [t for t in targets if t['scope'] != 'ROW' or case_id in t['case_ids']]
    return data


def _execute(job, client, browser_factory, directory):
    item = job['item']
    group = job.get('group')
    log = job['log']
    identity = item['document_id']
    result = {'document_id': item['document_id'], 'request_id': job['request_id'], 'status': 'FAIL',
              'cleanup_status': 'NOT_REQUIRED', 'cases': []}
    if not job.get('requested'):
        log.event('RESOURCE_REQUESTED', document_id=identity, group_id=item.get('group_id'),
                  request_id=job['request_id'])
        job['requested'] = True
    requested_at = perf_counter()
    try:
        lease = group.setup(item['document_id']) if group else client.setup(item['document_id'], job['request_id'])
    except ResourceAPIError as error:
        if error.status == 409 and error.payload.get('error') == 'RESOURCE_BUSY':
            return None
        if error.payload.get('lease_id'):
            result['lease_id'] = error.payload['lease_id']
        cleanup = ('CLEAN' if error.payload.get('error') == 'SETUP_ROLLED_BACK' else
                   'DIRTY' if error.status >= 500 or result.get('lease_id') else 'NOT_REQUIRED')
        if error.payload.get('cleanup_details'):
            result['cleanup_details'] = error.payload['cleanup_details']
        return {**result, 'cleanup_status': cleanup, 'error': str(error)}
    if lease.get('status') != 'ACTIVE':
        return {**result, 'error': 'SETUP_NOT_ACTIVE',
                'cleanup_status': 'CLEAN' if lease.get('status') == 'CLEAN' else 'DIRTY'}
    browser, stopped = None, True
    result['lease_id'] = lease['lease_id']
    log.event('LEASE_ACTIVE', document_id=identity, lease_id=lease['lease_id'],
              registered_rows=lease.get('registered_rows'), duration=perf_counter() - requested_at)
    try:
        write_json({**result, 'status': 'ACTIVE'}, directory / 'lease.json')
        if group:
            group.check_dispatch()
        browser = browser_factory(lease, item, directory)
        for index, case in enumerate(item['cases']):
            if group:
                group.check_dispatch()
            context = RunContext(lease['lease_id'], case.case_id, directory / str(index + 1), lease.get('source_hash'),
                                 group_member=group is not None)
            entry = {'case_id': case.case_id, 'name': case.name, 'status': 'FAIL',
                     'preconditions': case.preconditions, 'steps': case.steps, 'expected': case.expected}
            fields = {'document_id': identity, 'case_id': case.case_id}
            started = perf_counter()
            launched = False
            log.event('CASE_STARTED', **fields)
            try:
                if case.blocked_reason:
                    raise ValueError(case.blocked_reason)
                if not browser.supports(case):
                    raise ValueError('BROWSER_UNSUPPORTED')
                if group:
                    group.check_dispatch()
                launched = True
                stopped = False
                outcome = browser.execute(case, context, test_data=case_test_data(lease, case.case_id))
                status, checks = validate_checks(case, outcome, context.evidence_dir)
                entry.update(status=status, browser_result=asdict(outcome), checks=checks)
            except Exception as error:
                entry['error'] = str(error)
            finally:
                if not stopped:
                    try:
                        stopped = browser.stop(context) is True
                    except Exception:
                        stopped = False
                    if group and not stopped:
                        group.stop_failed.set()
                    if not stopped:
                        log.event('BROWSER_STOP_FAILED', **fields)
            result['cases'].append(entry)
            log.event('CASE_FINISHED', **fields, status=entry['status'], reason=error_code(entry.get('error')),
                      duration=perf_counter() - started, browser_stopped=stopped if launched else None)
            write_json(entry, context.evidence_dir / 'case-result.json')
            if not stopped:
                raise RuntimeError('BROWSER_STOP_NOT_CONFIRMED')
        result['status'] = 'PASS' if all(case['status'] == 'PASS' for case in result['cases']) else 'FAIL'
    except Exception as error:
        result.update(status='FAIL', error=str(error))
    finally:
        if group:
            result.update(group_lease_id=group.lease['lease_id'], cleanup_status='PENDING')
            group.finished()
        elif stopped:
            result.update(_cleanup(client, identity, lease['lease_id'], log))
        else:
            result.update(status='FAIL', cleanup_status='DIRTY')
    return result


def _cleanup(client, identity, lease_id, log, *, group=False, stopped=True):
    fields = {'group_id' if group else 'document_id': identity, 'lease_id': lease_id}
    started = perf_counter()
    log.event('CLEANUP_REQUESTED', **fields, browser_stopped=stopped)
    try:
        kwargs = {'group': True} if group else {}
        cleanup = client.teardown(identity, lease_id, browser_stopped=stopped, **kwargs)
        if not stopped or cleanup.get('status') != 'CLEAN':
            raise RuntimeError('CLEANUP_UNCONFIRMED')
        log.event('CLEANUP_RESULT', **fields, status='CLEAN', duration=perf_counter() - started)
        return {'cleanup_status': 'CLEAN'}
    except Exception as error:
        failure = dict(status='FAIL', cleanup_status='DIRTY', cleanup_error=str(error))
        if isinstance(error, ResourceAPIError) and error.payload.get('cleanup_details'):
            failure['cleanup_details'] = error.payload['cleanup_details']
        log.event('CLEANUP_RESULT', **fields, status='DIRTY', reason=error_code(str(error)),
                  duration=perf_counter() - started)
        return failure


class GroupExecution:
    def __init__(self, identity, members, client, log):
        self.identity, self.members, self.client = identity, set(members), client
        self.log = log
        self.request_id = str(uuid4())
        self.mutex, self.done, self.lost = Lock(), Event(), Event()
        self.stop_failed = Event()
        self.lease, self.error, self.thread, self.cleanup = None, None, None, None
        self.remaining = len(self.members)
        self.active = ResourceOccupancy()

    def setup(self, document_id):
        with self.mutex:
            if self.error:
                raise self.error
            if self.lease is None:
                started = perf_counter()
                try:
                    lease = self.client.setup(self.identity, self.request_id, group=True)
                    if (lease.get('status') != 'ACTIVE' or lease.get('group_id') != self.identity
                            or not isinstance(lease.get('lease_id'), str) or not isinstance(lease.get('members'), dict)
                            or lease['members'].keys() != self.members
                            or any(not isinstance(item, dict) or item.get('document_id') != key
                                   or item.get('status') != 'ACTIVE' or not isinstance(item.get('lease_id'), str)
                                   or item['lease_id'] == lease['lease_id'] for key, item in lease['members'].items())
                            or len({item['lease_id'] for item in lease['members'].values()}) != len(self.members)):
                        raise ResourceAPIError(503, {'error': 'GROUP_SETUP_UNCONFIRMED'})
                except ResourceAPIError as error:
                    if error.payload.get('error') != 'RESOURCE_BUSY':
                        self.error = error
                    raise
                self.lease = lease
                self.log.event('GROUP_ACTIVE', group_id=self.identity, lease_id=lease['lease_id'],
                               registered_rows=lease.get('registered_rows'), duration=perf_counter() - started)
                self.thread = Thread(target=self._heartbeat, daemon=True)
                self.thread.start()
            return self.lease['members'][document_id]

    def _heartbeat(self):
        while not self.done.wait(15):
            try:
                for attempt in range(3):
                    try:
                        reply = self.client.heartbeat(self.identity, self.lease['lease_id'])
                        break
                    except (ResourceAPIError, ConnectionError, TimeoutError) as error:
                        if isinstance(error, ResourceAPIError) and not (
                                error.status in (502, 504) or
                                error.payload.get('error') == 'RESOURCE_RESPONSE_UNCONFIRMED'):
                            raise
                        if attempt == 2:
                            raise
                        if self.done.wait(0.5 * (attempt + 1)):
                            return
                if (reply.get('status') != 'ACTIVE' or reply.get('group_id') != self.identity
                        or reply.get('lease_id') != self.lease['lease_id']):
                    raise RuntimeError('GROUP_HEARTBEAT_UNCONFIRMED')
                self.log.event('HEARTBEAT', group_id=self.identity, lease_id=self.lease['lease_id'])
            except Exception:
                self.lost.set()
                self.log.event('HEARTBEAT_FAILED', group_id=self.identity, lease_id=self.lease['lease_id'])
                return

    def check_dispatch(self):
        if self.stop_failed.is_set():
            raise RuntimeError('GROUP_BROWSER_STOP_NOT_CONFIRMED')
        if self.lost.is_set():
            raise RuntimeError('GROUP_HEARTBEAT_UNCONFIRMED')

    def finished(self):
        with self.mutex:
            self.remaining -= 1
            last = self.remaining == 0
        if last:
            self.done.set()
            self.thread.join()
            self.cleanup = _cleanup(self.client, self.identity, self.lease['lease_id'], self.log,
                                    group=True, stopped=not self.stop_failed.is_set())
            if self.lost.is_set():
                self.cleanup.update(status='FAIL', error='GROUP_HEARTBEAT_UNCONFIRMED')


def execute_documents(plan, client, browser_factory, directory, *, workers=1, report_path=None, service_dir=None):
    directory.mkdir(parents=True, exist_ok=True)
    report = {'mode': 'STAGE_FOUR', 'documents': []}
    log = ExecutionReport(plan, directory, report_path or directory / 'execution.md', workers, service_dir)
    log.event('RUN_STARTED')
    log.save(report, 'RUNNING')
    try:
        _dispatch_documents(plan, client, browser_factory, directory, workers, report, log)
    except BaseException as error:
        log.event('RUN_INTERRUPTED', reason=type(error).__name__)
        log.save(report, 'INTERRUPTED', strict=False)
        raise
    log.event('RUN_FINISHED')
    write_json(report, directory / 'execution.json')
    log.save(report, 'FINISHED')
    return report


def _dispatch_documents(plan, client, browser_factory, directory, workers, report, log):
    def record(result):
        write_json(result, directory / result['document_id'] / 'lease.json')
        report['documents'].append(result)
        log.event('DOCUMENT_RESULT', document_id=result['document_id'], status=result['status'],
                  reason=error_code(result.get('error') or result.get('cleanup_error')))

    items = {item['document_id']: item for item in plan['documents']}
    if (workers < 1
            or len(items) != len(plan['documents']) or len(plan['recommended_order']) != len(items)
            or set(plan['recommended_order']) != set(items)):
        raise ValueError('无效的派发配置或执行顺序')
    assigned = {}
    for identity, group in plan.get('groups', {}).items():
        members = group['members']
        if (len(members) < 2 or len(set(members)) != len(members)
                or any(member in assigned or member not in items or items[member].get('group_id') != identity
                       for member in members)):
            raise ValueError('无效的组级派发配置')
        execution = GroupExecution(identity, members, client, log)
        assigned.update({member: execution for member in members})
    if any('group_id' in item and identity not in assigned for identity, item in items.items()):
        raise ValueError('组级计划缺少执行组')
    order = plan['recommended_order']
    if 'batches' in plan:
        positions = {}
        for index, batch in enumerate(plan['batches']):
            members = batch['documents'] + [member for group in batch['groups']
                                             for member in plan['groups'][group]['members']]
            rounds = {member: number for waves in batch.get('member_rounds', {}).values()
                      for number, wave in enumerate(waves) for member in wave}
            for member in members:
                if member in positions:
                    raise ValueError('并行批次重复安排文档')
                positions[member] = (index, rounds.get(member, 0))
        if positions.keys() != items.keys():
            raise ValueError('并行批次未覆盖执行文档')
        order = sorted(order, key=positions.__getitem__)
    jobs = []
    units = {}
    for identity in order:
        item = items[identity]
        unit = item.get('group_id', identity)
        units.setdefault(unit, []).append(item.get('resources') or tag_resources())
        job = dict(item=item, unit=unit, request_id=str(uuid4()), not_before=0, log=log)
        if identity in assigned:
            job.update(group=assigned[identity], request_id=assigned[identity].request_id,
                       claims=member_claims(units[unit][-1]))
        write_json({'document_id': identity, 'request_id': job['request_id'], 'status': 'QUEUED'},
                   directory / identity / 'lease.json')
        jobs.append(job)
        log.event('DOCUMENT_QUEUED', document_id=identity, group_id=item.get('group_id'),
                  request_id=job['request_id'])
    with ThreadPoolExecutor(max_workers=workers) as pool:
        running = {}
        occupied, reserved = ResourceOccupancy(), set()
        dirty_seen, busy_since_progress = False, set()
        progress_version = 0
        while jobs or running:
            for job in list(jobs):
                if (len(running) < workers and monotonic() >= job['not_before']
                        and (not dirty_seen or job['item']['document_id'] not in busy_since_progress)):
                    group = job.get('group')
                    unit = job['unit']
                    reason = None
                    if unit not in reserved:
                        reason = next((r for claims in units[unit] for r in occupied.reasons(claims)), None)
                    elif group:
                        reason = next(('组内等待 · ' + r for r in group.active.reasons(job['claims'])), None)
                    if reason:
                        if job.get('wait_reason') != reason:
                            log.event('RESOURCE_WAIT', document_id=job['item']['document_id'],
                                      group_id=job['item'].get('group_id'), reason=reason)
                            job['wait_reason'] = reason
                        continue
                    job.pop('wait_reason', None)
                    if unit not in reserved:
                        for claims in units[unit]:
                            occupied.add(claims)
                        reserved.add(unit)
                    if group:
                        group.active.add(job['claims'])
                    future = pool.submit(_execute, job, client, browser_factory, directory / job['item']['document_id'])
                    running[future] = (job, progress_version)
                    jobs.remove(job)
            if not running:
                if jobs:
                    sleep(0.1)
                continue
            done, _ = wait(running, timeout=0.1, return_when=FIRST_COMPLETED)
            previous_count = len(report['documents'])
            for future in done:
                job, submitted_version = running.pop(future)
                group, unit = job.get('group'), job['unit']
                if group:
                    group.active.remove(job['claims'])
                # Keep the entire group reserved between member rounds, including teardown.
                if not group or (not any(other['unit'] == unit for other, _ in running.values())
                                 and (group.lease is None or group.cleanup is not None)):
                    for claims in units[unit]:
                        occupied.remove(claims)
                    reserved.remove(unit)
                try:
                    result = future.result()
                except Exception as error:
                    result = {'document_id': job['item']['document_id'], 'request_id': job['request_id'],
                              'status': 'FAIL', 'cleanup_status': 'DIRTY', 'error': str(error)}
                if result is None:
                    if not job.get('waiting_logged'):
                        log.event('RESOURCE_WAIT', document_id=job['item']['document_id'], reason='RESOURCE_BUSY')
                        job['waiting_logged'] = True
                    if submitted_version == progress_version:
                        busy_since_progress.add(job['item']['document_id'])
                    job['not_before'] = monotonic() + 0.1
                    jobs.append(job)
                else:
                    record(result)
                    group = job.get('group')
                    if group and group.cleanup is not None:
                        for member_result in report['documents']:
                            if (member_result['document_id'] in group.members
                                    and member_result.get('cleanup_status') == 'PENDING'):
                                member_result.update(group.cleanup)
                                write_json(member_result, directory / member_result['document_id'] / 'lease.json')
                    dirty_seen = dirty_seen or result.get('cleanup_status') == 'DIRTY'
                    progress_version += 1
                    busy_since_progress.clear()
            # With one execution client, a fresh all-busy pass after DIRTY cannot make progress locally.
            if (dirty_seen and not running and jobs
                    and all(job['item']['document_id'] in busy_since_progress for job in jobs)):
                for job in jobs:
                    record({'document_id': job['item']['document_id'], 'request_id': job['request_id'],
                            'status': 'FAIL', 'cleanup_status': 'NOT_REQUIRED', 'cases': [],
                            'error': 'RESOURCE_LOCKED'})
                jobs.clear()
            write_json(report, directory / 'execution.json')
            if len(report['documents']) != previous_count:
                log.save(report, 'RUNNING', strict=False)


def execute(options):
    from runtime.resource_client import ResourceClient
    from runtime.leased_browser import build_leased_browser
    client = ResourceClient(options.source)
    report_path = options.output.with_suffix('.md')
    report = execute_documents(dispatch_plan(client.plan()), client,
        lambda lease, item, directory: build_leased_browser(lease, item, directory, runtime=options.runtime,
                                                           headed=options.headed),
        options.output.parent / 'evidence' / str(uuid4()), workers=options.workers, report_path=report_path,
        service_dir=options.source.parent)
    write_json(report, options.output)
    print('④执行报告：' + str(report_path))
    return int(any(item['status'] != 'PASS' for item in report['documents']))
