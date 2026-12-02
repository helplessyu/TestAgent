"""DEBUG_TRACE: 临时开发轨迹模块；--no-debug 关闭，删除点见 README。
只记录公开的最终模型回复/判断依据，不收集模型私有 reasoning。
"""
import json
import sys
import threading
import time
import traceback
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4


_CURRENT = ContextVar('e2e_debug_trace', default=None)
_STAGE = ContextVar('e2e_debug_stage', default='run')
_SINGAPORE = timezone(timedelta(hours=8))


class DebugTrace:
    def __init__(self, directory, run_id, enabled=False):
        self.directory = Path(directory)
        self.path = self.directory / 'debug-trace.jsonl'
        self.run_id = run_id
        self.case_id = None
        self.enabled = enabled
        self.started = time.monotonic()
        self.sequence = 0
        self.failed = False
        self._lock = threading.RLock()

    def emit(self, kind, title, data=None, *, stage=None, status='INFO', source=''):
        if not self.enabled or self.failed:
            return None
        try:
            with self._lock:
                self.sequence += 1
                event = {'seq': self.sequence, 'time': datetime.now(_SINGAPORE).isoformat(timespec='milliseconds'),
                         'elapsed_ms': round((time.monotonic() - self.started) * 1000),
                         'run_id': self.run_id, 'case_id': self.case_id,
                         'stage': stage or _STAGE.get(), 'kind': kind, 'title': title,
                         'status': status, 'source': source, 'data': data or {}}
                self.directory.mkdir(parents=True, exist_ok=True)
                with self.path.open('a', encoding='utf-8', newline='\n') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + '\n')
                prefix = '[DEBUG_TRACE][%04d][%s][%s][%s]' % (self.sequence, event['stage'], kind, status)
                print('\n' + prefix + ' ' + title, flush=True)
                if source:
                    print('代码：' + source, flush=True)
                for key, value in event['data'].items() if isinstance(event['data'], dict) else [('详情', event['data'])]:
                    if isinstance(value, str):
                        print(str(key) + '：\n' + value, flush=True)
                    else:
                        print(str(key) + '：' + json.dumps(value, ensure_ascii=False, indent=2), flush=True)
                return event['seq']
        except Exception as error:
            # 诊断输出失败不能跳过或破坏业务收尾。
            self.failed = True
            try:
                print('[DEBUG_TRACE][WARN] 调试记录已停用：%s；业务及清理流程继续。' % type(error).__name__,
                      file=sys.stderr, flush=True)
            except Exception:
                pass
            return None


@contextmanager
def use_trace(trace, stage=None):
    token = _CURRENT.set(trace)
    stage_token = _STAGE.set(stage) if stage is not None else None
    try:
        yield trace
    finally:
        if stage_token is not None:
            _STAGE.reset(stage_token)
        _CURRENT.reset(token)


def current_trace():
    return _CURRENT.get()


def debug_event(kind, title, data=None, **kwargs):
    trace = current_trace()
    return trace.emit(kind, title, data, **kwargs) if trace is not None else None


def debug_exception(title, error, *, stage=None, source='', data=None):
    details = {'error_type': type(error).__name__, 'code': getattr(error, 'code', None),
               'message': str(error), 'cause': getattr(error, 'cause', None),
               'traceback': ''.join(traceback.TracebackException.from_exception(error, capture_locals=False).format())}
    details.update(data or {})
    return debug_event('error', title, details, stage=stage, source=source, status='FAIL')


def _public_update(update):
    value = dict(update)
    if isinstance(value.get('input'), dict):
        value['input'] = {key: item for key, item in value['input'].items() if key != 'markdown'}
    return value


def _node_status(name, state, update):
    if name == 'report':
        return (update.get('final_result') or {}).get('status', 'PASS')
    added = update.get('issues', [])[len(state.get('issues', [])):]
    if added:
        return 'FAIL'
    if name == 'cleanup':
        result = update.get('cleanup_result') or {}
        return 'FAIL' if 'DIRTY' in (result.get('sql'), result.get('ui')) else 'PASS'
    result = update.get('test_result') or update.get('data_result') or {}
    return 'FAIL' if result.get('status') == 'FAIL' else 'PASS'


