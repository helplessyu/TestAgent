"""Shared OpenCode process ownership, command construction and native usage accounting."""
import os
from pathlib import Path
import shutil
import signal
import subprocess
import json
import time
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.process_ownership import create_job, resume_process
from runtime.worker_events import WorkerEvents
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
        callback = getattr(self, '_on_worker_event', None)
        live = WorkerEvents(callback) if callable(callback) else None
        try:
            process = subprocess.Popen(command, cwd=directory, env=environment,
                                       stdin=subprocess.PIPE, stdout=live.writer if live else subprocess.PIPE, stderr=subprocess.PIPE,
                                       text=True, encoding='utf-8', errors='replace', **options)
        except OSError:
            if live:
                live.close()
            raise IntegrationError('OpenCode', 'START_FAILED') from None
        job = None
        try:
            try:
                job = create_job(process)
                if job:
                    resume_process(process, job[0])
            except (OSError, KeyboardInterrupt):
                process.kill()
                process.communicate(timeout=10)
                raise IntegrationError('OpenCode', 'PROCESS_OWNERSHIP_FAILED') from None
            try:
                abort = getattr(self, '_abort_event', None)
                if abort is None and live is None:
                    stdout, stderr = process.communicate(input=prompt, timeout=remaining)
                else:
                    deadline, data = time.monotonic() + remaining, prompt
                    while True:
                        if live:
                            live.poll()
                        if abort is not None and abort.is_set():
                            raise IntegrationError('OpenCode', 'BROWSER_SESSION_ABORTED',
                                                   cause=getattr(self, '_abort_cause', None))
                        complete = getattr(self, '_worker_complete_event', None)
                        if complete is not None and complete.is_set() and process.poll() is None:
                            stdout, stderr = self._stop(process, job)
                            if live:
                                stdout = live.finish()
                            return stdout, stderr, 0
                        left = deadline - time.monotonic()
                        if left <= 0:
                            raise subprocess.TimeoutExpired(command, remaining)
                        try:
                            stdout, stderr = process.communicate(input=data, timeout=min(.25, left))
                            if live:
                                stdout = live.finish()
                            if abort is not None and abort.is_set():
                                raise IntegrationError('OpenCode', 'BROWSER_SESSION_ABORTED',
                                                       cause=getattr(self, '_abort_cause', None))
                            break
                        except subprocess.TimeoutExpired:
                            data = None
            except (subprocess.TimeoutExpired, KeyboardInterrupt):
                failure = IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
                failure.stdout, failure.stderr = self._stop(process, job)
                if live:
                    failure.stdout = live.finish()
                raise failure from None
            except IntegrationError as failure:
                if failure.code == 'STOP_NOT_CONFIRMED':
                    if live:
                        failure.stdout = live.finish()
                    raise
                failure.stdout, failure.stderr = self._stop(process, job)
                if live and failure.stdout is None:
                    failure.stdout = live.finish()
                raise
            return stdout, stderr, process.returncode
        finally:
            if job:
                job[0].CloseHandle(job[1])
            if live:
                live.close()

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

