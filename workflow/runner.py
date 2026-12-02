"""Single-case entry point with persisted snapshots and a finally cleanup backstop."""
import copy
from functools import partial  # DEBUG_TRACE
from pathlib import Path
from uuid import uuid4

from runtime.state_store import JsonRunStore
from runtime.metrics import collect_metrics, tracked_node
from workflow.result import final_result
from workflow.graph import build_graph
from workflow.nodes.cleanup import cleanup
from workflow.runtime import RunServices
from workflow.state import initial_state, issue
from runtime.debug_trace import DebugTrace, debug_event, debug_exception, use_trace, traced_node  # DEBUG_TRACE


class GraphOrchestrator:
    def __init__(self, assessor, data_agent, browser, *, debug=False, sandbox_factory=None, renew_factory=None):
        self.assessor, self.data_agent, self.browser = assessor, data_agent, browser
        self.debug = debug  # DEBUG_TRACE
        self.sandbox_factory = sandbox_factory
        self.renew_factory = renew_factory

    def renew_runtime(self):
        if self.renew_factory is not None:
            replacement = self.renew_factory()
            self.assessor, self.data_agent, self.browser = replacement.assessor, replacement.data_agent, replacement.browser
            self.sandbox_factory = replacement.sandbox_factory
            self.renew_factory = replacement.renew_factory

    def document_scope(self, document, evidence_dir):
        from workflow.scenario_data import ScenarioDataScope
        return ScenarioDataScope(self, document, evidence_dir)

    def run_case(self, case, output_dir, document=None, scope=None, *, resource_plan=None, run_id=None):
        """Batch/report adapter. Original document provenance is required."""
        if document is None:
            raise ValueError('Provide the original ScenarioDocument or use run(source_path, case_index, evidence_dir)')
        try:
            index = document.cases.index(case) + 1
        except ValueError:
            raise ValueError('The selected case does not belong to this document') from None
        state = self.run(Path(document.source_path), index, output_dir,
                         expected_source_hash=document.source_hash, scope=scope, resource_plan=resource_plan,
                         run_id=run_id)
        from workflow.projection import to_case_result
        return to_case_result(state, case)

    def run(self, source_path: Path, case_index: int, evidence_dir: Path, *,
            run_id=None, expected_source_hash=None, scope=None, resource_plan=None):
        run_id = run_id or str(uuid4())
        # DEBUG_TRACE_BEGIN: 独立诊断上下文；--no-debug 时记录器不写文件、不打印。
        trace = DebugTrace(evidence_dir, run_id, enabled=self.debug)
        with collect_metrics() as metrics:
            with use_trace(trace):
                state = self._run(source_path, case_index, evidence_dir, run_id, expected_source_hash, trace,
                                  scope, resource_plan)
        state['run']['metrics'] = metrics.snapshot()
        try:
            store = JsonRunStore(evidence_dir)
            store.write('metrics.json', state['run']['metrics'])
            store.save_state(state)
        except OSError as error:
            state['run']['metrics']['persistence_error'] = type(error).__name__
        return state
        # DEBUG_TRACE_END

    def _run(self, source_path, case_index, evidence_dir, run_id, expected_source_hash, trace, scope, resource_plan):
        state = initial_state(source_path, case_index, run_id)
        services = RunServices(self.assessor, self.data_agent, self.browser,
                               JsonRunStore(evidence_dir), run_id, expected_source_hash, trace, scope, resource_plan)
        debug_event('run.start', '开始执行单条用例', {'source_path': str(source_path), 'case_index': case_index,
                    'artifacts_dir': str(evidence_dir)}, source='workflow/runner.py · GraphOrchestrator.run')  # DEBUG_TRACE
        try:
            for snapshot in build_graph(services).stream(state, {'recursion_limit': 16}, stream_mode='values'):
                state = copy.deepcopy(snapshot)
                services.store.save_state(state)
        except Exception as error:
            debug_exception('图执行中断', error, source='workflow/runner.py')  # DEBUG_TRACE
            state['issues'] = issue(state, 'REPORT', 'GRAPH_INTERRUPTED',
                                    '图执行或状态保存中断（%s）' % type(error).__name__)
        finally:
            try:
                if not services.cleaned:
                    debug_event('route', '进入 finally 清理兜底', {'from': '异常中断', 'to': 'cleanup'}, source='workflow/runner.py')  # DEBUG_TRACE
                    state.update(tracked_node('cleanup', traced_node('cleanup', partial(cleanup, services=services), services, 'report'))(state))  # DEBUG_TRACE
            finally:
                if scope is not None:
                    scope.after_case(state)
            state['final_result'] = final_result(state)
            try:
                services.store.save_state(state)
            except Exception:
                state['issues'] = issue(state, 'REPORT', 'STATE_SAVE_FAILED', '最终 State 保存失败')
                state['final_result'] = final_result(state)
            debug_event('run.end', '用例结束', {'final_result': state['final_result'],
                        'cleanup_result': state['cleanup_result'], 'issues': state['issues'],
                        'debug_log_failed': trace.failed}, status=state['final_result']['status'],
                        source='workflow/runner.py')  # DEBUG_TRACE
        return state