def traced_node(name, function, services, next_node=None):
    def invoke(state):
        trace = getattr(services, 'trace', None)
        with use_trace(trace, name):
            if trace is not None:
                trace.case_id = (state.get('input', {}).get('case') or {}).get('case_id', trace.case_id)
            debug_event('node.start', '进入节点：' + name,
                        {'node': name, 'input_state': _public_update(state)}, source='workflow/graph.py → ' + function.func.__module__ + '.' + function.func.__name__)
            started = time.monotonic()
            try:
                update = function(state)
            except BaseException as error:
                debug_exception('节点异常：' + name, error, source=function.func.__module__)
                raise
            if trace is not None:
                trace.case_id = (update.get('input', {}).get('case') or {}).get('case_id', trace.case_id)
            status = _node_status(name, state, update)
            debug_event('node.end', '节点完成：' + name,
                        {'node': name, 'duration_ms': round((time.monotonic() - started) * 1000),
                         'state_update': _public_update(update)}, status=status, source=function.func.__module__)
            if next_node:
                debug_event('route', name + ' → ' + next_node,
                            {'from': name, 'to': next_node, 'reason': '固定流程边'}, source='workflow/graph.py')
            return update
    return invoke


def traced_route(name, decide, trace):
    def route(state):
        with use_trace(trace, name):
            target = decide(state)
            if state.get('issues'):
                reason = '本阶段失败，先收尾：' + '; '.join(item.get('message', '') for item in state['issues'])
            elif name == 'check_capability':
                reason = '工具支持；needs_data=' + str((state.get('decision') or {}).get('needs_data'))
            elif name == 'prepare_data':
                reason = '数据阶段结果=' + str((state.get('data_result') or {}).get('status'))
            elif name == 'assess':
                reason = '自动化判断通过，继续检查工具能力'
            else:
                reason = '原始用例读取及来源校验通过'
            debug_event('route', name + ' → ' + target,
                        {'from': name, 'to': target, 'decision': state.get('decision'),
                         'issues': state.get('issues'), 'reason': reason},
                        source='workflow/graph.py')
            return target
    return route


def model_request(service, path, payload, *, streaming=False):
    trace = current_trace()
    if trace is None or not trace.enabled or trace.failed or not isinstance(payload, dict):
        return None
    request_id = uuid4().hex[:12]
    messages = payload.get('messages', []) if isinstance(payload, dict) else []
    system = payload.get('systemPrompt') or '\n'.join(item.get('content', '') for item in messages if item.get('role') == 'system')
    user = payload.get('input')
    if user is None:
        user = next((item.get('content') for item in reversed(messages) if item.get('role') == 'user'), None)
    parsed = user
    if isinstance(user, str):
        try:
            parsed = json.loads(user)
        except (ValueError, TypeError):
            pass
    debug_event('model.request', service + ' 模型请求',
                {'request_id': request_id, 'service': service, 'endpoint': path,
                 'model': payload.get('model'), 'model_config_id': payload.get('modelConfigId'),
                 'system_prompt': system, 'input': parsed, 'streaming': streaming,
                 'tools_enabled': payload.get('enableTools', False),
                 'request_parameters': {key: payload[key] for key in ('temperature', 'max_tokens', 'maxTokens', 'response_format', 'questionType') if key in payload}},
                source='tools/model_client.py / tools/chat2db_client.py → tools/http_client.py')
    return request_id


def model_response(service, request_id, content, *, usage=None, duration_ms=None, completed=True, completion_reason=None):
    parsed = None
    if isinstance(content, str):
        try:
            parsed = json.loads(content)
        except (ValueError, TypeError):
            pass
    debug_event('model.response', service + ' 模型最终回复',
                {'request_id': request_id, 'content': content, 'parsed': parsed,
                 'usage': usage, 'duration_ms': duration_ms, 'completed': completed, 'completion_reason': completion_reason},
                status='PASS' if completed else 'FAIL', source='tools/http_client.py')
