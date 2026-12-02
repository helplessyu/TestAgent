"""Tester Army owns the agent loop; Python owns the run and its cleanup."""
import json
import os
import shutil
import subprocess
from dataclasses import asdict
from pathlib import Path

from config import _settings, load_browser_config, load_deepseek_config
from exceptions import IntegrationNotConfigured
from runtime.state_store import write_json
from runtime.case_pages import validate_case_page
from schemas import BrowserResult
from tools.origin_proxy import OriginProxy
from contracts.browser import expectation_items, validate_checks
from tools.testerarmy_screenshots import collect_screenshots


def result_from_run(case, context, returncode, environment=None):
    directory = context.evidence_dir / 'testerarmy'
    try:
        report_path = directory / 'output' / 'report.json'
        run = json.loads(report_path.read_text(encoding='utf-8'))['run']
        selected = [item for item in run.get('results', []) if item.get('selected')]
        if (len(selected) != 1 or selected[0].get('file') != 'scenario.e2e.ts'
                or selected[0].get('titlePath') != [case.case_id]):
            raise ValueError('Native test identity mismatch')
        screenshots = collect_screenshots(directory, context, selected[0])
        screenshot_paths = tuple(item['path'] for item in screenshots)
        def verify_page(evidence):
            if environment is not None:
                validate_case_page(environment, context, evidence.get('page_url') or '',
                                   environment.ensure()['app']['baseUrl'])

        preparation_path = directory / 'preparation.json'
        preparation = json.loads(preparation_path.read_text(encoding='utf-8'))
        if (any(preparation.get(key) != value for key, value in {
                'run_id': context.run_id, 'case_id': case.case_id,
                'source_hash': context.source_hash}.items())
                or preparation.get('status') not in {'READY', 'FAIL'}
                or not isinstance(preparation.get('observed'), str) or not preparation['observed'].strip()):
            raise ValueError('Preparation identity or result mismatch')
        if preparation['status'] == 'FAIL':
            return BrowserResult('FAIL', '前置准备未完成：' + preparation['observed'],
                                 (str(preparation_path), str(report_path), *screenshot_paths))
        if not preparation.get('observation'):
            raise ValueError('Preparation evidence missing')
        verify_page(preparation)
        payload = json.loads((directory / 'checks.json').read_text(encoding='utf-8'))
        if any(payload.get(key) != value for key, value in {
                'run_id': context.run_id, 'case_id': case.case_id,
                'source_hash': context.source_hash}.items()):
            raise ValueError('Result identity mismatch')
        checks = payload['checks']
        for check in checks:
            references = []
            for reference in check['evidence_refs']:
                path = (directory / reference).resolve()
                if not path.is_relative_to(directory.resolve()) or not path.is_file():
                    raise ValueError('Invalid native evidence')
                references.append(str(path))
            if environment is not None and check['status'] == 'PASS':
                evidence = json.loads(Path(references[-1]).read_text(encoding='utf-8')) if references else {}
                try:
                    verify_page(evidence)
                except ValueError as error:
                    check.update(status='FAIL', confirmed=False, observed=str(error))
            check['evidence_refs'] = references + [item['path'] for item in screenshots
                if item.get('expectation_index') == check.get('expectation_index')]
        passed = (returncode == 0 and not run.get('errors') and run.get('exitCode') == 0
                  and run.get('status') == 'passed' and selected[0].get('status') == 'passed')
        summary = 'Tester Army 原生报告：{}（退出码 {}）'.format(run.get('status'), returncode)
        if run.get('errors'):
            summary = 'Tester Army 执行失败，详见原生报告（退出码 {}）'.format(returncode)
        result = BrowserResult('PASS' if passed else 'FAIL', summary,
                               (str(report_path), *screenshot_paths), tuple(checks))
        verdict, checks = validate_checks(case, result, context.evidence_dir)
        if passed and verdict == 'FAIL':
            summary = next(check['observed'] for check in checks if check['status'] == 'FAIL')
        return BrowserResult(verdict, summary, result.evidence, tuple(checks))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return BrowserResult('FAIL', 'Tester Army 报告缺失、身份不符或结果格式不合法')


