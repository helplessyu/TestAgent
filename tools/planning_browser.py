"""Lazy case-owned browser observations inside a SQL planning session."""
from dataclasses import replace
import json
from pathlib import Path
import time

from config import load_browser_config
from runtime.case_pages import validate_case_page
from tools.browser_cli import BrowserCLI
from tools.browser_session import BrowserSession
from tools.browser_evidence import AgentBrowserEvidence
from adapters import get_platform


class PlanningBrowserProbe(BrowserCLI):
    def __init__(self, environment, context, directory, deadline, *, board_target=None):
        self.environment = environment
        self.context = replace(context, evidence_dir=directory)
        self.directory, self.deadline = directory, deadline
        self.board_target = board_target
        self.budget = load_browser_config()
        self.tools = None
        self.ready = False
        self.provenance = {}

    def run(self, args):
        if not isinstance(args, dict) or set(args) != {'args'} or not isinstance(args['args'], list):
            raise ValueError('browser_cli 需要 args 参数数组')
        if time.monotonic() >= self.deadline:
            raise TimeoutError('浏览器探查共享的数据规划预算已耗尽')
        if not self.provenance.get('core_guide_sha256') and args['args'] not in (
                ['skills', 'get', 'core'], ['skills', 'get', 'core', '--full']):
            raise ValueError('先调用 browser_cli args=["skills","get","core"] 加载指南')
        self.directory.mkdir(parents=True, exist_ok=True)
        if args['args'] in (['skills', 'get', 'core'], ['skills', 'get', 'core', '--full']):
            reader = AgentBrowserEvidence(self.environment.ensure())
            reader.deadline = self.deadline
            try:
                output = reader.command(*args['args'])
            finally:
                reader.close()
            guide = Path(__file__).with_name('opencode_sql') / 'planning_browser_guide.txt'
            result = self._core_guide(args['args'], output, model_output=guide.read_text(encoding='utf-8'))
        else:
            if self.tools is None:
                base = self.environment.ensure()['app']['baseUrl'].rstrip('/')
                target = get_platform(self.environment).probe_page_target(self.environment, self.board_target)
                validate_case_page(self.environment, self.context, target, base)
                self.tools = BrowserSession(self.environment)
                self.tools.start(self.context, self.budget, self.deadline)
                self.tools.set_session('authenticated', user_id=self.environment.ensure()['worker']['user_id'])
                self.tools.browser.command('open', target)
                self.ready = True
            if not self.ready:
                raise RuntimeError('规划浏览器初始化未完成，不能继续页面探查')
            result = self._cli(args['args'])
        record = {'phase': 'data_planning', 'args': args['args'], 'result': result}
        path = self.directory / 'browser-calls.jsonl'
        with path.open('a', encoding='utf-8') as stream:
            stream.write(json.dumps(record, ensure_ascii=False) + '\n')
        return {**result, 'phase': 'data_planning',
                'evidence_ref': result.get('evidence_ref', str(path.resolve()))}

    def close(self):
        if self.tools is None:
            return True
        self.tools.close(self.context)
        return self.tools.stop(self.context) is True
