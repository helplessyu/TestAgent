"""Run a fresh OpenCode SQL-skill session; execution stays in DirectDataAgent."""
import copy
import hashlib
import json
from pathlib import Path
from dataclasses import replace
import shutil
import time
import threading
from uuid import uuid4

from json_repair import repair_json

from config import load_opencode_config
from exceptions import IntegrationError, PlanningOutputError
from runtime.state_store import write_json
from schemas import PreparedData
from contracts.data_plan import parse_data_plan, unique_object
from tools.opencode_process import OpenCodeProcess
from tools.opencode_tool_bridge import OpenCodeToolBridge
from tools.chat2db_cli import Chat2DBCLI
from tools.api_probe import APIProbe
from tools.planning_browser import PlanningBrowserProbe
from tools.planning_prompt import planning_prompt


SKILL_PATH = Path('.opencode/skills/chat2db-cli')
PROJECT_SKILL = (Path(__file__).resolve().parents[1] / SKILL_PATH).resolve()


class OpenCodeSQLGenerator(OpenCodeProcess):
    def __init__(self, config=None, environment=None):
        self.config = config if config is not None else load_opencode_config()
        self.environment = environment
        self.plans = {}
        self._abort_event = threading.Event()

    def _run(self, prompt, directory):
        directory = directory.resolve()
        permission = {'*': 'deny', 'skill': {'*': 'deny', 'chat2db-cli': 'allow'},
                      'chat2db_cli': 'allow', 'api-probe': 'allow',
                      'read': 'deny', 'external_directory': 'deny'}
        if getattr(self, 'browser_enabled', False):
            permission['doom_loop'] = 'allow'
            permission['skill']['agent-browser'] = 'allow'
            permission['browser_cli'] = 'allow'
        config = {'permission': permission, 'share': 'disabled', 'autoupdate': False,
                  'agent': {'sql-generator': {'mode': 'primary', 'steps': 24 - getattr(self, 'model_steps', 0),
                    'description': 'Explore database and application evidence, then generate a paired SQL candidate.',
                    'prompt': '【禁止行为】不读源码、不列目录、不搜索文件；只使用上下文和获准工具的事实。'
                              '先加载项目 chat2db-cli 技能，自主探查并返回 SQL 候选，不执行 SQL 或更改运行配置。'
                              '收到 PROBE_UNCERTAIN 后停止所有工具调用，立即返回 status=FAIL 和具体原因。',
                    'permission': permission}}}
        extra = {}
        if getattr(self, 'bridge', None):
            extra = {'OPENCODE_SQL_TOOL_URL': self.bridge.url, 'OPENCODE_SQL_TOOL_TOKEN': self.bridge.token}
            if getattr(self, 'browser_enabled', False):
                extra.update(OPENCODE_BROWSER_TOOL_URL=self.bridge.url, OPENCODE_BROWSER_TOOL_TOKEN=self.bridge.token)
        return self._execute(prompt, directory, permission, config, extra)

    def _stage_directory(self, directory):
        skill_dir = directory / SKILL_PATH
        skill_dir.mkdir(parents=True)
        source = PROJECT_SKILL / 'SKILL.md'
        shutil.copyfile(source, skill_dir / 'SKILL.md')
        tool_dir = directory / '.opencode/tools'
        tool_dir.mkdir()
        for name in ('chat2db_cli', 'api-probe'):
            shutil.copyfile(Path(__file__).with_name('opencode_sql') / (name + '.ts'), tool_dir / (name + '.ts'))
        provenance = {'name': 'chat2db-cli', 'version': '0.2.1-project.4', 'variant': 'project',
                      'source': str(source), 'upstream_version': '0.2.1',
                      'upstream_source': 'https://github.com/OtterMind/Chat2DB-CLI/tree/v0.2.1/skill',
                      'sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'loaded': False}
        self.skill_sha256 = provenance['sha256']
        write_json(provenance, directory / 'skill-provenance.json')
        if self.browser_enabled:
            shutil.copyfile(Path(__file__).with_name('opencode_browser') / 'browser_cli.ts', tool_dir / 'browser_cli.ts')
            browser_skill = directory / '.opencode/skills/agent-browser'
            browser_skill.mkdir()
            browser_source = Path(__file__).resolve().parents[1] / '.opencode/skills/agent-browser/SKILL.md'
            shutil.copyfile(browser_source, browser_skill / 'SKILL.md')
            self.browser_skill_source = str(browser_source)
            self.browser_skill_sha256 = hashlib.sha256(browser_source.read_bytes()).hexdigest()
        return provenance

    def prepare(self, request, context, *, board_target=None):
        self._abort_event.clear()
        self._abort_cause = None
        started = time.monotonic()
        self.root_directory = context.evidence_dir / ('opencode-' + uuid4().hex)
        self.deadline = started + self.config.timeout
        self.planning_context = context
        target_config = getattr(self.environment, 'chat2db_config', None)
        self.cli = Chat2DBCLI(config=target_config, environment=self.environment, board_target=board_target,
                             resource_plan=context.resource_plan, context=context)
        self.probe = APIProbe(self.environment, context)
        self.browser_probe, self.bridge = None, None
        self.browser_used, self.browser_skill_loaded, self.callbacks_stopped = False, False, True
        self.tool_calls, self.model_steps, self.tool_evidence, self.phase_events, self.stage_records = 0, 0, [], [], []
        status, missing = 'FAIL', None
        try:
            for self.browser_enabled in (False, True):
                directory = self.root_directory / 'browser' if self.browser_enabled else self.root_directory
                provenance = self._stage_directory(directory)
                if self.browser_enabled:
                    self.browser_probe = PlanningBrowserProbe(self.environment, context, self.root_directory / 'browser-probe',
                                                              self.deadline, board_target=board_target)
                prompt = planning_prompt(request, context,
                    {'data_source_id': self.cli.config.data_source_id, 'database': self.cli.config.database_name,
                     'schema': self.cli.config.schema_name}, board_target,
                    browser_enabled=self.browser_enabled, evidence=self.tool_evidence, missing=missing)
                plan = self._run_stage(prompt, directory, provenance)
                if self.probe.unsettled and plan['status'] != 'FAIL':
                    raise IntegrationError('API probe', 'UNSETTLED_WRITE')
                if plan['status'] != 'NEED_BROWSER':
                    break
                if self.browser_enabled:
                    raise IntegrationError('OpenCode', 'BROWSER_ESCALATION_REPEATED')
                if not set(plan['inspected_tables']) <= self.cli.inspected_tables:
                    raise IntegrationError('OpenCode', 'BROWSER_ESCALATION_UNVERIFIED')
                missing = plan
            plan['inspectedTables'] = sorted(self.cli.inspected_tables)
            reference = str(uuid4())
            self.plans[reference] = plan
            write_json(plan, self.root_directory / 'plan.json')
            status = plan['status']
            return PreparedData(reference)
        except (ValueError, KeyError, TypeError, AttributeError):
            raise IntegrationError('OpenCode', 'INVALID_OUTPUT') from None
        finally:
            stopped = self.callbacks_stopped
            try:
                browser_stopped = self.browser_probe is None or (stopped and self.browser_probe.close())
            except Exception:
                browser_stopped = False
            if self.browser_used:
                write_json({'run_id': context.run_id, 'case_id': context.case_id,
                            'directory': str(self.browser_probe.directory),
                            'worker_stopped': bool(browser_stopped and stopped)},
                           context.evidence_dir / 'planning-browser.json')
            if not stopped or not browser_stopped:
                status = 'FAIL'
            write_json(self.phase_events, self.root_directory / 'events.json')
            write_json({'status': status, 'duration_seconds': round(time.monotonic() - started, 3),
                        'model': self.config.model or 'OpenCode configured default', 'stages': self.stage_records},
                       self.root_directory / 'execution.json')
            if not stopped:
                raise IntegrationError('OpenCode', 'TOOL_STOP_NOT_CONFIRMED')
            if not browser_stopped:
                raise IntegrationError('OpenCode', 'BROWSER_STOP_NOT_CONFIRMED')

    @staticmethod
    def _public_events(stdout, *, partial=False):
        events = []
        for line in stdout.splitlines():
            try:
                event = json.loads(line)
                if not isinstance(event, dict):
                    raise ValueError('Invalid event')
                if event.get('type') in {'tool_use', 'text', 'step_start', 'step_finish', 'error'}:
                    events.append(event)
                elif event.get('type') != 'reasoning':
                    raise ValueError('Unknown event')
            except ValueError:
                if not partial:
                    raise
        return events

    def _run_stage(self, prompt, directory, provenance):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED')
        if self.model_steps >= 24:
            raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
        original_config, events, stdout, stderr = self.config, [], '', ''
        self.config = replace(self.config, timeout=remaining)
        started, completed, status = time.monotonic(), False, 'FAIL'
        try:
            self.bridge = OpenCodeToolBridge(self._dispatch)
            self.callbacks_stopped = False
            stdout, stderr, code = self._run(prompt, directory)
            events = self._public_events(stdout)
            if code:
                raise IntegrationError('OpenCode', 'PROCESS_FAILED')
            plan = self._parse_events(events, directory)
            status, completed = plan['status'], True
            provenance['loaded'] = True
            return plan
        except IntegrationError as error:
            stdout, stderr = getattr(error, 'stdout', stdout), getattr(error, 'stderr', stderr)
            raise
        finally:
            self.config = original_config
            self.callbacks_stopped = self.bridge is None or self.bridge.close()
            if not events:
                events = self._public_events(stdout, partial=True)
            self.phase_events.extend(events)
            self.model_steps += sum(event['type'] == 'step_start' for event in events)
            self._record_usage(events, failed=not completed or not self.callbacks_stopped)
            write_json(events, directory / 'events.json')
            write_json(provenance, directory / 'skill-provenance.json')
            record = {'phase': 'browser' if self.browser_enabled else 'database', 'status': status,
                      'duration_seconds': round(time.monotonic() - started, 3), 'stderr': stderr}
            self.stage_records.append(record)
            write_json(record, directory / 'execution.json')
            if self.browser_enabled:
                write_json({'name': 'agent-browser', 'source': self.browser_skill_source,
                            'sha256': self.browser_skill_sha256, 'loaded': self.browser_skill_loaded,
                            **self.browser_probe.provenance}, directory / 'browser-skill-provenance.json')
            if not self.callbacks_stopped:
                raise IntegrationError('OpenCode', 'TOOL_STOP_NOT_CONFIRMED')

    def _parse_events(self, events, directory):
        text, loaded, finished, session, message, active = [], None, False, None, None, False
        self.browser_skill_loaded = False
        skill_dir = (directory / SKILL_PATH).resolve()
        trusted_skill_dirs = {skill_dir, PROJECT_SKILL, (self.root_directory / SKILL_PATH).resolve()}
        for event in events:
            kind, part = event.get('type'), event.get('part', {})
            if kind == 'error':
                raise IntegrationError('OpenCode', 'MODEL_ERROR')
            identity = event.get('sessionID')
            if not isinstance(identity, str) or not identity or (session is not None and session != identity):
                raise IntegrationError('OpenCode', 'SESSION_CHANGED')
            session = identity
            part_message = part.get('messageID')
            if not isinstance(part_message, str) or not part_message:
                raise IntegrationError('OpenCode', 'INVALID_EVENT')
            if kind == 'step_start':
                if active:
                    raise IntegrationError('OpenCode', 'INVALID_EVENT_ORDER')
                text, finished = [], False
                message, active = part_message, True
            elif not active or part_message != message:
                raise IntegrationError('OpenCode', 'INVALID_EVENT_ORDER')
            elif kind == 'tool_use':
                state = part.get('state', {})
                metadata = state.get('metadata', {})
                tool = part.get('tool')
                browser_tool = tool == 'browser_cli' or (
                    tool == 'skill' and state.get('input', {}).get('name') == 'agent-browser')
                if browser_tool and not self.browser_enabled:
                    raise IntegrationError('OpenCode', 'BROWSER_NOT_ENABLED')
                if tool in {'chat2db_cli', 'api-probe', 'browser_cli'}:
                    arguments = state.get('input', {})
                    try:
                        if tool == 'chat2db_cli':
                            self.cli.validate(arguments.get('args'))
                        elif tool == 'api-probe':
                            self.probe.validate(arguments)
                        elif (set(arguments) != {'args'} or not isinstance(arguments['args'], list)):
                            raise ValueError('browser_cli 需要 args 参数数组')
                        if tool == 'browser_cli' and not self.browser_skill_loaded:
                            raise IntegrationError('OpenCode', 'BROWSER_SKILL_NOT_LOADED')
                    except ValueError:
                        if not (state.get('status') == 'error' and not state.get('output')
                                and isinstance(state.get('error'), str) and state['error']):
                            raise
                    else:
                        recoverable_browser_error = (tool == 'browser_cli' and state.get('status') == 'error'
                            and not state.get('output') and isinstance(state.get('error'), str) and state['error'])
                        if recoverable_browser_error:
                            text, finished = [], False
                            continue
                        if state.get('status') != 'completed' or not isinstance(state.get('output'), str):
                            raise IntegrationError('OpenCode', 'CLI_TOOL_FAILED')
                        json.loads(state['output'])
                    text, finished = [], False
                    continue
                loaded_dir = Path(metadata.get('dir', '')).resolve()
                if tool == 'skill' and state.get('input', {}).get('name') == 'agent-browser':
                    expected = directory / '.opencode/skills/agent-browser'
                    original = Path(__file__).resolve().parents[1] / '.opencode/skills/agent-browser'
                    if (state.get('status') != 'completed' or metadata.get('name') != 'agent-browser'
                            or metadata.get('truncated') is not False or loaded_dir not in {expected.resolve(), original.resolve()}
                            or '<skill_content name="agent-browser">' not in state.get('output', '')
                            or (loaded_dir / 'SKILL.md').read_bytes() != (expected / 'SKILL.md').read_bytes()
                            or hashlib.sha256((loaded_dir / 'SKILL.md').read_bytes()).hexdigest() != self.browser_skill_sha256):
                        raise IntegrationError('OpenCode', 'BROWSER_SKILL_NOT_VERIFIED')
                    self.browser_skill_loaded = True
                    text, finished = [], False
                    continue
                if (part.get('tool') != 'skill' or state.get('status') != 'completed'
                        or state.get('input', {}).get('name') != 'chat2db-cli'
                        or not isinstance(state.get('output'), str)
                        or '<skill_content name="chat2db-cli">' not in state['output']
                        or metadata.get('name') != 'chat2db-cli' or metadata.get('truncated') is not False
                        or loaded_dir not in trusted_skill_dirs):
                    raise IntegrationError('OpenCode', 'UNEXPECTED_TOOL')
                # OpenCode may discover the same skill in the enclosing project.
                # Accept either trusted location only if it matches this run's copy.
                try:
                    content = (loaded_dir / 'SKILL.md').read_bytes()
                    if (content != (skill_dir / 'SKILL.md').read_bytes()
                            or hashlib.sha256(content).hexdigest() != self.skill_sha256):
                        raise IntegrationError('OpenCode', 'SKILL_CHANGED')
                except OSError:
                    raise IntegrationError('OpenCode', 'SKILL_NOT_VERIFIED') from None
                loaded = loaded_dir
                text, finished = [], False
            elif kind == 'text':
                if not isinstance(part.get('text'), str):
                    raise IntegrationError('OpenCode', 'INVALID_EVENT')
                text.append(part['text'])
                finished = False
            elif kind == 'step_finish':
                active = False
                finished = part.get('reason') == 'stop'
                if not finished:
                    text = []
        if not loaded:
            raise IntegrationError('OpenCode', 'SKILL_NOT_LOADED')
        if not finished or active:
            raise IntegrationError('OpenCode', 'INCOMPLETE_OUTPUT')
        answer = ''.join(text).strip()
        if not answer:
            raise PlanningOutputError('INCOMPLETE_OUTPUT', '正常结束的答复为空，请返回单个完整的方案 JSON 对象。')
        return self._parse_answer(answer)

    @staticmethod
    def _parse_answer(answer):
        """Only errors inside the completed answer boundary may request model revision."""
        raw = repair_json(answer, return_objects=True)
        if not isinstance(raw, dict):
            raise PlanningOutputError('INVALID_DATA_PLAN', '最终答复必须是单个方案 JSON 对象。')
        # Repair may collapse duplicate keys; reject them in complete source objects.
        try:
            _, end = json.JSONDecoder(object_pairs_hook=unique_object).raw_decode(answer, answer.index('{'))
            if '{' in answer[end:]:
                raise PlanningOutputError('INVALID_DATA_PLAN', '最终答复包含多个 JSON 对象，请只返回一个方案。')
        except json.JSONDecodeError:
            pass
        except ValueError:
            raise PlanningOutputError('INVALID_DATA_PLAN', '方案 JSON 存在重复字段或缺少对象起始符。') from None
        required = {'status', 'reason'}
        if raw.get('status') == 'READY':
            required |= {'setupSql', 'teardownSql', 'expectedSetupRows'}
        missing = sorted(required - raw.keys())
        if missing:
            raise PlanningOutputError('INVALID_DATA_PLAN', '方案缺少必填字段：' + ', '.join(missing))
        if raw.get('status') == 'NEED_BROWSER':
            tables = raw.get('inspected_tables')
            if (any(not isinstance(raw.get(key), str) or not raw[key].strip()
                    for key in ('reason', 'missing_fact', 'browser_goal'))
                    or not isinstance(tables, list) or not tables
                    or any(not isinstance(table, str) or not table.strip() for table in tables)
                    or len(set(tables)) != len(tables)):
                raise PlanningOutputError('INVALID_DATA_PLAN', 'NEED_BROWSER 需要非空 reason、missing_fact、browser_goal 和已查表名数组 inspected_tables。')
            return {key: raw[key] for key in ('status', 'reason', 'missing_fact', 'browser_goal', 'inspected_tables')}
        if raw.get('status') == 'READY' and (type(raw.get('expectedSetupRows')) is not int
                                           or raw['expectedSetupRows'] < 1):
            raise PlanningOutputError('INVALID_DATA_PLAN', 'expectedSetupRows 必须是大于等于 1 的整数，等于全部新增行数。')
        try:
            plan = parse_data_plan(json.dumps(raw, allow_nan=False))
            return plan
        except (IntegrationError, ValueError, TypeError):
            raise PlanningOutputError('INVALID_DATA_PLAN', '方案字段契约不合法：status 为 READY/FAIL，reason 非空；'
                                      'READY 需要非空 setupSql/teardownSql、字符串 dataSummary 和对象 testData。') from None

    def _dispatch(self, name, args):
        if self.probe.unsettled:
            raise ValueError('PROBE_UNCERTAIN：停止所有工具调用并立即返回 FAIL')
        if name == 'browser_cli' and not self.browser_enabled:
            raise IntegrationError('OpenCode', 'BROWSER_NOT_ENABLED')
        if time.monotonic() >= self.deadline:
            raise ValueError('CLI planning deadline exhausted')
        if (not isinstance(args, dict) or name not in {'chat2db_cli', 'api-probe', 'browser_cli'}
                or (name in {'chat2db_cli', 'browser_cli'} and set(args) != {'args'})):
            raise ValueError('Only chat2db_cli(args), api-probe and browser_cli(args) are supported')
        self.tool_calls += 1
        if self.tool_calls > 40:
            raise ValueError('CLI planning budget exhausted')
        if name == 'browser_cli':
            self.browser_used = True
            write_json({'run_id': self.planning_context.run_id, 'case_id': self.planning_context.case_id,
                        'directory': str(self.browser_probe.directory), 'worker_stopped': False},
                       self.planning_context.evidence_dir / 'planning-browser.json')
            try:
                result = self.browser_probe.run(args)
            except IntegrationError as error:
                if error.code == 'BROWSER_SESSION_ABORTED':
                    self._abort_cause = error.cause
                    self._abort_event.set()
                raise
        else:
            if name == 'api-probe':
                self.probe.validate(args)
            result = self.cli.run(args['args']) if name == 'chat2db_cli' else self.probe.run(args)
        self.tool_evidence.append({'tool': name, 'arguments': args, 'result': result})
        return result

    def describe(self, prepared):
        return copy.deepcopy(self.plans[prepared.reference])
