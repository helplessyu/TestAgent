"""Document sandbox ownership, case cleanup and DIRTY quarantine."""
from contextlib import contextmanager
from uuid import uuid4

from runtime.metrics import aggregate_metrics, collect_metrics
from runtime.state_store import JsonRunStore
from schemas import RunContext


class ScenarioDataScope:
    def __init__(self, pipeline, document, directory):
        self.pipeline, self.document = pipeline, document
        self.store = JsonRunStore(directory)
        self.halted = False
        self.board_target = None
        self.closed = False
        self.segments = []
        self.sandbox = None
        run_id = str(uuid4())
        self.record = {'run_id': run_id, 'source_hash': document.source_hash,
                       'mode': 'case', 'status': 'PASS', 'cleanup_status': 'NOT_REQUIRED',
                       'reason': '逐用例独立准备和清理', 'artifacts_dir': str(directory)}

    @contextmanager
    def measure(self):
        with collect_metrics() as tracker:
            try:
                yield
            finally:
                self.segments.append(tracker)

    def persist(self):
        values = [tracker.snapshot() for tracker in self.segments]
        metrics = aggregate_metrics(values)
        metrics['model_calls'] = [call for value in values for call in value.get('model_calls', [])]
        metrics['duration_seconds'] = sum(value['duration_seconds'] for value in values)
        self.record['metrics'] = metrics
        self.store.write('scenario-data.json', self.record)

    def __enter__(self):
        try:
            with self.measure():
                self.open()
            self.persist()
            return self
        except BaseException:
            self.close()
            raise

    @property
    def lease_id(self):
        if self.sandbox is not None:
            return self.sandbox.context.run_id
        return None

    def open(self):
        if self.pipeline.sandbox_factory is not None:
            context = RunContext(self.record['run_id'], self.document.scenario_id + '#sandbox',
                                 self.store.directory, self.document.source_hash)
            self.sandbox = self.pipeline.sandbox_factory(self.document, context)
            if self.sandbox is not None:
                self.sandbox.context = context
                self.record.update(mode='sandbox', reason='每条用例独立创建、操作并回收沙箱数据',
                                   cleanup_status='DIRTY', case_sandboxes={})
                self.persist()  # Persist ownership intent before any external write.
                self.sandbox.open()

    def fail(self, reason):
        self.halted = True
        self.record.update(status='FAIL', reason=reason)

    def open_case(self, context):
        if self.sandbox is not None:
            self.board_target = self.sandbox.open_case(context)
            self.record['case_sandboxes'][context.case_id] = self.board_target
            self.record.setdefault('case_leases', {})[context.case_id] = context.lease_id or context.run_id
            self.persist()

    def after_case(self, state):
        if self.sandbox is None:
            return
        statuses = (state['cleanup_result']['sql'], state['cleanup_result']['ui'])
        dirty = any(value not in {'CLEAN', 'NOT_REQUIRED'} for value in statuses)
        if not dirty:
            try:
                self.sandbox.finish_case()
                self.board_target = None
            except Exception as error:
                dirty = True
                state['cleanup_result']['sql'] = 'DIRTY'
                state['issues'].append({'stage': 'CLEANUP', 'code': 'CASE_SANDBOX_DIRTY',
                    'message': '用例沙箱清理失败（%s）' % type(error).__name__})
        if dirty:
            reason = '用例清理为 DIRTY，保留旧沙箱，后续用例使用新运行'
            owner = self.sandbox.context.run_id
            self.record.setdefault('quarantined_runs', []).append({'run_id': owner,
                'case_id': state['input']['case']['case_id'], 'reason': reason,
                'artifacts_dir': str(self.sandbox.context.evidence_dir)})
            self.record.update(status='FAIL', cleanup_status='DIRTY', reason=reason)
            self.persist()
            self.sandbox.quarantine(reason, worker_stopped=statuses[1] in {'CLEAN', 'NOT_REQUIRED'})
            self.pipeline.renew_runtime()
            context = RunContext(str(uuid4()), self.document.scenario_id + '#sandbox',
                self.store.directory / 'leases' / str(uuid4()), self.document.source_hash)
            context.evidence_dir.mkdir(parents=True)
            self.sandbox = self.pipeline.sandbox_factory(self.document, context)
            self.sandbox.context = context
            if getattr(self, 'checkpoint', None) is not None:
                self.checkpoint.track_owner(context.run_id, context.evidence_dir)
            self.sandbox.open()
            self.board_target = None
        self.persist()

    def close(self):
        if self.closed:
            return
        self.closed = True
        try:
            with self.measure():
                if self.sandbox is not None:
                    try:
                        self.sandbox.close()
                        self.record['cleanup_status'] = 'DIRTY' if self.record.get('quarantined_runs') else 'CLEAN'
                    except Exception as error:
                        reason = '文档清理为 DIRTY（%s），保留资源并结束当前运行' % type(error).__name__
                        self.record.update(status='FAIL', cleanup_status='DIRTY', reason=reason)
                        self.sandbox.quarantine(reason)
        finally:
            self.persist()

    def __exit__(self, kind, value, traceback):
        if kind is not None:
            self.fail('场景执行中断（{}），已尝试收尾'.format(kind.__name__))
        self.close()
        return False
