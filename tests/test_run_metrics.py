import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from contextlib import contextmanager
import unittest
from unittest.mock import patch

from runtime import metrics
from tools.http_client import HttpClient


@contextmanager
def response_bytes(data, content_type='application/json'):
    response = io.BytesIO(data)
    response.headers = {'Content-Type': content_type}
    yield response


class MetricsTests(unittest.TestCase):
    def test_http_usage_and_failures_are_counted_without_debug(self):
        client = HttpClient('DeepSeek', 'https://not-used.invalid')
        valid = {'choices': [{'finish_reason': 'stop', 'message': {'content': '{}'}}],
                 'usage': {'prompt_tokens': 100, 'completion_tokens': 10, 'total_tokens': 110,
                           'prompt_tokens_details': {'cached_tokens': 40}}}
        with metrics.collect_metrics() as tracker:
            with patch.object(client, '_bounded_open', return_value=response_bytes(json.dumps(valid).encode())):
                client.json('/chat/completions', {'model': 'test-model'})
            with patch.object(client, '_bounded_open', side_effect=TimeoutError('network')):
                with self.assertRaises(Exception):
                    client.json('/chat/completions', {'model': 'test-model'})
            with patch.object(client, '_bounded_open', return_value=response_bytes(b'{}')):
                client.json('/api/connection/list')
        usage = tracker.snapshot()['model_usage']
        self.assertEqual(usage['requests'], 2)
        self.assertEqual(usage['total_tokens'], 110)
        self.assertEqual(usage['prompt_cache_hit_tokens'], 40)
        self.assertEqual(usage['prompt_cache_miss_tokens'], 60)
        self.assertEqual(usage['requests_without_usage'], 1)
        self.assertEqual(usage['failed_requests'], 1)
        self.assertFalse(usage['usage_complete'])

    def test_stage_duration_and_usage_survive_exception(self):
        def work():
            call = metrics.start_model_request('DeepSeek', 'test-model')
            metrics.observe_usage(call, {'prompt_tokens': 7, 'completion_tokens': 2})
            metrics.finish_model_request(call)
            raise ValueError('failure')
        with metrics.collect_metrics() as tracker:
            with self.assertRaises(ValueError):
                metrics.tracked_node('assess', work)()
        summary = tracker.snapshot()
        self.assertGreaterEqual(summary['duration_seconds'], 0)
        self.assertGreaterEqual(summary['stage_timings']['assess'], 0)
        self.assertEqual(summary['by_stage']['assess']['total_tokens'], 9)
        self.assertIsNotNone(summary['started_at'])
        self.assertIsNotNone(summary['ended_at'])

    def test_partial_zero_and_unknown_usage_stay_distinct(self):
        with metrics.collect_metrics() as tracker:
            for usage in [{'prompt_tokens': 0, 'completion_tokens': 0}, {'total_tokens': 12}, None]:
                call = metrics.start_model_request('test', None)
                metrics.observe_usage(call, usage)
                metrics.finish_model_request(call)
        value = tracker.snapshot()['model_usage']
        self.assertEqual(value['total_tokens'], 12)
        self.assertEqual(value['requests_with_complete_usage'], 1)
        self.assertEqual(value['requests_with_partial_usage'], 1)
        self.assertEqual(value['requests_without_usage'], 1)
        self.assertEqual(value['field_coverage']['prompt_tokens'], 1)

    def test_incremental_stream_fields_derive_totals_from_latest_values(self):
        with metrics.collect_metrics() as tracker:
            call = metrics.start_model_request('test', None)
            metrics.observe_usage(call, {'prompt_tokens': 10, 'completion_tokens': 1,
                                         'prompt_cache_hit_tokens': 3})
            metrics.observe_usage(call, {'prompt_tokens': 20, 'completion_tokens': 2,
                                         'prompt_cache_hit_tokens': 5})
            metrics.finish_model_request(call)
        value = tracker.snapshot()['model_usage']
        self.assertEqual(value['total_tokens'], 22)
        self.assertEqual(value['prompt_cache_miss_tokens'], 15)

    def test_changed_cumulative_sources_invalidate_previous_explicit_totals(self):
        with metrics.collect_metrics() as tracker:
            call = metrics.start_model_request('test', None)
            metrics.observe_usage(call, {'prompt_tokens': 10, 'completion_tokens': 1,
                                         'total_tokens': 11, 'prompt_cache_hit_tokens': 3,
                                         'prompt_cache_miss_tokens': 7})
            metrics.observe_usage(call, {'prompt_tokens': 20, 'completion_tokens': 2,
                                         'prompt_cache_hit_tokens': 5})
            metrics.finish_model_request(call)
        usage = tracker.snapshot()['model_usage']
        self.assertEqual(usage['total_tokens'], 22)
        self.assertEqual(usage['prompt_cache_miss_tokens'], 15)

    def test_graph_records_case_metrics_with_debug_disabled(self):
        from schemas import Assessment, BrowserResult, Decision
        from parsers.markdown_parser import read_scenario
        from workflow.runner import GraphOrchestrator

        class Assessor:
            def assess(self, case):
                call = metrics.start_model_request('test-provider', 'offline')
                metrics.observe_usage(call, {'prompt_tokens': 17, 'completion_tokens': 3})
                metrics.finish_model_request(call)
                return Assessment(Decision.YES, Decision.NO, 'offline fixture')

        class Browser:
            def supports(self, case):
                return True

            def execute(self, case, context, test_data=None):
                evidence = context.evidence_dir / 'observed.txt'
                evidence.write_text('button enabled', encoding='utf-8')
                cleanup = context.evidence_dir / 'browser-cleanup.json'
                cleanup.write_text(json.dumps({'run_id': context.run_id, 'case_id': case.case_id,
                                               'worker_stopped': True, 'cleanup_status': 'CLEAN'}), encoding='utf-8')
                return BrowserResult('PASS', 'observed enabled', (str(evidence),), (
                    {'expectation_index': 1, 'status': 'PASS', 'observed': 'button enabled',
                     'evidence_refs': [str(evidence)]},))

            def stop(self, context):
                return True

            def release(self, context):
                pass

        with TemporaryDirectory() as directory:
            source = Path(directory) / 'case.md'
            source.write_text('# Test\n功能点编码: test\n## 用例列表\n### case\n步骤:\n1. read\n预期:\n1. button enabled\n', encoding='utf-8')
            document = read_scenario(source)
            output = Path(directory) / 'evidence'
            result = GraphOrchestrator(Assessor(), None, Browser(), debug=False).run_case(
                document.cases[0], output, document)
            self.assertEqual(result.status, 'PASS')
            self.assertEqual(result.metrics['model_usage']['total_tokens'], 20)
            self.assertEqual(result.metrics['by_stage']['assess']['total_tokens'], 20)
            self.assertIn('cleanup', result.metrics['stage_timings'])
            self.assertTrue((output / 'metrics.json').is_file())
            self.assertFalse((output / 'debug-trace.jsonl').exists())

    def test_report_has_totals_stage_rows_and_unknown_coverage(self):
        from runtime.report import RunReport
        from schemas import Assessment, CaseResult, ScenarioCase, ScenarioDocument
        from parsers.scenario_source import ScenarioSource
        case = ScenarioCase('case-1', 'scenario', 'test', 'ready', 'read', 'ok')
        doc = ScenarioDocument('source.md', 'hash', 'scenario', 'test', (case,))
        with TemporaryDirectory() as directory:
            report = RunReport(ScenarioSource(Path(directory)), debug=False)
            report.start_document(doc)
            result = CaseResult(case, 'run-1', Assessment(), status='FAIL')
            with metrics.collect_metrics() as tracker:
                metrics.tracked_node('assess', lambda: metrics.start_model_request('<test>', None))()
            result.metrics = tracker.snapshot()
            result.metrics['duration_seconds'] = 2
            result.metrics['stage_timings']['assess'] = 1
            report.add_result(result)
            output = Path(directory) / 'report.json'
            report.checkpoint(output)
            self.assertEqual(json.loads(output.read_text())['metrics']['model_usage']['requests_without_usage'], 1)
            report.save(output)
            content = output.with_suffix('.html').read_text(encoding='utf-8')
            for text in ['运行耗时', '已记录 Token', '未返回用量', '自动化评估', '耗时与模型用量', '输入 Token', '输出 Token']:
                self.assertIn(text, content)
            self.assertNotIn('<test>', content)
            self.assertEqual(report.data['metrics']['case_duration_seconds'], 2)
            self.assertEqual(report.data['documents'][0]['metrics']['model_usage']['requests'], 1)
            self.assertEqual(report.data['metrics']['model_usage']['requests_with_complete_usage'], 0)

    def test_legacy_missing_metrics_are_not_presented_as_zero_cost(self):
        value = metrics.aggregate_metrics([None])
        self.assertEqual(value['unmetered_cases'], 1)
        self.assertFalse(value['model_usage']['usage_complete'])


if __name__ == '__main__':
    unittest.main()
