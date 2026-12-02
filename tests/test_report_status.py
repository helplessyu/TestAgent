import json
from dataclasses import asdict
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from parsers.scenario_source import ScenarioSource
from runtime.report import RunReport
from schemas import Assessment, BrowserResult, CaseResult, ScenarioCase, ScenarioDocument


class ReportStatusTests(unittest.TestCase):
    def test_failed_document_does_not_halt_later_documents(self):
        with TemporaryDirectory() as directory:
            case, report = self.make_report(directory)
            report.add_result(CaseResult(case, 'failed', Assessment(), status='FAIL', cleanup_status='CLEAN'))
            report.finish_document({'status': 'FAIL', 'cleanup_status': 'CLEAN'})
            self.assertFalse(report.halted)
            self.assertEqual(report.save(Path(directory) / 'report.json'), 1)

    def make_report(self, directory):
        case = ScenarioCase('case#1', 'case', 'sample', 'ready', 'read', '1. visible')
        document = ScenarioDocument('source.md', 'hash', 'case', 'sample', (case,))
        report = RunReport(ScenarioSource(Path(directory)))
        report.start_document(document)
        return case, report

    def test_all_unsuccessful_outcomes_are_failed_with_reasons_and_raw_state_preserved(self):
        with TemporaryDirectory() as tmp:
            case, report = self.make_report(tmp)
            originals = []
            for status in ('FAIL', 'BLOCKED', 'ERROR', 'PASS'):
                result = CaseResult(case, 'run-' + status, Assessment(), status=status,
                    error=None if status == 'PASS' else 'specific reason ' + status,
                    graph_state={'final_result': {'status': status}})
                result.browser_result = BrowserResult(status, 'actual observation', (), (
                    {'status': status, 'passed': status == 'PASS', 'observation': 'actual evidence'},))
                originals.append((result, asdict(result)))
                report.add_result(result)
            output = Path(tmp) / 'report.json'
            self.assertEqual(report.save(output), 1)
            saved = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual([item['status'] for item in saved['documents'][0]['cases']],
                             ['FAIL', 'FAIL', 'FAIL', 'PASS'])
            self.assertEqual(saved['summary']['failed'], 3)
            self.assertEqual(saved['summary']['passed'], 1)
            self.assertNotIn('blocked', saved['summary'])
            self.assertNotIn('errors', saved['summary'])
            for item, (original, before) in zip(saved['documents'][0]['cases'], originals):
                self.assertEqual(item['graph_state'], before['graph_state'])
                self.assertEqual(item['error'], before['error'])
                self.assertEqual(item['browser_result']['status'], item['status'])
                self.assertEqual(item['browser_result']['checks'][0]['status'], item['status'])
                self.assertEqual(asdict(original), before)

    def test_html_shows_original_preconditions_and_case_data(self):
        from runtime.html_report import write_html
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            case_dir = root / 'evidence'
            case_dir.mkdir()
            (case_dir / 'setup-execution.json').write_text('{}', encoding='utf-8')
            case = {'run_id': 'case-run', 'case': {'case_id': 'case#1', 'preconditions': '前置条件原文'},
                    'status': 'PASS', 'artifacts_dir': str(case_dir),
                    'graph_state': {'data_result': {'status': 'READY', 'test_data': {
                        'created_row_count': 1, 'resources': {'tasks': [
                            {'name': '<task>', 'dueDate': None, 'api_key': 'synthetic-api-value'}]}}}}}
            output = root / 'report.html'
            write_html({'documents': [{'title': 'Case data', 'cases': [case],
                'document_run': {'status': 'PASS', 'mode': 'sandbox', 'cleanup_status': 'CLEAN'}}]}, output)
            content = output.read_text(encoding='utf-8')
            for text in ['前置条件原文', '沙箱与清理记录', 'Text2SQL · 本用例', '已核对 1 条',
                         '&lt;task&gt;', '<th scope="col">dueDate</th>', '<td>null</td>']:
                self.assertIn(text, content)
            self.assertIn('synthetic-api-value', content)
            self.assertNotIn('场景共享', content)


    def test_html_retains_scenario_preconditions_when_sandbox_fails_before_cases(self):
        with TemporaryDirectory() as tmp:
            _, report = self.make_report(tmp)
            report.finish_document({'mode': 'sandbox', 'status': 'FAIL', 'reason': '沙箱准备失败'})
            output = Path(tmp) / 'report.json'
            self.assertEqual(report.save(output), 1)
            saved = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(saved['documents'][0]['source_preconditions'], ['ready'])
            page = output.with_suffix('.html').read_text(encoding='utf-8')
            self.assertIn('<h3>原始前置条件</h3><pre>ready</pre>', page)
            self.assertIn('沙箱准备失败', page)
            self.assertNotIn('实际创建了', page)

    def test_previously_blocked_case_returns_failure_exit_code(self):
        with TemporaryDirectory() as tmp:
            case, report = self.make_report(tmp)
            report.add_result(CaseResult(case, 'run', Assessment(), status='BLOCKED', error='mailbox unavailable'))
            self.assertEqual(report.save(Path(tmp) / 'report.json'), 1)
            self.assertEqual(report.data['summary']['failed'], 1)
            page = (Path(tmp) / 'report.html').read_text(encoding='utf-8')
            checks = page.split('data-panel="checks"', 1)[1].split('</section>', 1)[0]
            self.assertIn('badge FAIL', checks)
            self.assertIn('此项未完成核验', checks)

    def test_dirty_cleanup_does_not_halt_batch_and_browser_failure_has_a_reason(self):
        with TemporaryDirectory() as tmp:
            case, report = self.make_report(tmp)
            result = CaseResult(case, 'run', Assessment(), status='FAIL',
                                browser_result=BrowserResult('FAIL', 'expected row was not shown'))
            report.add_result(result)
            entry = report.data['documents'][0]['cases'][0]
            self.assertEqual(entry['error'], 'expected row was not shown')
            report.add_result(CaseResult(case, 'dirty-run', Assessment(), status='ERROR',
                                        cleanup_status='DIRTY', cleanup_error='remaining owned rows'))
            self.assertFalse(report.halted)
            self.assertEqual(report.data['documents'][0]['cases'][-1]['cleanup_error'], 'remaining owned rows')


if __name__ == '__main__':
    unittest.main()
