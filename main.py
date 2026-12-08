"""Batch entry: Markdown → one Graph v1 per case → JSON/HTML reports."""

import sys
from tools.scenario_evaluator import ScenarioEvaluator
from cli import parse_options
from exceptions import IntegrationError, IntegrationNotConfigured
from parsers.scenario_source import ScenarioSource
from runtime.report import RunReport
from runtime.assembly import build_pipeline
from runtime.document_run import document_results
from runtime.state_store import write_json
from runtime.case_checkpoint import CaseCheckpoint, checkpoint_directory, checkpoint_lock, recover_checkpoints


def main() -> int:
    options = parse_options()
    if options.plan_only:
        return run(options)
    try:
        with checkpoint_lock(checkpoint_directory(options) / 'run.lock'):
            if not options.resume and any(checkpoint_directory(options).glob('*.json')):
                raise RuntimeError('已有用例断点，请使用 --resume 或指定新的 --output')
            return run(options)
    except RuntimeError as error:
        print(str(error), file=sys.stderr)
        return 1


def run(options) -> int:
    if sys.version_info < (3, 10):
        raise SystemExit('LangGraph requires Python 3.10+. Run .\\.venv\\Scripts\\python.exe main.py ...')
    scenarios = ScenarioSource(options.source, limit=options.limit)
    if options.resume:
        try:
            recover_checkpoints(options)
        except (Exception, KeyboardInterrupt) as error:
            print('断点恢复未完成，未启动测试：' + str(error), file=sys.stderr)
            return 1
    if options.plan_only:
        document = next(iter(scenarios), None)
        if document is None:
            print(scenarios.input_errors[0]['error'], file=sys.stderr)
            return 1
        try:
            plan = ScenarioEvaluator().build_scenario_plan(document)
            write_json(plan, options.output)
        except (IntegrationError, IntegrationNotConfigured, OSError, ValueError) as error:
            print('场景计划生成失败。' + str(error), file=sys.stderr)
            return 1
        print('场景计划包含 {} 条用例。{}'.format(len(plan['cases']), options.output))
        return 0
    report = RunReport(scenarios, debug=options.debug)  # DEBUG_TRACE
    if options.debug:  # DEBUG_TRACE_BEGIN
        print('[DEBUG_TRACE] 详细调试已开启；--no-debug 可关闭。记录 Prompt、最终回复和判断依据。', flush=True)
    # DEBUG_TRACE_END
    if options.workers > 1:
        from runtime.parallel_run import run_parallel
        run_parallel(scenarios, options, report)
        return report.save(options.output) or int(report.halted)

    pipeline = build_pipeline(options)
    for document in scenarios:
        report.start_document(document)
        scope = pipeline.document_scope(document, options.evidence_dir())
        try:
            with CaseCheckpoint(document, options) as checkpoint:
                if checkpoint.finished:
                    for result in document_results(pipeline, document, options, scope, checkpoint):
                        report.add_result(result)
                    continue
                checkpoint.bind_scope(scope, getattr(pipeline.data_agent, 'environment', None))
                with scope:
                    report.finish_document(scope.record)
                    for result in document_results(pipeline, document, options, scope, checkpoint):
                        entry = report.add_result(result)
                        report.checkpoint(options.output)
                        print("结果：{}；清理：{}".format(entry["status"], entry["cleanup_status"]), flush=True)
                        if entry["error"] or entry["cleanup_error"]:
                            print('原因：' + '; '.join(value for value in (entry["error"], entry["cleanup_error"]) if value), flush=True)
                        if report.halted:
                            break
        except KeyboardInterrupt:
            print('运行已中断，已执行可安全完成的场景收尾。', flush=True)
            report.data['halted'] = True
        except Exception as error:
            scope.record.update(status='FAIL', reason='文档执行失败：' + str(error))
            report.data['halted'] = True
        finally:
            report.finish_document(scope.record)
            report.checkpoint(options.output)
        if report.halted:
            break

    return report.save(options.output)


if __name__ == "__main__":
    raise SystemExit(main())
