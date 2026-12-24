"""Plan candidate SQL in a fresh OpenCode session; the private service executes it."""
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
from tools.planning_prompt import load_prompt, planning_prompt


PLANNING_STEP_LIMIT = 24
PLANNING_TOOL_CALL_LIMIT = 64


SKILL_PATH = Path('.opencode/skills/chat2db-cli')
PROJECT_SKILL = (Path(__file__).resolve().parents[1] / SKILL_PATH).resolve()


def _browser_evidence(events, preloaded):
    for event in events:
        if event['tool'] == 'chat2db_cli' and event['result'].get('ok'):
            args = event['arguments']['args']
            if args[:2] == ['db', 'table'] and '--table' in args and args[args.index('--table') + 1] in preloaded:
                result = event['result']
                dynamic = {k: v for k, v in result['data'].items()
                           if k not in {'columns', 'constraints', 'foreign_keys', 'logical_foreign_keys',
                                        'enum_values', 'creation_rule', 'readonly_reference_tables'}}
                if not dynamic:
                    continue
                event = dict(event, result=dict(result, data=dynamic))
        yield event


class OpenCodeSQLGenerator(OpenCodeProcess):
    def __init__(self, config=None, environment=None, *, temporary_probes=False):
        self.config = config if config is not None else load_opencode_config()
        self.environment = environment
        self.temporary_probes = temporary_probes
        self.probe_scope = None
        self.group_members = ()
        self.plans = {}
        self._abort_event = threading.Event()

    def _run(self, prompt, directory):
        directory = directory.resolve()
        permission = {'*': 'deny', 'doom_loop': 'allow', 'skill': {'*': 'deny', 'chat2db-cli': 'allow'},
                      'chat2db_cli': 'allow', 'api-probe': 'allow',
                      'read': 'deny', 'external_directory': 'deny'}
        if getattr(self, 'browser_enabled', False):
            permission['skill']['agent-browser'] = 'allow'
            permission['browser_cli'] = 'allow'
        config = {'permission': permission, 'share': 'disabled', 'autoupdate': False,
                  'agent': {'sql-generator': {'mode': 'primary', 'steps': PLANNING_STEP_LIMIT - getattr(self, 'model_steps', 0),
                    'description': 'Explore database and application evidence, then generate a paired SQL candidate.',
                    'prompt': load_prompt('sql_agent.txt'),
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
        provenance = {'name': 'chat2db-cli', 'version': '0.2.1-project.5', 'variant': 'project',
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

    def prepare(self, request, context, *, board_target=None, id_allocator=None, group_members=(), preloaded_tables=()):
        self.group_members = group_members
        self._abort_event.clear()
        self._abort_cause = None
        started = time.monotonic()
        self.root_directory = context.evidence_dir / ('opencode-' + uuid4().hex)
        self.deadline = started + self.config.timeout
        self.planning_context = context
        target_config = getattr(self.environment, 'chat2db_config', None)
        self.cli = Chat2DBCLI(config=target_config, environment=self.environment, board_target=board_target,
                             context=context, id_allocator=id_allocator)
        if preloaded_tables:
            self.cli.inspected_tables.update(preloaded_tables)
        self.probe = APIProbe(self.environment, context)
        self.probe_scope = None
        if self.temporary_probes:
            from tools.planning_probe_scope import PlanningProbeScope
            self.probe_scope = PlanningProbeScope(self.environment, context, self.root_directory / 'probe-data')
        self.browser_probe, self.bridge = None, None
        self.browser_used, self.browser_skill_loaded, self.callbacks_stopped = False, False, True
        self.tool_calls, self.model_steps, self.tool_evidence, self.phase_events, self.stage_records = 0, 0, [], [], []
        status, missing = 'FAIL', None
        try:
            for self.browser_enabled in (False, True):
                directory = self.root_directory / 'browser' if self.browser_enabled else self.root_directory
                provenance = self._stage_directory(directory)
                if self.browser_enabled:
                    probe_context = self.probe_scope.context if self.probe_scope and self.probe_scope.target else context
                    probe_target = self.probe_scope.target if self.probe_scope and self.probe_scope.target else board_target
                    self.browser_probe = PlanningBrowserProbe(self.environment, probe_context,
                        self.root_directory / 'browser-probe', self.deadline, board_target=probe_target)
                prompt = planning_prompt(request, context,
                    {'data_source_id': self.cli.config.data_source_id, 'database': self.cli.config.database_name,
                     'schema': self.cli.config.schema_name}, board_target,
                    browser_enabled=self.browser_enabled, missing=missing,
                    evidence=_browser_evidence(self.tool_evidence, preloaded_tables),
                    temporary_probes=self.temporary_probes)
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
        except Exception as error:
            if self.probe_scope is not None:
                self.probe_scope.record['planning_error'] = str(error)
            if isinstance(error, (ValueError, KeyError, TypeError, AttributeError)):
                raise IntegrationError('OpenCode', 'INVALID_OUTPUT') from None
            raise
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
            probe_error = None
            if self.probe_scope is not None:
                try:
                    self.probe_scope.close(stopped=bool(stopped and browser_stopped))
                except Exception as error:
                    probe_error, status = error, 'FAIL'
                if 'plan' in locals():
                    if probe_error is not None:
                        plan.update(status='FAIL', reason='临时探查未确认安全收尾：' + str(probe_error))
                    plan['probe_scope'] = dict(self.probe_scope.record)
                    write_json(plan, self.root_directory / 'plan.json')
            write_json(self.phase_events, self.root_directory / 'events.json')
            write_json({'status': status, 'duration_seconds': round(time.monotonic() - started, 3),
                        'tool_calls': self.tool_calls, 'model_steps': self.model_steps,
                        'model': self.config.model or 'OpenCode configured default', 'stages': self.stage_records},
                       self.root_directory / 'execution.json')
            if not stopped:
                raise IntegrationError('OpenCode', 'TOOL_STOP_NOT_CONFIRMED')
            if not browser_stopped:
                raise IntegrationError('OpenCode', 'BROWSER_STOP_NOT_CONFIRMED')
            if probe_error is not None:
                raise probe_error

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

    @property
    def timeout_code(self):
        return 'PLANNING_TIMEOUT' if self.group_members else super().timeout_code

    def _run_stage(self, prompt, directory, provenance):
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise IntegrationError('OpenCode', self.timeout_code)
        if self.model_steps >= PLANNING_STEP_LIMIT:
            raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
        original_config, events, stdout, stderr = self.config, [], '', ''
        self.config = replace(self.config, timeout=remaining)
        started, status = time.monotonic(), 'FAIL'
        try:
            self.bridge = OpenCodeToolBridge(self._dispatch)
            self.callbacks_stopped = False
            stdout, stderr, code = self._run(prompt, directory)
            if (code or not stdout.strip()) and ('doom_loop' in stderr.lower() or 'doom_loop' in stdout.lower()):
                raise IntegrationError('OpenCode', 'DOOM_LOOP')
            if code:
                raise IntegrationError('OpenCode', 'PROCESS_FAILED')
            events = self._public_events(stdout)
            plan = self._parse_events(events, directory)
            status = plan['status']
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
        steps, last_reason = 0, None
        self.browser_skill_loaded = False
        skill_dir = (directory / SKILL_PATH).resolve()
        trusted_skill_dirs = {skill_dir, PROJECT_SKILL, (self.root_directory / SKILL_PATH).resolve()}
        for event in events:
            kind, part = event.get('type'), event.get('part', {})
            if kind == 'error':
                failure = 'DOOM_LOOP' if 'doom_loop' in str(event).lower() else 'MODEL_ERROR'
                raise IntegrationError('OpenCode', failure)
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
                steps += 1
            elif not active or part_message != message:
                raise IntegrationError('OpenCode', 'INVALID_EVENT_ORDER')
            elif kind == 'tool_use':
                state = part.get('state', {})
                if 'doom_loop' in str(state.get('error', '')).lower():
                    raise IntegrationError('OpenCode', 'DOOM_LOOP')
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
                        if state.get('status') == 'error' and state.get('error') == 'CLI planning budget exhausted':
                            raise IntegrationError('OpenCode', 'PLANNING_TOOL_BUDGET_EXHAUSTED')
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
                last_reason = part.get('reason')
                finished = last_reason == 'stop'
                if not finished:
                    text = []
        if not loaded:
            raise IntegrationError('OpenCode', 'SKILL_NOT_LOADED')
        steps_exhausted = getattr(self, 'model_steps', 0) + steps >= PLANNING_STEP_LIMIT
        if not finished or active:
            if not active and last_reason == 'length':
                raise IntegrationError('OpenCode', 'OUTPUT_TRUNCATED')
            if steps_exhausted and not active and last_reason == 'tool-calls':
                raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
            raise IntegrationError('OpenCode', 'INCOMPLETE_OUTPUT')
        answer = ''.join(text).strip()
        if not answer:
            if steps_exhausted:
                raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
            raise PlanningOutputError('INCOMPLETE_OUTPUT', '正常结束的答复为空，请返回单个完整的方案 JSON 对象。')
        return self._parse_answer(answer, group_members=self.group_members, steps_exhausted=steps_exhausted)

    @staticmethod
    def _parse_answer(answer, *, group_members=(), steps_exhausted=False):
        """Only errors inside the completed answer boundary may request model revision."""
        raw = repair_json(answer, return_objects=True)
        if not isinstance(raw, dict):
            if steps_exhausted:
                raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
            raise PlanningOutputError('INVALID_DATA_PLAN', '最终答复必须是单个方案 JSON 对象。')
        # Repair may collapse duplicate keys; reject them in complete source objects.
        try:
            _, end = json.JSONDecoder(object_pairs_hook=unique_object).raw_decode(answer, answer.index('{'))
            if '{' in answer[end:]:
                if steps_exhausted and 'status' not in raw:
                    raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
                raise PlanningOutputError('INVALID_DATA_PLAN', '最终答复包含多个 JSON 对象，请只返回一个方案。')
        except json.JSONDecodeError:
            pass
        except ValueError:
            if steps_exhausted and 'status' not in raw:
                raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
            raise PlanningOutputError('INVALID_DATA_PLAN', '方案 JSON 存在重复字段或缺少对象起始符。') from None
        if steps_exhausted and 'status' not in raw:
            raise IntegrationError('OpenCode', 'PLANNING_STEPS_EXHAUSTED')
        required = {'status', 'reason'}
        if raw.get('status') == 'READY':
            required |= {'setupSql', 'expectedSetupRows'}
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
                                           or raw['expectedSetupRows'] < 0):
            raise PlanningOutputError('INVALID_DATA_PLAN', 'expectedSetupRows 必须是非负整数；0 仅用于带 uiAccess 的空 SQL 配对。')
        try:
            plan = parse_data_plan(json.dumps(raw, allow_nan=False), group_members=group_members)
            return plan
        except (IntegrationError, ValueError, TypeError):
            raise PlanningOutputError('INVALID_DATA_PLAN', '方案字段契约不合法：status 为 READY/FAIL，reason 非空；'
                                      'READY 需要配套 SQL；带 uiAccess 的无需造数方案允许空 SQL 和行数 0。') from None

    def _ensure_probe_scope(self):
        if self.probe_scope is None:
            return
        if self.probe_scope.target is None:
            self.probe_scope.start()
            self.probe = APIProbe(self.environment, self.probe_scope.context)
            self.cli.context = self.probe_scope.context
            self.cli.board_target = self.probe_scope.target
        if self.browser_probe is not None:
            self.browser_probe.context = replace(self.probe_scope.context, evidence_dir=self.browser_probe.directory)
            self.browser_probe.board_target = self.probe_scope.target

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
        if self.tool_calls >= PLANNING_TOOL_CALL_LIMIT:
            raise ValueError('CLI planning budget exhausted')
        self.tool_calls += 1
        if name == 'api-probe':
            self.probe.validate(args)
            if args['action'] != 'catalog':
                self._ensure_probe_scope()
        elif name == 'chat2db_cli':
            if self.probe_scope is not None:
                self.cli.validate(args['args'])
            if args['args'] and args['args'][0] in {'board-list', 'test-user', 'reference-ids'}:
                self._ensure_probe_scope()
        elif args['args'] not in (['skills', 'get', 'core'], ['skills', 'get', 'core', '--full']):
            self._ensure_probe_scope()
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
            result = self.cli.run(args['args']) if name == 'chat2db_cli' else self.probe.run(args)
        self.tool_evidence.append({'tool': name, 'arguments': args, 'result': result})
        return result

    def describe(self, prepared):
        return copy.deepcopy(self.plans[prepared.reference])
