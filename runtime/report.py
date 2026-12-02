"""收集执行结果、生成统计、保存报告并返回命令行退出码。"""

import time
from dataclasses import asdict
from pathlib import Path
from runtime.metrics import aggregate_metrics, timestamp
from runtime.state_store import write_json

from parsers.scenario_source import ScenarioSource
from schemas import CaseResult, ScenarioDocument


def report_status(value):
    """Read outcome aliases from reports written by earlier versions."""
    return 'FAIL' if value in ('BLOCKED', 'ERROR', 'UNCERTAIN', 'FAILED') else value


def normalize_report_case(entry):
    """Normalize historical outcomes and attach a reason to failed cases."""
    entry['status'] = report_status(entry.get('status'))
    entry['route'] = report_status(entry.get('route'))
    browser = entry.get('browser_result')
    if browser:
        browser['status'] = report_status(browser.get('status'))
        for check in browser.get('checks', ()):
            check['status'] = report_status(check.get('status'))
    if entry.get('data_plan'):
        entry['data_plan']['status'] = report_status(entry['data_plan'].get('status'))
    if entry['status'] == 'FAIL' and not (entry.get('error') or entry.get('cleanup_error')):
        final = (entry.get('graph_state') or {}).get('final_result') or {}
        entry['error'] = final.get('summary') or (browser or {}).get('observation') or '测试未通过，详见执行记录。'
    return entry


class RunReport:
    def __init__(self, source: ScenarioSource, mode="E2E", debug=False):
        self.data = {
            "mode": mode,
            "documents": [],
            "input_errors": source.input_errors,
            "skipped_files": source.skipped_files,
            "halted": False,
            "debug_enabled": debug,  # DEBUG_TRACE
        }
        self._current_document = None
        self._started = time.monotonic()
        self._started_at = timestamp()

    @property
    def halted(self) -> bool:
        return self.data["halted"]

    def start_document(self, document: ScenarioDocument) -> None:
        self._current_document = {
            "source_path": document.source_path,
            "source_hash": document.source_hash,
            "scenario_id": document.scenario_id,
            "title": document.title,
            "source_preconditions": list(dict.fromkeys(
                case.preconditions for case in document.cases if case.preconditions.strip())),
            "cases": [],
        }
        self.data["documents"].append(self._current_document)

    def add_result(self, result: CaseResult) -> dict:
        if self._current_document is None:
            raise RuntimeError("请先登记场景文档，再添加用例结果")
        entry = normalize_report_case(asdict(result))
        # DEBUG_TRACE_BEGIN: 可删除的报告轨迹索引，不进入业务 State。
        cleanup_ref = ((entry.get('graph_state') or {}).get('cleanup_result') or {}).get('details_ref')
        if cleanup_ref:
            directory = Path(cleanup_ref).parent
            entry['artifacts_dir'] = str(directory)
            if (directory / 'debug-trace.jsonl').is_file():
                entry['debug_trace_ref'] = str(directory / 'debug-trace.jsonl')
        # DEBUG_TRACE_END
        self._current_document["cases"].append(entry)
        return entry

    def finish_document(self, document_run):
        self._current_document['document_run'] = document_run

    def _update_metrics(self, finished=False):
        for document in self.data['documents']:
            values = [case.get('metrics') for case in document['cases']]
            document_metrics = (document.get('document_run') or {}).get('metrics')
            if document_metrics is not None:
                values.append(document_metrics)
            document['metrics'] = aggregate_metrics(values)
        values = [case.get('metrics') for document in self.data['documents'] for case in document['cases']]
        values.extend(document['document_run']['metrics'] for document in self.data['documents']
                      if (document.get('document_run') or {}).get('metrics') is not None)
        self.data['metrics'] = aggregate_metrics(values)
        self.data['metrics'].update(started_at=self._started_at, ended_at=timestamp() if finished else None,
                                    duration_seconds=round(time.monotonic() - self._started, 3),
                                    status='FINISHED' if finished else 'RUNNING')

    def checkpoint(self, output: Path) -> None:
        self._update_metrics()
        write_report(self.data, output)

    def save(self, output: Path) -> int:
        results = [case for document in self.data["documents"] for case in document["cases"]]
        summary = {
            "documents": len(self.data["documents"]),
            "cases": len(results),
            "pending": sum(case["route"] == "PENDING" for case in results),
            "input_errors": len(self.data["input_errors"]),
            "skipped_files": len(self.data["skipped_files"]),
            "passed": sum(case["status"] == "PASS" for case in results),
            "failed": sum(case["status"] == "FAIL" for case in results),
            "failed_scenarios": sum((document.get('document_run') or {}).get('status') == 'FAIL'
                                    or any(case['status'] == 'FAIL' for case in document['cases'])
                                    for document in self.data['documents']),
        }
        self.data["summary"] = summary
        self._update_metrics(finished=True)
        if self.data["mode"] == "E2E":
            from runtime.html_report import write_html
            html_path = output.with_suffix(".html")
            self.data["html_report"] = str(html_path)
            write_html(self.data, html_path)
        write_report(self.data, output)
        print("已读取 {} 个场景、{} 条用例；待判断 {} 条；输入错误 {} 个；跳过非场景文档 {} 个。".format(
            summary["documents"], summary["cases"], summary["pending"],
            summary["input_errors"], summary["skipped_files"],
        ))
        usage = self.data['metrics']['model_usage']
        total = usage['total_tokens'] if usage['field_coverage']['total_tokens'] or usage['requests'] == 0 else '未返回'
        if self.data['metrics']['unmetered_cases'] and not usage['field_coverage']['total_tokens']:
            total = '未记录'
        print('运行耗时：{} 秒；已记录 Token：{}；未返回用量：{} 个请求。'.format(
            self.data['metrics']['duration_seconds'], total, usage['requests_without_usage']))
        print("报告：{}".format(output))
        return 1 if self.data["input_errors"] or summary["failed"] or summary['failed_scenarios'] else 0


def write_report(report: dict, output: Path) -> None:
    write_json(report, output)
