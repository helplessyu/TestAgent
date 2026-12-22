"""agent-browser 底层会话与显式登录；凭据仅经标准输入传递。"""

import json
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from uuid import uuid4
from exceptions import IntegrationError
from runtime.process_ownership import BrowserProcessTree


class BrowserCommandError(IntegrationError):
    def __init__(self, args, code, *, returncode=None):
        operation = str(args[0]) if args else 'unknown'
        if operation == 'auth' and len(args) > 1 and args[1] in {'save', 'login', 'delete'}:
            operation += '.' + args[1]
        detail = operation
        if returncode is not None:
            detail += '; exit_code=' + str(returncode)
        super().__init__('agent-browser', code, cause=detail)


class AgentBrowserEvidence:
    def __init__(self, state, headed=False):
        launcher = shutil.which("agent-browser.cmd") or shutil.which("agent-browser")
        if not launcher:
            raise RuntimeError("未安装 agent-browser")
        # Windows 直接调用 exe，避免 cmd 对含引号的选择器再次解释。
        native = Path(launcher).parent / "node_modules/agent-browser/bin/agent-browser-win32-x64.exe"
        self.binary = str(native) if native.exists() else launcher
        self.state = state
        self.headed = headed
        self.session = "e2e-card-" + uuid4().hex[:12]
        self._created_session = self.session
        self.user_agent = "e2e-sql-evidence/" + self.session
        self.started = False
        self.command_timeout = 45
        self.deadline = None
        self.allowed_domains = None
        self.proxy = None
        self.download_directory = None
        self.processes = BrowserProcessTree()

    def command(self, *args, stdin=None):
        private = bool(args and args[0] in {'auth', 'cookies', 'batch'})
        try:
            return self._command(*args, stdin=stdin)
        except Exception as error:
            if isinstance(error, (subprocess.TimeoutExpired, TimeoutError)):
                error = BrowserCommandError(args, 'BROWSER_COMMAND_TIMEOUT')
            elif isinstance(error, OSError):
                error = BrowserCommandError(args, 'BROWSER_COMMAND_START_FAILED')
            if private and not isinstance(error, BrowserCommandError):
                raise RuntimeError('agent-browser %s 失败（%s；参数及输出已省略）'
                                   % (args[0], type(error).__name__)) from None
            raise error from None

    def _command(self, *args, stdin=None):
        # Windows 首次启动 daemon 会继承输出句柄。使用文件，避免 PIPE 等待
        # 后台 daemon 关闭句柄而挂住；退出状态仍取自实际 CLI 进程。
        with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
            timeout = self.command_timeout
            if self.deadline is not None:
                timeout = min(timeout, self.deadline - time.monotonic())
                if timeout <= 0:
                    raise TimeoutError("浏览器时间预算耗尽")
            launch = ["--headed"] if self.headed else []
            boundary = ["--allowed-domains", self.allowed_domains] if self.allowed_domains else []
            if self.download_directory is not None:
                boundary += ['--download-path', str(self.download_directory)]
            if self.proxy:
                boundary += ['--proxy', self.proxy, '--proxy-bypass', '<-loopback>']
            result = self.processes.run(
                [self.binary, "--session", self.session, "--user-agent", self.user_agent, *launch, *boundary, *args],
                input=stdin, stdout=stdout, stderr=stderr, encoding="utf-8", timeout=timeout,
            )
            if result.returncode:
                # 不把认证命令的输出或页面内容当作错误文本暴露。
                raise BrowserCommandError(args, 'BROWSER_COMMAND_FAILED', returncode=result.returncode)
            stdout.seek(0)
            return stdout.read().decode("utf-8").strip()

    def _cookie_command(self, name, value, *flags):
        base_url = self.state['app']['baseUrl']
        secure = ['--secure'] if base_url.startswith('https://') else []
        return ['cookies', 'set', name, value, '--url', base_url, '--sameSite', 'Strict', *secure, *flags]

    def _private_batch(self, *commands):
        try:
            result = json.loads(self.command('batch', '--bail', '--json', stdin=json.dumps(commands)))
            if not isinstance(result, list) or len(result) != len(commands) or any(
                not isinstance(item, dict) or item.get('success') is not True for item in result
            ):
                raise ValueError('incomplete private batch')
        except (TypeError, ValueError):
            raise RuntimeError('无法确认浏览器私密操作成功') from None

    def start(self, *, owner_token=None):
        self.started = True
        commands = [self._cookie_command('dataControlOwner', owner_token, '--httpOnly')] if owner_token is not None else []
        self._private_batch(*commands, ['set', 'viewport', '1440', '1000'])

    def fill_secret(self, selector, value):
        field_type = self.command('get', 'attr', selector, 'type').strip().strip('"')
        if field_type != 'password':
            raise ValueError('身份密码只能填入 password 输入框')
        self._private_batch(['fill', selector, value])

    def login(self, *, owner_token=None):
        from adapters import load_platform
        return load_platform(self.state.get('platform', 'generic')).browser_login(self, owner_token)

    def close(self):
        if self.started:
            deadline, timeout = self.deadline, self.command_timeout
            try:
                self.deadline, self.command_timeout = None, min(timeout, 5)
                graceful = False
                try:
                    self.command('close')
                    graceful = True
                except Exception:
                    pass  # The owned process tree is the fallback, not another close command.
                # A recovery instance owns its close CLI, not the previous daemon.
                forced = self.processes.stop() and self.session == self._created_session
                if not graceful and not forced:
                    raise BrowserCommandError(['close'], 'BROWSER_STOP_NOT_CONFIRMED')
                self.started = False
            finally:
                self.deadline, self.command_timeout = deadline, timeout
        else:
            self.processes.stop()
