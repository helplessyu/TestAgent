"""Shared agent-browser command validation for planning and formal execution."""
import hashlib
import json
from pathlib import Path
import time
from urllib.parse import urljoin
from uuid import uuid4

from runtime.case_pages import validate_case_page
from runtime.state_store import write_json
from tools.origin_proxy import origin


class BrowserCLI:
    def _output_evidence(self, prefix, args, output):
        path = self.directory / (prefix + '-' + uuid4().hex + '.json')
        write_json({'command': args, 'output': output,
                    'sha256': hashlib.sha256(output.encode('utf-8')).hexdigest()}, path)
        return str(path.resolve())

    def _core_guide(self, args, output, *, model_output=None):
        self.provenance['core_guide_sha256'] = hashlib.sha256(output.encode('utf-8')).hexdigest()
        record = {'command': args, 'output': output, 'sha256': self.provenance['core_guide_sha256']}
        if model_output is not None:
            record['model_output'] = model_output
            self.provenance['model_guide_sha256'] = hashlib.sha256(model_output.encode('utf-8')).hexdigest()
            record['model_sha256'] = self.provenance['model_guide_sha256']
        write_json(record, self.directory / 'core-guide.json')
        value = output if model_output is None else model_output
        return {'output': value[:65000], 'truncated': len(value) > 65000}

    def _check_page_source(self, url):
        validate_case_page(self.environment, self.context, url, self.tools.browser.state['app']['baseUrl'])

    def _cli(self, args):
        if (not isinstance(args, list) or not 1 <= len(args) <= 30
                or any(not isinstance(value, str) or '\x00' in value
                       or len(value) > (40000 if args[0] == 'upload' and index == 2 else 8000)
                       for index, value in enumerate(args))):
            raise ValueError('需要 agent-browser CLI 参数数组')
        forbidden = {'--session', '--namespace', '--cdp', '--auto-connect', '--profile', '--proxy',
                     '--headers', '--state', '--engine', '--restore', '--user-agent', '--extension',
                     '--proxy-bypass', '--allowed-domains', '--config', '--executable-path'}
        if any(value.split('=', 1)[0] in forbidden for value in args):
            raise ValueError('浏览器会话和边界由宿主固定')
        command = args[0]
        options = {'--json'} | {
            'snapshot': {'-i', '--interactive', '-c', '--compact', '-d', '--depth', '-s', '--selector'},
            'click': {'--new-tab', '--force', '--button', '--click-count'},
            'dblclick': {'--force', '--button'},
            'drag': {'--human'},
            'find': {'--name', '--exact'},
            'get': {'--exact'},
            'wait': {'--text', '--url', '--load', '--timeout'},
            'scroll': {'--selector', '-s'},
            'screenshot': {'--full', '--annotate', '--if-changed'},
            'skills': {'--full'},
            'network': {'--filter'},
        }.get(command, set())
        if any(value.startswith('-') and not value[1:].replace('.', '', 1).isdigit()
               and value.split('=', 1)[0] not in options for value in args[1:]):
            raise ValueError('未开放的命令选项；会话配置和脚本执行不能通过 CLI 参数改变')
        if command == 'skills':
            if args not in [['skills', 'get', 'core'], ['skills', 'get', 'core', '--full']]:
                raise ValueError('仅加载当前浏览器任务的现成 core 指南')
        elif command == 'network':
            args = [value for value in args if value != '--json']
            if not (args == ['network', 'requests']
                    or (len(args) == 4 and args[1:3] == ['requests', '--filter']
                        and args[3] and not args[3].startswith('-'))
                    or (len(args) == 3 and args[1] == 'request'
                        and args[2] and not args[2].startswith('-'))):
                raise ValueError('网络工具仅允许查看 requests 或 request；不能拦截或模拟响应')
            # Human-readable request detail contains only its URL; JSON includes the response body.
            args = [*args, '--json']
        elif command in {'open', 'goto'}:
            if len(args) != 2:
                raise ValueError('导航只接受当前站点 URL')
            base = self.tools.browser.state['app']['baseUrl']
            target = urljoin(base + '/', args[1])
            if origin(target) != origin(base):
                raise ValueError('只能导航当前测试站点')
            self._check_page_source(target)
            args = ['open', target]
        elif command == 'screenshot':
            options = [value for value in args[1:] if value.startswith('--')]
            if any(value not in {'--full', '--annotate', '--if-changed'} for value in options):
                raise ValueError('未开放的截图参数')
            paths = [value for value in args[1:] if not value.startswith('--')]
            if len(paths) > 1:
                raise ValueError('截图路径无效')
            path = Path(paths[0]) if paths else self.context.evidence_dir / ('cli-shot-%d.png' % time.time_ns())
            path = (path if path.is_absolute() else self.context.evidence_dir / path).resolve()
            if not path.is_relative_to(self.context.evidence_dir.resolve()) or path.suffix.lower() != '.png':
                raise ValueError('截图只能保存在本轮证据目录')
            if path.exists():
                raise ValueError('不能覆盖已存在的证据文件')
            shots = self.directory / 'cli-screenshots'
            shots.mkdir(exist_ok=True)
            path = shots / (uuid4().hex + '.png')
            args = ['screenshot', str(path), *options]
        elif command == 'download':
            if (len(args) != 2 or not args[1].strip() or args[1].startswith('-')
                    or getattr(self, 'phase', None) != 'execution'):
                raise ValueError('download 仅在正式执行时接受一个触发下载的控件目标；保存路径由宿主固定')
            from tools.browser_download import capture_download
            self.tools.ensure_browser()
            result = capture_download(self.tools.browser, args[1], self.context.evidence_dir, self.budget.snapshot_chars)
            self.file_evidence = [*getattr(self, 'file_evidence', []), result['file_ref'], result['evidence_ref']]
            return result
        elif command == 'upload':
            if (len(args) != 3 or not args[1].strip() or args[1].startswith('-')
                    or getattr(self, 'phase', None) != 'execution'):
                raise ValueError('upload 仅在正式执行时接受目标和夹具 JSON 声明；不能指定宿主路径')
            from tools.browser_upload import create_upload, select_upload
            path, manifest, record = create_upload(self.context.evidence_dir, args[2])
            self.file_evidence = [*getattr(self, 'file_evidence', []), str(path), str(manifest)]
            self.tools.ensure_browser()
            return select_upload(self.tools.browser, args[1], path, manifest, record)
        elif command == 'tab' and len(args) > 1 and args[1] == 'new':
            if len(args) != 3 or origin(args[2]) != origin(self.tools.browser.state['app']['baseUrl']):
                raise ValueError('新标签页只能使用当前测试站点')
            self._check_page_source(args[2])
        elif command == 'drag':
            targets = [value for value in args[1:] if value not in {'--json', '--human'}]
            if len(targets) != 2 or any(not value.strip() or value.startswith('-') for value in targets):
                raise ValueError('drag 需要源目标和放置目标两个参数')
        elif command not in {'snapshot', 'click', 'dblclick', 'hover', 'focus', 'fill', 'type', 'select',
                             'check', 'uncheck', 'press', 'scroll', 'wait', 'get', 'is', 'find', 'mouse',
                             'keyboard', 'back', 'forward', 'reload', 'tab', 'frame', 'dialog', 'errors', 'console'}:
            raise ValueError('未开放的 agent-browser 命令')
        if command != 'skills' and hasattr(self.tools, 'ensure_browser'):
            self.tools.ensure_browser()
        output = self.tools.browser.command(*args)
        if command == 'skills':
            guide = Path(__file__).resolve().parents[1] / 'prompts/browser_core_guide.txt'
            return self._core_guide(args, output, model_output=guide.read_text(encoding='utf-8'))
        evidence = {}
        if args[:2] == ['network', 'requests']:
            evidence['evidence_ref'] = self._output_evidence('network-requests', args, output)
            value = json.loads(output)
            if value.get('success') is True:
                data = value.get('data')
                if (not isinstance(data, dict) or not isinstance(data.get('requests'), list)
                        or any(not isinstance(item, dict) for item in data['requests'])):
                    raise ValueError('无法识别 network requests 返回结构，请查看完整证据')
                value['data'] = {**{key: item for key, item in data.items() if key != 'lifecycle'},
                    'requests': [{key: item.get(key) for key in
                        ('requestId', 'method', 'status', 'url', 'resourceType')} for item in data['requests']]}
                output = json.dumps(value, ensure_ascii=False)
        maximum = self.budget.snapshot_chars
        positional = [value for value in args if not value.startswith('-')]
        if positional[:2] == ['get', 'html']:
            evidence.update(evidence_ref=self._output_evidence('html', args, output), total_chars=len(output))
            maximum = min(maximum, 6000)
            if len(output) > maximum:
                evidence['guidance'] = ('仅返回 HTML 原文片段，请缩小局部选择器后继续 get html，或用 get attr/get text '
                                        '核查所需事实。不能据截断内容认定目标不存在；evidence_ref 仅供留证和人工复核。')
        state = self.tools.status() if hasattr(self.tools, 'status') else None
        return {'output': output[:maximum], 'truncated': len(output) > maximum, **evidence,
                **({'browser_state': state} if isinstance(state, dict) else {})}

