"""Shared OpenCode process ownership, command construction and native usage accounting."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import json
import time
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.metrics import start_model_request, observe_usage, finish_model_request
from tools.opencode_dependencies import prepare_dependencies


class OpenCodeProcess:
    agent_name = 'sql-generator'

    def _command(self):
        executable = shutil.which(self.config.executable)
        if not executable:
            raise IntegrationNotConfigured('未找到 OpenCode，请安装或设置 OPENCODE_EXECUTABLE')
        if os.name == 'nt' and Path(executable).suffix.lower() in {'.cmd', '.bat', '.ps1'}:
            # npm wrappers use a shell. Prefer the installed binary and pass input via stdin.
            binary = Path(executable).parent / 'node_modules/opencode-ai/bin/opencode.exe'
            if not binary.is_file():
                raise IntegrationNotConfigured('请将 OPENCODE_EXECUTABLE 指向 opencode.exe')
            executable = str(binary)
        command = [executable, 'run', '--pure', '--format', 'json', '--agent', self.agent_name]
        if self.config.model:
            command += ['--model', self.config.model]
        return command

    def _execute(self, prompt, directory, permission, config, extra_environment=None):
        command = self._command()
        started = time.monotonic()
        prepare_dependencies(directory, command[0], timeout=self.config.timeout)
        remaining = self.config.timeout - (time.monotonic() - started)
        if remaining <= 0:
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        allowed = {'PATH', 'PATHEXT', 'SYSTEMROOT', 'WINDIR', 'COMSPEC', 'TEMP', 'TMP',
                   'LOCALAPPDATA', 'APPDATA', 'USERPROFILE', 'HOME', 'PROGRAMDATA',
                   'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_CACHE_HOME', 'XDG_STATE_HOME',
                   'HTTP_PROXY', 'HTTPS_PROXY', 'NO_PROXY', 'SSL_CERT_FILE', 'NODE_EXTRA_CA_CERTS',
                   'OPENAI_API_KEY', 'ANTHROPIC_API_KEY', 'DEEPSEEK_API_KEY', 'GOOGLE_GENERATIVE_AI_API_KEY'}
        environment = {key: value for key, value in os.environ.items() if key.upper() in allowed}
        environment.update(OPENCODE_CONFIG_CONTENT=json.dumps(config),
                           OPENCODE_PERMISSION=json.dumps(permission),
                           OPENCODE_DISABLE_AUTOUPDATE='true',
                           OPENCODE_DISABLE_MODELS_FETCH='true',
                           OPENCODE_DISABLE_DEFAULT_PLUGINS='true')
        environment.update(extra_environment or {})
        # CREATE_SUSPENDED prevents descendants escaping before job assignment.
        options = {'creationflags': subprocess.CREATE_NO_WINDOW | 0x4} if os.name == 'nt' else {'start_new_session': True}
        try:
            process = subprocess.Popen(command, cwd=directory, env=environment,
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True, encoding='utf-8', errors='replace', **options)
        except OSError:
            raise IntegrationError('OpenCode', 'START_FAILED') from None
        job = None
        try:
            try:
                job = self._job(process)
                if job:
                    self._resume(process, job[0])
            except (OSError, KeyboardInterrupt):
                process.kill()
                process.communicate(timeout=10)
                raise IntegrationError('OpenCode', 'PROCESS_OWNERSHIP_FAILED') from None
            try:
                stdout, stderr = process.communicate(input=prompt, timeout=remaining)
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                failure = IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
                failure.stdout, failure.stderr = self._stop(process, job)
                raise failure from None
            return stdout, stderr, process.returncode
        finally:
            if job:
                job[0].CloseHandle(job[1])

    @staticmethod
    def _job(process):
        """Own Windows descendants even when the CLI leader exits first."""
        if os.name != 'nt':
            return None
        import ctypes as c
        from ctypes import wintypes as w

        class Basic(c.Structure):
            _fields_ = [('times', c.c_longlong * 2), ('flags', w.DWORD),
                        ('minimum', c.c_size_t), ('maximum', c.c_size_t), ('processes', w.DWORD),
                        ('affinity', c.c_size_t), ('priority', w.DWORD), ('scheduling', w.DWORD)]

        class Limits(c.Structure):
            _fields_ = [('basic', Basic), ('io', c.c_ulonglong * 6), ('memory', c.c_size_t * 4)]

        kernel = c.WinDLL('kernel32', use_last_error=True)
        kernel.CreateJobObjectW.argtypes, kernel.CreateJobObjectW.restype = [c.c_void_p, w.LPCWSTR], w.HANDLE
        kernel.SetInformationJobObject.argtypes = [w.HANDLE, c.c_int, c.c_void_p, w.DWORD]
        kernel.AssignProcessToJobObject.argtypes = [w.HANDLE, w.HANDLE]
        kernel.TerminateJobObject.argtypes = [w.HANDLE, w.UINT]
        kernel.CloseHandle.argtypes = [w.HANDLE]
        handle = kernel.CreateJobObjectW(None, None)
        if not handle:
            raise c.WinError(c.get_last_error())
        try:
            limits = Limits()
            limits.basic.flags = 0x2000  # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
            if (not kernel.SetInformationJobObject(handle, 9, c.byref(limits), c.sizeof(limits))
                    or not kernel.AssignProcessToJobObject(handle, int(process._handle))):
                raise c.WinError(c.get_last_error())
            return kernel, handle
        except BaseException:
            kernel.CloseHandle(handle)
            raise

    @staticmethod
    def _resume(process, kernel):
        """Resume the primary thread after assigning the suspended process."""
        import ctypes as c
        from ctypes import wintypes as w

        class Thread(c.Structure):
            _fields_ = [('size', w.DWORD), ('usage', w.DWORD), ('id', w.DWORD),
                        ('owner', w.DWORD), ('priority', w.LONG), ('delta', w.LONG), ('flags', w.DWORD)]

        kernel.CreateToolhelp32Snapshot.argtypes = [w.DWORD, w.DWORD]
        kernel.CreateToolhelp32Snapshot.restype = w.HANDLE
        kernel.Thread32First.argtypes = kernel.Thread32Next.argtypes = [w.HANDLE, c.POINTER(Thread)]
        kernel.OpenThread.argtypes, kernel.OpenThread.restype = [w.DWORD, w.BOOL, w.DWORD], w.HANDLE
        kernel.ResumeThread.argtypes, kernel.ResumeThread.restype = [w.HANDLE], w.DWORD
        snapshot = kernel.CreateToolhelp32Snapshot(0x4, 0)  # TH32CS_SNAPTHREAD
        if snapshot == w.HANDLE(-1).value:
            raise c.WinError(c.get_last_error())
        try:
            entry = Thread()
            entry.size = c.sizeof(entry)
            found = kernel.Thread32First(snapshot, c.byref(entry))
            while found:
                if entry.owner == process.pid:
                    thread = kernel.OpenThread(0x2, False, entry.id)  # THREAD_SUSPEND_RESUME
                    if not thread:
                        raise c.WinError(c.get_last_error())
                    try:
                        if kernel.ResumeThread(thread) == 0xFFFFFFFF:
                            raise c.WinError(c.get_last_error())
                        return
                    finally:
                        kernel.CloseHandle(thread)
                found = kernel.Thread32Next(snapshot, c.byref(entry))
            raise OSError('Primary thread not found')
        finally:
            kernel.CloseHandle(snapshot)

    @staticmethod
    def _stop(process, job):
        if job:
            if not job[0].TerminateJobObject(job[1], 1):
                raise IntegrationError('OpenCode', 'STOP_NOT_CONFIRMED')
        elif os.name != 'nt':
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        try:
            output = process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            raise IntegrationError('OpenCode', 'STOP_NOT_CONFIRMED') from None
        if process.poll() is None:
            raise IntegrationError('OpenCode', 'STOP_NOT_CONFIRMED')
        return output

    def _record_usage(self, events, *, failed):
        active, call, last, step_started, count = False, None, None, None, 0
        for event in events:
            kind, part = event.get('type'), event.get('part', {})
            if not isinstance(part, dict):
                continue
            if kind == 'step_start':
                if active:
                    finish_model_request(call, failed=True, completed=False)
                call = start_model_request('OpenCode', self.config.model or None)
                active, step_started, count = True, event.get('timestamp'), count + 1
            elif kind == 'step_finish':
                if not active:
                    call = start_model_request('OpenCode', self.config.model or None)
                    count += 1
                tokens = part.get('tokens')
                if isinstance(tokens, dict):
                    usage = {}
                    cache = tokens.get('cache') if isinstance(tokens.get('cache'), dict) else {}
                    if all(type(n) is int and n >= 0 for n in
                           (tokens.get('input'), cache.get('read', 0), cache.get('write', 0))):
                        usage['prompt_tokens'] = tokens['input'] + cache.get('read', 0) + cache.get('write', 0)
                        usage['prompt_cache_hit_tokens'] = cache.get('read', 0)
                    if all(type(n) is int and n >= 0 for n in (tokens.get('output'), tokens.get('reasoning', 0))):
                        usage['completion_tokens'] = tokens['output'] + tokens.get('reasoning', 0)
                    if type(tokens.get('total')) is int and tokens['total'] >= 0:
                        usage['total_tokens'] = tokens['total']
                    observe_usage(call, usage)
                finish_model_request(call)
                if call is not None:
                    ended = event.get('timestamp')
                    call['duration_seconds'] = (round((ended - step_started) / 1000, 3)
                        if type(ended) is int and type(step_started) is int and ended >= step_started else None)
                last, active = call, False
        if active:
            finish_model_request(call, failed=True, completed=False)
        elif failed:
            if count == 0:
                call = start_model_request('OpenCode', self.config.model or None)
                finish_model_request(call, failed=True, completed=False)
            elif last is not None:
                last['failed'] = True

