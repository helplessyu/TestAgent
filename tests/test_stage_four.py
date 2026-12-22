from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier, Event
import json
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from runtime.stage_four import execute_documents
from runtime.resource_client import ResourceAPIError
from schemas import BrowserResult
from tests.support import make_document


class StageFourTests(TestCase):
    def test_heartbeat_retries_transport_but_not_invalid_leases(self):
        from runtime.stage_four import GroupExecution
        valid = dict(status='ACTIVE', group_id='g', lease_id='l')
        transient = ResourceAPIError(503, {'error': 'RESOURCE_RESPONSE_UNCONFIRMED'})
        for replies, lost in [([transient, transient, valid], False), ([transient] * 3, True),
                              ([dict(valid, lease_id='foreign')], True),
                              ([ResourceAPIError(409, {'error': 'LEASE_NOT_ACTIVE'})], True)]:
            group = GroupExecution('g', ['a'], Mock(), Mock())
            group.lease = valid
            group.done.wait = Mock(side_effect=[False] * len(replies) + [True])
            group.client.heartbeat.side_effect = replies
            group._heartbeat()
            self.assertEqual(group.client.heartbeat.call_count, len(replies))
            self.assertEqual(group.lost.is_set(), lost)

    def test_execute_cli_has_no_preprocessing_or_account_pool_options(self):
        from cli import parse_options
        with TemporaryDirectory() as directory:
            connection = Path(directory) / 'connection.json'
            connection.write_text('{}', encoding='utf-8')
            options = parse_options(['execute', str(connection), '--workers', '2'])
            self.assertEqual(options.command, 'execute')
            self.assertEqual(options.workers, 2)
            self.assertFalse(hasattr(options, 'queue_timeout'))
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                parse_options(['execute', str(connection), '--queue-timeout', '10'])

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.document = make_document(self.root)
        self.item = {'document_id': str(uuid4()), 'scenario_id': self.document.scenario_id,
                     'cases': self.document.cases[1:2], 'case_ids': [self.document.cases[1].case_id]}
        self.client = Mock()
        self.client.setup.return_value = {'status': 'ACTIVE', 'lease_id': str(uuid4()), 'test_data': {}}
        self.client.teardown.return_value = {'status': 'CLEAN'}
        self.calls = []

    def browser_factory(self, lease, item, directory):
        owner = self
        class Browser:
            def supports(self, case): return True
            def execute(self, case, context, test_data=None):
                owner.calls.append(case.case_id)
                path = context.evidence_dir / 'evidence.txt'
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('observed', encoding='utf-8')
                return BrowserResult('PASS', 'observed', (str(path),),
                    ({'expectation_index': 1, 'status': 'PASS', 'observed': 'visible', 'evidence_refs': [str(path)]},))
            def stop(self, context): return True
        return Browser()

    def run_documents(self, factory=None, **kwargs):
        plan = {'documents': [self.item], 'recommended_order': [self.item['document_id']]}
        return execute_documents(plan, self.client, factory or self.browser_factory, self.root / 'out',
                                 workers=2, **kwargs)

    def test_only_selected_cases_run_and_cleanup_is_via_resource_api(self):
        report = self.run_documents()
        self.assertEqual(self.calls, [self.document.cases[1].case_id])
        self.assertEqual(report['documents'][0]['status'], 'PASS')
        self.client.teardown.assert_called_once_with(self.item['document_id'],
            self.client.setup.return_value['lease_id'], browser_stopped=True)

    def test_readable_report_exists_before_browser_and_links_results_and_timeline(self):
        self.item.update(title='场景标题', scenario_id='source-scenario', requires_setup=False)
        markdown = self.root / 'out' / 'execution.md'
        original = self.browser_factory

        def factory(lease, item, directory):
            initial = markdown.read_text(encoding='utf-8')
            self.assertIn('执行中', initial)
            self.assertIn('执行场景 S′', initial)
            self.assertIn('场景标题', initial)
            self.assertIn('无需造数', initial)
            browser = original(lease, item, directory)
            execute = browser.execute

            def with_phase_evidence(case, context, test_data):
                outcome = execute(case, context, test_data)
                phase = context.evidence_dir / 'opencode-browser' / 'execution'
                phase.mkdir(parents=True)
                (phase / 'execution.json').write_text('{"status":"PASS","turns":1,"duration_seconds":2}')
                (phase / 'events.json').write_text(json.dumps([{'type': 'step_start'}, {
                    'type': 'tool_use', 'part': {'tool': 'browser_cli', 'state': {'status': 'completed',
                        'input': {'action': 'click', 'password': 'do-not-copy'}}}},
                    {'type': 'reasoning', 'part': {'text': 'do-not-copy'}}, {'type': 'step_finish'}]))
                return outcome

            browser.execute = with_phase_evidence
            return browser

        result = self.run_documents(factory)
        self.assertEqual(result['documents'][0]['status'], 'PASS')
        complete = markdown.read_text(encoding='utf-8')
        for expected in ('已结束', '开始用例', '用例结束', '已清理', 'visible', 'case-result.json',
                         'evidence.txt', 'timeline.jsonl', 'execution.json'):
            self.assertIn(expected, complete)
        events = [json.loads(line) for line in (markdown.parent / 'timeline.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertEqual([event['event'] for event in events], [
            'RUN_STARTED', 'DOCUMENT_QUEUED', 'RESOURCE_REQUESTED', 'LEASE_ACTIVE', 'CASE_STARTED',
            'CASE_FINISHED', 'CLEANUP_REQUESTED', 'CLEANUP_RESULT', 'DOCUMENT_RESULT', 'RUN_FINISHED'])
        self.assertTrue(all(event['at'] for event in events))
        self.assertIn('browser_cli / click', complete)
        self.assertIn('模型保存的执行摘要', complete)
        self.assertIn('原文步骤', complete)
        self.assertNotIn('do-not-copy', complete)

    def test_409_requeues_with_same_request_id_and_then_runs(self):
        lease = self.client.setup.return_value
        self.client.setup.side_effect = [ResourceAPIError(409, {'error': 'RESOURCE_BUSY'}), lease]
        self.run_documents()
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.client.setup.call_args_list[0], self.client.setup.call_args_list[1])
        events = (self.root / 'out' / 'timeline.jsonl').read_text(encoding='utf-8').splitlines()
        self.assertEqual([json.loads(line)['event'] for line in events].count('RESOURCE_WAIT'), 1)

    def test_group_runs_members_in_parallel_and_cleans_up_once(self):
        self.run_group(stops=True)

    def test_group_reports_all_members_dirty_when_one_does_not_stop(self):
        self.run_group(stops=False)

    def test_group_does_not_start_waiting_members_after_unconfirmed_stop(self):
        group_id, lease_id, waiting_id = (str(uuid4()) for _ in range(3))
        first = dict(self.item, group_id=group_id)
        waiting = dict(first, document_id=waiting_id)
        member_ids = [first['document_id'], waiting_id]
        self.client.setup.return_value = {'status': 'ACTIVE', 'group_id': group_id, 'lease_id': lease_id,
            'members': {identity: {'document_id': identity, 'status': 'ACTIVE', 'lease_id': str(uuid4())}
                        for identity in member_ids}}
        started = []

        def factory(lease, item, directory):
            started.append(item['document_id'])
            browser = self.browser_factory(lease, item, directory)
            browser.stop = lambda context: item['document_id'] != first['document_id']
            return browser

        report = execute_documents({'documents': [first, waiting], 'recommended_order': member_ids,
                                    'groups': {group_id: {'members': member_ids}}},
                                   self.client, factory, self.root / 'group', workers=1)
        self.assertEqual(started, [first['document_id']])
        self.client.teardown.assert_called_once_with(group_id, lease_id, browser_stopped=False, group=True)
        results = {item['document_id']: item for item in report['documents']}
        self.assertEqual(results[waiting_id]['error'], 'GROUP_BROWSER_STOP_NOT_CONFIRMED')
        self.assertEqual(results[waiting_id]['cases'], [])
        self.assertEqual({item['cleanup_status'] for item in results.values()}, {'DIRTY'})

    def run_group(self, *, stops):
        group_id, lease_id, second_id = (str(uuid4()) for _ in range(3))
        items = [dict(self.item, group_id=group_id), dict(self.item, group_id=group_id, document_id=second_id)]
        member_ids = [item['document_id'] for item in items]
        runs = {identity: {'document_id': identity, 'status': 'ACTIVE', 'lease_id': str(uuid4()),
                           'test_data': {'member': identity}} for identity in member_ids}
        self.client.setup.return_value = {'status': 'ACTIVE', 'group_id': group_id, 'lease_id': lease_id, 'members': runs}
        barrier = Barrier(2)

        def factory(lease, item, directory):
            browser = self.browser_factory(lease, item, directory)
            original = browser.execute

            def execute(case, context, test_data):
                self.assertTrue(context.group_member)
                self.assertEqual(context.run_id, runs[item['document_id']]['lease_id'])
                self.assertEqual(test_data['member'], item['document_id'])
                barrier.wait(3)
                self.client.teardown.assert_not_called()
                return original(case, context, test_data)

            browser.execute = execute
            if item['document_id'] == second_id:
                browser.stop = lambda context: stops
            return browser

        report = execute_documents({'documents': items, 'recommended_order': member_ids,
                                    'groups': {group_id: {'members': member_ids}},
                                    'batches': [{'groups': [group_id], 'documents': []}]},
                                   self.client, factory, self.root / 'group', workers=2)
        self.client.setup.assert_called_once()
        self.assertEqual(self.client.setup.call_args.args[0], group_id)
        self.client.teardown.assert_called_once_with(group_id, lease_id, browser_stopped=stops, group=True)
        self.assertEqual({result['cleanup_status'] for result in report['documents']}, {'CLEAN' if stops else 'DIRTY'})
        self.assertEqual({result['status'] for result in report['documents']}, {'PASS' if stops else 'FAIL'})
        self.assertEqual(len(self.calls), 2)

    def test_shared_lease_serializes_conflicting_members_without_blocking_another_group(self):
        from runtime.resource_locks import tag_resources
        first, second, third, fourth = [str(uuid4()) for _ in range(4)]
        groups = {str(uuid4()): {'members': pair} for pair in ([first, second], [third, fourth])}
        items = [dict(self.item, document_id=m, group_id=g,
                      resources=tag_resources(protected=['module'] if m in (first, second) else []))
                 for g, group in groups.items() for m in group['members']]
        leases = {}
        def setup(identity, request, *, group):
            self.assertTrue(group)
            leases[identity] = str(uuid4())
            return dict(status='ACTIVE', group_id=identity, lease_id=leases[identity],
                        members={m: dict(status='ACTIVE', document_id=m, lease_id=str(uuid4()), test_data={})
                                 for m in groups[identity]['members']})
        self.client.setup.side_effect = setup
        overlap, stopped = Barrier(2), Event()

        def factory(lease, item, directory):
            identity = item['document_id']
            browser = self.browser_factory(lease, item, directory)
            if identity == second:
                self.assertTrue(stopped.is_set())
            if identity in (first, third):
                overlap.wait(timeout=3)
            if identity == first:
                browser.stop = lambda context: (stopped.set() or True)
            return browser

        plan = dict(documents=items, groups=groups, recommended_order=[second, first, third, fourth],
                    batches=[dict(groups=list(groups), documents=[],
                                  member_rounds={next(iter(groups)): [[first], [second]]})])
        report = execute_documents(plan, self.client, factory, self.root / 'group', workers=4)
        events = (self.root / 'group' / 'timeline.jsonl').read_text(encoding='utf8').splitlines()
        waits = [json.loads(line) for line in events if json.loads(line)['event'] == 'RESOURCE_WAIT']
        self.assertEqual([e['document_id'] for e in waits], [second])
        self.assertIn('module', waits[0]['reason'])
        self.assertEqual([d['status'] for d in report['documents']], ['PASS'] * 4)
        self.assertEqual(self.client.setup.call_count, 2)
        self.assertEqual(self.client.teardown.call_count, 2)
        for g in groups:
            self.client.teardown.assert_any_call(g, leases[g], browser_stopped=True, group=True)

    def test_long_running_document_does_not_expire_waiting_documents(self):
        second = {**self.item, 'document_id': str(uuid4())}
        plan = {'documents': [self.item, second],
                'recommended_order': [self.item['document_id'], second['document_id']]}
        clock = [0.0]
        def factory(lease, item, directory):
            browser = self.browser_factory(lease, item, directory)
            execute = browser.execute
            def run(*args, **kwargs):
                if item['document_id'] == self.item['document_id']:
                    clock[0] += 600
                return execute(*args, **kwargs)
            browser.execute = run
            return browser
        with patch('runtime.stage_four.monotonic', side_effect=lambda: clock[0]):
            report = execute_documents(plan, self.client, factory, self.root / 'serial',
                                       workers=1)
        self.assertEqual([item['status'] for item in report['documents']], ['PASS', 'PASS'])
        self.assertEqual(self.client.setup.call_count, 2)
        self.assertEqual(self.client.teardown.call_count, 2)

    def test_409_retries_have_no_expiry_and_keep_the_request_id(self):
        clock = [0.0]
        lease = self.client.setup.return_value
        def setup(*args):
            clock[0] += 600
            if self.client.setup.call_count <= 4:
                raise ResourceAPIError(409, {'error': 'RESOURCE_BUSY'})
            return lease
        self.client.setup.side_effect = setup
        plan = {'documents': [self.item], 'recommended_order': [self.item['document_id']]}
        def advance(seconds):
            clock[0] += seconds
        with patch('runtime.stage_four.monotonic', side_effect=lambda: clock[0]), \
                patch('runtime.stage_four.sleep', side_effect=advance):
            report = execute_documents(plan, self.client, self.browser_factory, self.root / 'busy', workers=1)
        self.assertEqual(report['documents'][0]['status'], 'PASS')
        self.assertEqual(self.client.setup.call_count, 5)
        self.assertTrue(all(call == self.client.setup.call_args_list[0]
                            for call in self.client.setup.call_args_list))
        self.client.teardown.assert_called_once()

    def test_browser_failure_still_cleans_when_stop_confirmed(self):
        browser = Mock()
        browser.execute.side_effect = RuntimeError('browser failed')
        browser.stop.return_value = True
        report = self.run_documents(lambda *args: browser)
        self.assertEqual(report['documents'][0]['status'], 'FAIL')
        self.client.teardown.assert_called_once()
        browser.release.assert_not_called()

    def test_cleanup_failure_preserves_diagnostics_in_report_and_lease(self):
        details = {'sqlstate': '23514', 'table': 'session', 'column': '', 'constraint': 'teardown_residue'}
        self.client.teardown.side_effect = ResourceAPIError(503, {
            'error': 'TEARDOWN_UNCONFIRMED', 'cleanup_details': details})
        report = self.run_documents()
        self.assertEqual(report['documents'][0]['status'], 'FAIL')
        self.assertEqual(report['documents'][0]['cleanup_status'], 'DIRTY')
        self.assertEqual(report['documents'][0]['cleanup_details'], details)
        saved = json.loads((self.root / 'out' / self.item['document_id'] / 'lease.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, json.loads(json.dumps(report['documents'][0])))

    def test_dirty_lock_rejection_is_terminal_and_does_not_claim_own_cleanup(self):
        self.client.setup.side_effect = ResourceAPIError(409, {'error': 'RESOURCE_DIRTY_LOCKED'})
        report = self.run_documents()
        result = report['documents'][0]
        self.assertEqual(result['error'], 'RESOURCE_DIRTY_LOCKED')
        self.assertEqual(result['cleanup_status'], 'NOT_REQUIRED')
        self.client.setup.assert_called_once()
        self.client.teardown.assert_not_called()
        saved = json.loads((self.root / 'out' / self.item['document_id'] / 'lease.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, result)

    def test_setup_failure_diagnostics_are_saved_without_starting_browser(self):
        details = {'reason': 'FILE_CLEANUP_REJECTED', 'error': 'PermissionError'}
        self.client.setup.side_effect = ResourceAPIError(503, {
            'error': 'SETUP_UNCONFIRMED', 'lease_id': str(uuid4()), 'cleanup_details': details})
        report = self.run_documents()
        self.assertEqual(report['documents'][0]['cleanup_details'], details)
        self.assertEqual(report['documents'][0]['cleanup_status'], 'DIRTY')
        self.assertFalse(self.calls)

    def test_stop_failure_finishes_independent_jobs_then_checks_all_remaining_busy_jobs(self):
        items = [self.item] + [{**self.item, 'document_id': str(uuid4())} for _ in range(3)]
        dirty, busy, free, busy2 = [item['document_id'] for item in items]
        attempts, history = {}, []
        def setup(identity, request):
            history.append(identity)
            attempts[identity] = attempts.get(identity, 0) + 1
            if identity in (busy, busy2):
                if attempts[identity] > 5:
                    raise AssertionError('busy loop did not terminate')
                raise ResourceAPIError(409, {'error': 'RESOURCE_BUSY'})
            return {'status': 'ACTIVE', 'lease_id': str(uuid4()), 'test_data': {}}
        self.client.setup.side_effect = setup
        def factory(lease, item, directory):
            browser = self.browser_factory(lease, item, directory)
            if item['document_id'] == dirty:
                browser.stop = lambda context: False
            return browser
        plan = {'documents': items, 'recommended_order': [item['document_id'] for item in items]}
        report = execute_documents(plan, self.client, factory, self.root / 'blocked', workers=1)
        results = {item['document_id']: item for item in report['documents']}
        self.assertEqual(results[dirty]['cleanup_status'], 'DIRTY')
        self.assertEqual(results[free]['status'], 'PASS')
        for identity in (busy, busy2):
            self.assertEqual(results[identity]['error'], 'RESOURCE_LOCKED')
            self.assertEqual(results[identity]['cleanup_status'], 'NOT_REQUIRED')
            self.assertIn(identity, history[history.index(free) + 1:])
            saved = json.loads((self.root / 'blocked' / identity / 'lease.json').read_text(encoding='utf-8'))
            self.assertEqual(saved, results[identity])
        self.client.teardown.assert_called_once()
        saved = json.loads((self.root / 'blocked' / 'execution.json').read_text(encoding='utf-8'))
        self.assertEqual(saved, json.loads(json.dumps(report)))

    def test_dirty_seen_does_not_abort_busy_queue_while_another_browser_is_running(self):
        items = [self.item] + [{**self.item, 'document_id': str(uuid4())} for _ in range(2)]
        dirty, slow, busy = [item['document_id'] for item in items]
        busy_checked, slow_stopped = Event(), Event()
        attempts = [0]
        def setup(identity, request):
            if identity == busy:
                attempts[0] += 1
                busy_checked.set()
                if not slow_stopped.is_set():
                    if attempts[0] > 10:
                        raise AssertionError('slow browser did not finish')
                    raise ResourceAPIError(409, {'error': 'RESOURCE_BUSY'})
            return {'status': 'ACTIVE', 'lease_id': str(uuid4()), 'test_data': {}}
        self.client.setup.side_effect = setup
        def factory(lease, item, directory):
            browser = self.browser_factory(lease, item, directory)
            if item['document_id'] == dirty:
                browser.stop = lambda context: False
            if item['document_id'] == slow:
                execute = browser.execute
                def run(*args, **kwargs):
                    self.assertTrue(busy_checked.wait(2))
                    return execute(*args, **kwargs)
                browser.execute = run
                def stop(context):
                    slow_stopped.set()
                    return True
                browser.stop = stop
            return browser
        plan = {'documents': items, 'recommended_order': [item['document_id'] for item in items]}
        report = execute_documents(plan, self.client, factory, self.root / 'slow', workers=2)
        results = {item['document_id']: item for item in report['documents']}
        self.assertEqual(results[dirty]['cleanup_status'], 'DIRTY')
        self.assertEqual(results[slow]['status'], 'PASS')
        self.assertEqual(results[busy]['status'], 'PASS')

    def test_interleaved_busy_requests_drain_after_one_complete_pass(self):
        items = [self.item] + [{**self.item, 'document_id': str(uuid4())} for _ in range(3)]
        attempts = {}
        def setup(identity, request):
            if identity != self.item['document_id']:
                attempts[identity] = attempts.get(identity, 0) + 1
                if attempts[identity] > 4:
                    raise ResourceAPIError(503, {'error': 'TOO_MANY_RETRIES'})
                raise ResourceAPIError(409, {'error': 'RESOURCE_BUSY'})
            return self.client.setup.return_value
        self.client.setup.side_effect = setup
        browser = self.browser_factory(None, None, None)
        browser.stop = lambda context: False
        # Observe one completion at a time, keeping the other request in flight.
        def one_completion(running, **kwargs):
            future = next(iter(running))
            future.exception(timeout=2)
            return {future}, set(running) - {future}
        plan = {'documents': items, 'recommended_order': [item['document_id'] for item in items]}
        with patch('runtime.stage_four.wait', side_effect=one_completion), \
                patch('runtime.stage_four.monotonic', side_effect=iter(range(1000))):
            report = execute_documents(plan, self.client, lambda *args: browser,
                                       self.root / 'interleaved', workers=2)
        blocked = [result for result in report['documents'] if result['document_id'] != self.item['document_id']]
        self.assertEqual([result['error'] for result in blocked], ['RESOURCE_LOCKED'] * 3)
        self.assertEqual(sorted(attempts.values()), [1, 1, 2])

    def test_busy_response_issued_before_progress_is_not_a_fresh_locked_probe(self):
        for same_batch in (True, False):
            with self.subTest(same_batch=same_batch):
                items = [self.item] + [{**self.item, 'document_id': str(uuid4())} for _ in range(2)]
                dirty, clean, busy = [item['document_id'] for item in items]
                attempts, waits = {}, [0]
                def worker(job, *args):
                    identity = job['item']['document_id']
                    attempts[identity] = attempts.get(identity, 0) + 1
                    if identity == busy and attempts[identity] == 1:
                        return None
                    return {'document_id': identity, 'request_id': job['request_id'], 'cases': [],
                            'status': 'FAIL' if identity == dirty else 'PASS',
                            'cleanup_status': 'DIRTY' if identity == dirty else 'CLEAN'}
                def completions(running, **kwargs):
                    waits[0] += 1
                    futures = list(running)
                    # First DIRTY, then CLEAN before the older BUSY response is observed.
                    selected = futures if same_batch and waits[0] == 2 else futures[:1]
                    for future in selected:
                        future.exception(timeout=2)
                    return selected, set(futures) - set(selected)
                plan = {'documents': items, 'recommended_order': [dirty, clean, busy]}
                with patch('runtime.stage_four._execute', side_effect=worker), \
                        patch('runtime.stage_four.wait', side_effect=completions), \
                        patch('runtime.stage_four.monotonic', side_effect=iter(range(1000))):
                    report = execute_documents(plan, self.client, self.browser_factory,
                                               self.root / str(same_batch), workers=2)
                results = {result['document_id']: result for result in report['documents']}
                self.assertEqual(results[busy]['status'], 'PASS')
                self.assertEqual(attempts[busy], 2)

    def test_confirmed_setup_rollback_is_reported_clean_without_browser(self):
        lease_id = str(uuid4())
        self.client.setup.side_effect = ResourceAPIError(422, {'error': 'SETUP_ROLLED_BACK', 'lease_id': lease_id})
        report = self.run_documents()
        entry = report['documents'][0]
        self.assertEqual(entry['status'], 'FAIL')
        self.assertEqual(entry['cleanup_status'], 'CLEAN')
        self.assertEqual(entry['lease_id'], lease_id)
        self.assertFalse(self.calls)
        self.client.teardown.assert_not_called()

    def test_unconfirmed_stop_retains_lease_and_skips_teardown(self):
        browser = self.browser_factory(None, None, None)
        browser.stop = lambda context: False
        report = self.run_documents(lambda *args: browser)
        self.assertEqual(report['documents'][0]['cleanup_status'], 'DIRTY')
        self.client.teardown.assert_not_called()

    def test_delivery_checks_source_and_execution_uses_embedded_cases(self):
        from runtime.resource_service import build_public_plan
        from runtime.resource_locks import tag_resources
        from runtime.stage_four import dispatch_plan
        doc = dict(self.item, platform='generic', source_path=self.document.source_path,
                   source_hash=self.document.source_hash, resources=tag_resources(), sql_plan=None)
        public = build_public_plan([doc])
        self.assertNotIn('dependency_modules', public['documents'][0])
        Path(self.document.source_path).write_text('changed', encoding='utf-8')
        with self.assertRaises(ValueError):
            build_public_plan([doc])
        plan = dispatch_plan(public)
        self.assertEqual(plan['documents'][0]['cases'], self.document.cases[1:2])
        execute_documents(plan, self.client, self.browser_factory, self.root / 'embedded')
        self.assertEqual(self.calls, self.item['case_ids'])

    def test_dependency_conflict_waits_before_requesting_another_lease(self):
        from runtime.stage_four import dispatch_plan
        from dataclasses import asdict
        case = asdict(self.document.cases[1])
        scenario = dict(scenario_id=case.pop('scenario_id'), title='测试', platform='generic', cases=[case])
        docs = [dict(scenario, document_id=str(uuid4()), dependency_modules=[dict(tag='board', mode=mode)])
                for mode in ('write', 'stable')]
        events = []
        def setup(identity, request_id):
            events.append('setup')
            return dict(status='ACTIVE', lease_id=str(uuid4()))
        def cleanup(*args, **kwargs):
            events.append('cleanup')
            return dict(status='CLEAN')
        self.client.setup.side_effect = setup
        self.client.teardown.side_effect = cleanup
        plan = dispatch_plan({'version': 2, 'documents': docs})
        report = execute_documents(plan, self.client, self.browser_factory, self.root / 'modules', workers=2)
        self.assertEqual(events, ['setup', 'cleanup', 'setup', 'cleanup'])
        self.assertEqual([d['status'] for d in report['documents']], ['PASS', 'PASS'])
        self.assertIn('board', (self.root / 'modules' / 'timeline.jsonl').read_text(encoding='utf8'))

    def test_two_granted_documents_use_parallel_browser_slots(self):
        second = {**self.item, 'document_id': str(uuid4())}
        plan = {'documents': [self.item, second], 'recommended_order': [self.item['document_id'], second['document_id']]}
        barrier = Barrier(2)
        def factory(*args):
            browser = self.browser_factory(*args)
            execute = browser.execute
            def together(*positional, **kwargs):
                barrier.wait(timeout=2)
                return execute(*positional, **kwargs)
            browser.execute = together
            return browser
        report = execute_documents(plan, self.client, factory, self.root / 'parallel', workers=2)
        self.assertEqual([item['status'] for item in report['documents']], ['PASS', 'PASS'])
        self.assertEqual(self.client.teardown.call_count, 2)
