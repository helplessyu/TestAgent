"""agent-browser 会话、现场证据及进程收尾；动作协议由执行器提供。"""
import json
from datetime import datetime, timedelta, timezone
import shutil
import time
from urllib.parse import urlsplit

from runtime.state_store import write_json
from exceptions import IntegrationError
from tools.browser_evidence import AgentBrowserEvidence, BrowserCommandError
from tools.origin_proxy import OriginProxy


TRANSIENT_BROWSER_ERRORS = {'BROWSER_COMMAND_TIMEOUT', 'BROWSER_COMMAND_START_FAILED'}


def _safe_error_detail(error):
    if isinstance(error, BrowserCommandError):
        detail = {'code': error.code}
        if error.cause:
            detail['cause'] = error.cause
        return detail
    if isinstance(error, IntegrationError):
        return {'code': error.code}
    return {'error': type(error).__name__}


def _format_failure(reason, detail):
    if not detail:
        return reason
    parts = [detail[key] for key in ('code', 'cause', 'error') if detail.get(key)]
    return f"{reason}: {'; '.join(parts)}" if parts else reason


class BrowserSession:
    def __init__(self, environment, headed=False):
        self.environment = environment
        self.headed = headed
        self.browser = None
        self.config = None
        self.context = None
        self.counter = 0
        self.last_action = None
        self.proxy = None
        self.identities = None
        self.failure = None
        self.failure_detail = None

    @staticmethod
    def available():
        return bool(shutil.which('agent-browser.cmd') or shutil.which('agent-browser'))

    def start(self, context, config, deadline):
        self.context, self.config, self.deadline = context, config, deadline
        self.browser, self.counter, self.last_action = None, 0, None
        self.proxy = None
        self.identities = None
        self.failure = None
        self.failure_detail = None
        env = self.environment
        state = env.ensure()
        env.resources.acquire(context)
        self.proxy = OriginProxy(state['app']['baseUrl'])
        self._new_browser()
        self._save_state('PREPARED')

    def _new_browser(self):
        state = self.environment.ensure()
        self.initialized = False
        self.host_login_user_id = None
        self.browser = AgentBrowserEvidence(state, headed=self.headed)
        from tools.browser_download import download_directory
        self.browser.download_directory = download_directory(self.context.evidence_dir)
        self.browser.proxy = self.proxy.url
        self.browser.command_timeout = self.config.command_timeout
        self.browser.deadline = self.deadline
        self.browser.allowed_domains = urlsplit(state['app']['baseUrl']).hostname

    def _identities(self):
        if self.identities is None:
            from adapters import get_platform
            self.identities = get_platform(self.environment).create_identity(self.environment, self.context)
        return self.identities

    def status(self):
        return {'browser_started': self.browser.started,
                'browser_initialized': self.initialized, 'host_login_user_id': self.host_login_user_id}

    def _save_state(self, phase):
        payload = {'run_id': self.context.run_id, 'case_id': self.context.case_id,
                   'session': self.browser.session, 'phase': phase, **self.status()}
        if self.failure is not None:
            payload['failure'] = self.failure
        if self.failure_detail is not None:
            payload['failure_detail'] = self.failure_detail
        write_json(payload, self.context.evidence_dir / 'browser-state.json')

    def _require_active(self):
        if self.failure is not None:
            raise IntegrationError('agent-browser', 'BROWSER_SESSION_ABORTED',
                                   cause=_format_failure(self.failure, self.failure_detail))

    def _abort(self, reason, *, detail=None):
        self.failure = reason
        self.failure_detail = detail
        self._save_state('ABORTED')
        self._require_active()

    def ensure_browser(self):
        self._require_active()
        if self.initialized:
            return
        for attempt in range(2):
            if time.monotonic() >= self.deadline:
                self._abort('INITIALIZATION_DEADLINE_EXHAUSTED')
            self._save_state('STARTING')
            token = self.environment.resources.browser_owner_token(self.context)
            try:
                self.browser.start(owner_token=token)
            except Exception as error:
                detail = _safe_error_detail(error)
                transient = isinstance(error, IntegrationError) and error.code in TRANSIENT_BROWSER_ERRORS
                if attempt or not transient:
                    self._abort('INITIALIZATION_FAILED', detail=detail)
                try:
                    self.browser.close()
                except Exception as close_error:
                    self._abort('BROWSER_STOP_NOT_CONFIRMED', detail=_safe_error_detail(close_error))
                if time.monotonic() >= self.deadline:
                    self._abort('INITIALIZATION_DEADLINE_EXHAUSTED')
                self._new_browser()
            else:
                self.initialized = True
                self._save_state('READY')
                return

    def set_session(self, mode, *, user_id=None, use_new_password=False):
        self._require_active()
        if mode not in {'anonymous', 'authenticated'} or type(use_new_password) is not bool:
            raise ValueError('无效的浏览器认证模式')
        if mode == 'anonymous' and (user_id is not None or use_new_password):
            raise ValueError('匿名会话不接受账号或密码选项')
        if mode == 'authenticated':
            if not isinstance(user_id, str) or not user_id.isascii() or not user_id.isdecimal():
                raise ValueError('登录需要明确的数字字符串用户 ID')
            self._identities()._owned_user(user_id)  # Validate ownership before touching the browser.
        if self.browser.started:
            try:
                self.browser.close()  # No credential writes before the previous process is confirmed stopped.
            except Exception as close_error:
                self._abort('BROWSER_STOP_NOT_CONFIRMED', detail=_safe_error_detail(close_error))
            self._new_browser()
        self._save_state('STARTING')
        if mode == 'anonymous':
            self.ensure_browser()
        else:
            public = self._identities().prepare(user_id)
            field = 'new_password' if use_new_password else 'password'
            if use_new_password and field not in self.identities.accounts[user_id]:
                raise ValueError('尚未生成新密码')
            password = self.identities.secret(user_id, field)
            state = self.environment.ensure()
            token = self.environment.resources.browser_owner_token(self.context)
            for attempt in range(2):
                self.ensure_browser()
                self.browser.state = {**state, 'app': {**state['app'], 'username': public['username'], 'password': password}}
                try:
                    self.browser.login(owner_token=token)
                except Exception as error:
                    detail = _safe_error_detail(error)
                    transient = isinstance(error, IntegrationError) and error.code in TRANSIENT_BROWSER_ERRORS
                    if attempt or not transient:
                        self._abort('HOST_LOGIN_FAILED', detail=detail)
                    try:
                        self.browser.close()
                    except Exception as close_error:
                        self._abort('BROWSER_STOP_NOT_CONFIRMED', detail=_safe_error_detail(close_error))
                    if time.monotonic() >= self.deadline:
                        self._abort('HOST_LOGIN_FAILED', detail=detail)
                    self._new_browser()
                else:
                    break
            self.initialized = True
            self.identities.login_succeeded(user_id, use_new_password)
            self.host_login_user_id = user_id
            self._save_state('READY')
        return self.status()

    def fill_identity_secret(self, selector, user_id, field):
        self._require_active()
        if not isinstance(selector, str) or not selector or len(selector) > 8000 or '\x00' in selector:
            raise ValueError('无效的密码输入框')
        if not self.browser.started:
            raise ValueError('先打开目标页面，再填写身份密码')
        self.ensure_browser()
        value = self._identities().secret(user_id, field)
        self.browser.fill_secret(selector, value)
        return {'filled': True, 'user_id': user_id, 'browser_state': self.status()}

    def observe(self, selector=None, *, full=False):
        self.ensure_browser()
        self.counter += 1
        command = ['snapshot', '-c']
        if selector is not None:
            if not isinstance(selector, str) or selector.startswith('-') or len(selector) > 8000:
                raise ValueError('快照 selector 无效')
            command += ['-s', selector]
        fallback = {}
        try:
            raw = self.browser.command(*command)
        except BrowserCommandError as error:
            if error.code != 'BROWSER_COMMAND_FAILED':
                raise
            raw = ''
            fallback = {'snapshot_unavailable': True, 'observation_method': 'screenshot_and_page_metadata',
                        'snapshot_error': {'code': error.code, 'cause': error.cause}}
        url = self.browser.command('get', 'url')
        path = self.context.evidence_dir / ('observation-%03d.txt' % self.counter)
        screenshot = path.with_suffix('.png').resolve()
        self.browser.command('screenshot', str(screenshot))
        if not screenshot.is_file() or not screenshot.stat().st_size:
            raise RuntimeError('截图没有生成')
        if fallback:
            text_selector = selector if selector is not None else 'header'
            parts, errors = [], []
            for args in (('get', 'title'), ('get', 'text', text_selector)):
                try:
                    parts.append(self.browser.command(*args))
                except BrowserCommandError as error:
                    if error.code != 'BROWSER_COMMAND_FAILED':
                        raise
                    errors.append({'command': list(args), 'code': error.code, 'cause': error.cause})
            text = '\n'.join(parts)
            maximum = min(self.config.snapshot_chars, 6000)
            fallback.update(fallback_text=text[:maximum], fallback_text_total_chars=len(text),
                            fallback_truncated=len(text) > maximum, text_selector=text_selector,
                            fallback_errors=errors)
        record = {'url': url, 'snapshot': raw, 'action_result': self.last_action, **fallback}
        path.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding='utf-8')
        display = raw
        if not full and len(raw) > self.config.snapshot_chars:
            marker = '\n...[快照中部省略；完整内容保存在本轮文本证据中]...\n'
            half = (self.config.snapshot_chars - len(marker)) // 2
            display = raw[:half] + marker + raw[-half:]
        return {'url': url, 'snapshot': display,
                'snapshot_total_chars': len(raw),
                'truncated': len(raw) > self.config.snapshot_chars or fallback.get('fallback_truncated', False),
                'action_result': self.last_action, **fallback,
                'evidence_refs': [str(path.resolve()), str(screenshot)]}

    def close(self, context):
        errors, stopped = [], False
        if self.context is None or self.context.run_id != context.run_id:
            return
        try:
            if self.browser is not None:
                self.browser.deadline = None  # 收尾有独立命令超时，不受已耗尽的执行预算影响。
                self.browser.close()
            stopped = True
        except Exception as error:
            errors.append({'phase': 'stop', 'error': type(error).__name__})
        if self.proxy is not None:
            try:
                self.proxy.close()
            except Exception as error:
                errors.append({'phase': 'proxy_stop', 'error': type(error).__name__})
                stopped = False
        write_json({'run_id': context.run_id, 'case_id': context.case_id,
                    'worker_stopped': stopped, 'cleanup_status': 'CLEAN' if stopped and not errors else 'DIRTY',
                    'cleanup_scope': 'browser_process_and_proxy',
                    'data_rollback': 'NOT_PERFORMED_DIRECT_MODE',
                    'errors': errors, 'ended_at': datetime.now(timezone(timedelta(hours=8))).isoformat(timespec='milliseconds')}, context.evidence_dir / 'browser-cleanup.json')

    def stop(self, context):
        path = context.evidence_dir / 'browser-cleanup.json'
        if not path.is_file():
            return False
        record = json.loads(path.read_text(encoding='utf-8'))
        return (record.get('run_id') == context.run_id and record.get('case_id') == context.case_id
                and record.get('worker_stopped') is True)

    def release(self, context):
        self.environment.resources.release(context)