class TesterArmyBrowser:

    def __init__(self, environment, headed=False):
        self.environment = environment
        self.headed = headed
        self.process = None

    def _runtime(self):
        settings = _settings()
        home = Path(settings.get('TESTERARMY_HOME', str(
            Path(__file__).resolve().parents[2] / 'testerarmy_e2e'))).resolve()
        cli = home / 'node_modules' / 'e2e' / 'dist' / 'cli' / 'bin.js'
        node = shutil.which('node')
        if not node or not cli.is_file():
            raise IntegrationNotConfigured('需要 Node.js 和 Tester Army 依赖；设置 TESTERARMY_HOME')
        model = load_deepseek_config()
        if not model.api_key:
            raise IntegrationNotConfigured('Tester Army 需要直连模型的 DEEPSEEK_API_KEY')
        return home, cli, node, model

    def supports(self, case):
        self._runtime()
        self.environment.ensure()
        return bool(case.steps.strip() and expectation_items(case.expected))

    def execute(self, case, context, test_data=None):
        home, cli, node, model = self._runtime()
        budget = load_browser_config()
        state = self.environment.ensure()
        directory = context.evidence_dir / 'testerarmy'
        directory.mkdir(parents=True, exist_ok=False)
        templates = Path(__file__).resolve().parent / 'testerarmy'
        for name in ('e2e.config.ts', 'scenario.e2e.ts', 'screenshots.ts'):
            shutil.copyfile(templates / name, directory / name)
        write_json({'private': True, 'type': 'module', 'name': 'scenario-testerarmy'},
                   directory / 'package.json')
        write_json({
            'run_id': context.run_id, 'source_hash': context.source_hash,
            'case_id': case.case_id, 'case': asdict(case),
            'expected': expectation_items(case.expected), 'test_data': test_data or {},
        }, directory / 'input.json')
        proxy, stopped = None, True
        errors = []
        try:
            self.environment.resources.acquire(context)
            proxy = OriginProxy(state['app']['baseUrl'])
            allowed = {'PATH', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'TEMP', 'TMP',
                       'LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME'}
            child_env = {key: value for key, value in os.environ.items() if key.upper() in allowed}
            child_env.update({
                'TESTERARMY_HOME': str(home), 'TESTERARMY_URL': state['app']['baseUrl'],
                'TESTERARMY_PROXY': proxy.url,
                'TESTERARMY_USERNAME': state['app']['username'],
                'TESTERARMY_PASSWORD': state['app']['password'],
                'TESTERARMY_MODEL_KEY': model.api_key,
                'TESTERARMY_MODEL_URL': model.base_url,
                'TESTERARMY_MODEL': model.model,
                'TESTERARMY_TIMEOUT_MS': str(int(budget.timeout * 1000)),
                'TESTERARMY_MAX_STEPS': str(budget.max_turns),
                'TESTERARMY_HEADED': '1' if self.headed else '0',
                'PLAYWRIGHT_BROWSERS_PATH': str(home / '.browsers'),
                'DO_NOT_TRACK': '1',
            })
            args = [node, str(cli), 'run', '--config', 'e2e.config.ts',
                    '--workers', '1', '--retries', '0', '--no-cache', '--trace', 'on']
            with (directory / 'console.txt').open('w', encoding='utf-8') as log:
                self.process = subprocess.Popen(args, cwd=directory, env=child_env,
                                                stdout=log, stderr=subprocess.STDOUT,
                                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
                stopped = False
                try:
                    code = self.process.wait(timeout=budget.timeout + 90)
                    started = (directory / 'browser-started.json').exists()
                    stopped = not started or (directory / 'browser-closed.json').is_file()
                except subprocess.TimeoutExpired:
                    stopped = self._terminate()
                    return BrowserResult('FAIL', 'Tester Army 超时；已请求停止原生运行进程')
            return result_from_run(case, context, code, self.environment)
        finally:
            if self.process is not None and self.process.poll() is None:
                stopped = self._terminate()
            if proxy is not None:
                try:
                    proxy.close()
                except Exception as error:
                    stopped = False
                    errors.append({'phase': 'proxy_stop', 'error': type(error).__name__})
            write_json({'run_id': context.run_id, 'case_id': case.case_id,
                        'worker_stopped': stopped,
                        'cleanup_status': 'CLEAN' if stopped and not errors else 'DIRTY',
                        'cleanup_scope': 'browser_process_and_proxy',
                        'data_rollback': 'NOT_PERFORMED_DIRECT_MODE',
                        'errors': errors}, context.evidence_dir / 'browser-cleanup.json')

    def _terminate(self):
        if self.process is None:
            return True
        try:
            if os.name == 'nt':
                result = subprocess.run(['taskkill', '/PID', str(self.process.pid), '/T', '/F'],
                                        capture_output=True, timeout=15,
                                        creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode:
                    return False
            else:
                # Non-Windows support needs an explicit process-group launcher.
                self.process.kill()
                return False
            self.process.wait(timeout=15)
            return True
        except (OSError, subprocess.TimeoutExpired):
            return False

    def stop(self, context):
        path = context.evidence_dir / 'browser-cleanup.json'
        if not path.is_file():
            return False
        record = json.loads(path.read_text(encoding='utf-8'))
        return (record.get('run_id') == context.run_id and record.get('case_id') == context.case_id
                and record.get('worker_stopped') is True)

    def release(self, context):
        self.environment.resources.release(context)
