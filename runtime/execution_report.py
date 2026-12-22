"""Readable execution snapshots backed by an append-only event log."""
import json
import os
import re
from datetime import datetime
from pathlib import Path
from threading import Lock
from time import perf_counter
from urllib.parse import quote
from uuid import UUID

from contracts.data_plan import plan_hash, unique_object
from runtime.resource_service import build_public_plan, validated_documents
from runtime.state_store import write_text
from tools.review_report import batch_section, cell, render_report, table


STATES = {
    'PLANNED': '待执行', 'RUNNING': '执行中', 'FINISHED': '已结束', 'INTERRUPTED': '中断',
    'PASS': '通过', 'FAIL': '失败', 'CLEAN': '已清理', 'DIRTY': '未确认清理',
    'PENDING': '等待整组清理', 'NOT_REQUIRED': '无需清理',
}
EVENTS = {
    'RUN_STARTED': '开始执行', 'RUN_FINISHED': '执行结束', 'RUN_INTERRUPTED': '执行中断',
    'DOCUMENT_QUEUED': '文档入队', 'RESOURCE_REQUESTED': '申请资源', 'RESOURCE_WAIT': '等待资源',
    'GROUP_ACTIVE': '组租约就绪', 'LEASE_ACTIVE': '文档租约就绪',
    'CASE_STARTED': '开始用例', 'CASE_FINISHED': '用例结束', 'BROWSER_STOP_FAILED': '浏览器停止未确认',
    'HEARTBEAT': '锁心跳', 'HEARTBEAT_FAILED': '锁心跳失联',
    'CLEANUP_REQUESTED': '申请清理', 'CLEANUP_RESULT': '清理结果', 'DOCUMENT_RESULT': '文档结果',
}


def error_code(value):
    if not value or re.fullmatch('[A-Z][A-Z0-9_]*', value):
        return value
    return '详情见结构化结果'


def read_evidence(path, default):
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique_object)
    except (OSError, ValueError):
        return default


def planning_review(items, groups, service_dir):
    if service_dir is None:
        return ''
    state = read_evidence(service_dir / 'service.json', {})
    try:
        path = Path(state['plan_path']).resolve()
        manifest = read_evidence(path, {})
        ready = {item['document_id']: item for item in manifest['documents'] if item['status'] == 'PLANNED'}
        if ready.keys() != items.keys() or manifest.get('group_plans', {}).keys() != groups.keys():
            raise ValueError('计划成员不一致')
        for scenario in build_public_plan(validated_documents(manifest))['documents']:
            if plan_hash(scenario) != items[scenario['document_id']]['scenario_digest']:
                raise ValueError('交付场景不一致')
        report = render_report(manifest).split('\n', 1)[1].strip()
        scopes = {}
        for identity, doc in ready.items():
            if doc.get('evidence_dir'):
                directory = Path(doc['evidence_dir']).resolve()
                if directory.is_relative_to(path.parent):
                    scopes[directory] = (doc['sql_plan'] or {}).get('group_id') or doc.get('scenario_id', identity)
        attempts, sessions = [], []
        for directory, unit in scopes.items():
            for candidate in sorted(directory.glob('data-candidate-*.json')):
                saved = read_evidence(candidate, {})
                if isinstance(saved, dict) and saved:
                    attempts.append([unit, saved.get('attempt'), saved.get('status'), saved.get('error_stage'),
                                     saved.get('reason'), saved.get('repaired')])
            for execution in sorted(directory.glob('opencode-*/execution.json')):
                saved = read_evidence(execution, {})
                if isinstance(saved, dict) and saved:
                    sessions.append([unit, execution.parent.name, saved.get('status'), saved.get('duration_seconds'),
                                     saved.get('tool_calls'), saved.get('model_steps'), saved.get('stages')])
        sections = [report]
        if attempts:
            sections += ['## SQL 候选、校验与修订', table(
                ['计划单位', '候选', '结果', '失败阶段', '已保存的校验依据', '修订'], attempts)]
        if sessions:
            sections += ['## SQL Agent 阶段记录', table(
                ['计划单位', '会话', '结果', '耗时（秒）', '工具调用', '模型轮次', '阶段'], sessions)]
        return '\n\n'.join(sections)
    except (KeyError, TypeError, ValueError, AttributeError, OSError):
        return '无法匹配资源服务的私有预处理计划，本节没有引用 SQL 或模型分析。'


class ExecutionReport:
    def __init__(self, plan, directory, output, workers, service_dir=None):
        self.root = directory.resolve()
        self.output = Path(output).resolve()
        self.events_path = self.root / 'timeline.jsonl'
        self.started = perf_counter()
        self.started_at = datetime.now().astimezone().isoformat(timespec='seconds')
        self.workers = workers
        self.items = {item['document_id']: item for item in plan['documents']}
        self.names = {identity: item['scenario_id']
                      for identity, item in self.items.items()}
        self.groups = plan.get('groups', {})
        self.batches = plan.get('batches', [])
        self.group_names = {identity: f'组 {index}' for index, identity in enumerate(self.groups, 1)}
        self.service_dir = service_dir
        self.review = planning_review(self.items, self.groups, service_dir)
        self.mutex, self.events, self.warning = Lock(), [], None
        self.events_path.touch(exist_ok=False)

    def event(self, name, **fields):
        with self.mutex:
            event = dict(at=datetime.now().astimezone().isoformat(timespec='milliseconds'),
                         elapsed=round(perf_counter() - self.started, 3), event=name, **fields)
            self.events.append(event)
            try:
                with self.events_path.open('a', encoding='utf-8') as stream:
                    stream.write(json.dumps(event, ensure_ascii=False) + '\n')
            except OSError as error:
                self.warning = type(error).__name__

    def link(self, path, label=None):
        path = Path(path).resolve()
        if not path.is_relative_to(self.root) or not path.is_file():
            return ''
        return f'[{label or path.name}]({quote(Path(os.path.relpath(path, self.output.parent)).as_posix())})'

    def render(self, report, state):
        results = {entry['document_id']: entry for entry in report['documents']}
        docs = list(results.values())
        cases = [case for entry in docs for case in entry.get('cases', [])]
        planned = sum(len(item['case_ids']) for item in self.items.values())
        with self.mutex:
            events, warning = self.events[:], self.warning
        timing = (f' · 已用 {perf_counter() - self.started:.1f} 秒' if state != 'PLANNED' else ' · 离线预览')
        out = ['# UI 自动化执行报告',
               f'{STATES[state]} · {self.started_at}{timing} · 并发上限 {self.workers}',
               '## 批次总览',
               table(['对象', '计划', '通过', '失败', '待执行或未执行'], [
                   ['文档', len(self.items), sum(d['status'] == 'PASS' for d in docs),
                    sum(d['status'] == 'FAIL' for d in docs), len(self.items) - len(docs)],
                   ['用例', planned, sum(c['status'] == 'PASS' for c in cases),
                    sum(c['status'] == 'FAIL' for c in cases), planned - len(cases)]]),
               self.link(self.events_path, '完整事件日志 JSONL') if events else '',
               self.link(self.root / 'execution.json', '结构化执行结果 JSON')]
        if warning:
            out.append('事件日志部分写入失败，已保留能读取的记录。' + cell(warning))
        out += ['## 执行场景 S′',
                f'{len(self.groups)} 个造数组覆盖 {sum(len(group["members"]) for group in self.groups.values())} 篇文档。'
                '执行端按依赖模块安排并发，实际执行顺序见时间线。']
        inventory = []
        for index, (identity, item) in enumerate(self.items.items(), 1):
            group = item.get('group_id')
            preparation = '组级准备' if group else {True: '独立造数', False: '无需造数'}.get(
                item.get('requires_setup'), '文档级准备')
            resources = item.get('resources', {})
            protected = ['全局'] if resources.get('exclusive') else resources.get('exclusive_tags', [])
            if scopes := resources.get('scopes', {}).get('exclusive'):
                protected = [f"{key} ({', '.join(scopes[key])})" if key in scopes else key for key in protected]
            protected = protected + ['跨单元碰撞 ' + key for key in resources.get('collision_tags', ())]
            inventory.append([self.names[identity], item.get('title'),
                              f'[{len(item["case_ids"])} 项](#execution-doc-{index})',
                              preparation, self.group_names.get(group), protected])
        out.append(table(['文档', '标题', '用例', '造数方式', '组', '独占范围'], inventory))
        out.extend(batch_section(self.batches, self.names, {key: group['members'] for key, group in self.groups.items()},
                                 docs=self.items))
        out.append('## 执行时间线')
        if events:
            out += ['正常心跳记录在完整日志中。此处展示资源等待、租约、用例、异常和清理。',
                    table(['经过时间', '事件', '文档或组', '用例', '结果与说明'], [
                        [f'{e["elapsed"]:.3f} s', EVENTS[e['event']],
                         self.names.get(e.get('document_id')) or self.group_names.get(e.get('group_id')),
                         e.get('case_id'), self.event_summary(e)] for e in events if e['event'] != 'HEARTBEAT'])]
        else:
            out.append('尚未启动执行。')
        if self.service_dir:
            proof = []
            for event in events:
                if event['event'] not in {'GROUP_ACTIVE', 'LEASE_ACTIVE', 'CLEANUP_RESULT'}:
                    continue
                if event['event'] == 'LEASE_ACTIVE' and self.items[event['document_id']].get('group_id'):
                    continue
                phase = 'teardown' if event['event'] == 'CLEANUP_RESULT' else 'setup'
                try:
                    lease = str(UUID(event['lease_id']))
                except (KeyError, ValueError, TypeError, AttributeError):
                    continue
                evidence = read_evidence(self.service_dir / 'leases' / lease / (phase + '.json'), {})
                if isinstance(evidence, dict):
                    fields = ('ok', 'status', 'registered_rows', 'setup_tables', 'rolled_back', 'remaining',
                              'sqlstate', 'table', 'column', 'constraint')
                    proof.append([lease, phase, event.get('status') or 'ACTIVE',
                                  {key: evidence[key] for key in fields if key in evidence} or '暂无服务端记录'])
            if proof:
                out += ['## SQL 实际执行与清理证明', table(['租约', '阶段', '调用结果', '数据库证明'], proof)]
        out.append('## 逐文档结果')
        for index, (identity, item) in enumerate(self.items.items(), 1):
            entry = results.get(identity, {})
            out.append(f'<a id="execution-doc-{index}"></a>')
            out.append(f'### {index}. {cell(self.names[identity])}')
            group = item.get('group_id')
            out.append(table(['原始场景', '计划用例', '组标识'], [
                [item['scenario_id'], '、'.join(item['case_ids']), group]]))
            resources = item.get('resources')
            if resources:
                out.append(table(['造数影响', 'UI 写入', '清理影响', '保持稳定', '所需状态'], [
                    [resources.get(key) for key in ('setup_tags', 'runtime_tags', 'cleanup_tags',
                                                    'stable_tags', 'required_states')]]))
            labels = ['文档 ' + STATES.get(entry.get('status'), '待执行'),
                      '清理 ' + STATES.get(entry.get('cleanup_status'), '待确认')]
            labels.extend(cell(error_code(entry[key])) for key in ('error', 'cleanup_error') if entry.get(key))
            out.append(' · '.join(labels))
            lease = self.link(self.root / identity / 'lease.json', '租约与清理详情')
            if lease:
                out.append(lease)
            if entry.get('cleanup_details'):
                out.append(table(['清理诊断', '记录值'], sorted(entry['cleanup_details'].items())))
            for number, case in enumerate(entry.get('cases', []), 1):
                out.append(f'#### {cell(case["case_id"])} · {cell(case.get("name", ""))} · {STATES[case["status"]]}')
                if case.get('error'):
                    out.append(cell(error_code(case['error'])))
                if case.get('steps'):
                    out.append(table(['原文前置', '原文步骤', '原文预期'], [[
                        case.get('preconditions'), case['steps'], case.get('expected')]]))
                observation = (case.get('browser_result') or {}).get('observation')
                if observation:
                    out.append('模型保存的执行摘要 · ' + cell(observation))
                if case.get('checks'):
                    out.append(table(['预期', '观察', '结果', '证据'], [
                        [check.get('expected'), check['observed'], STATES[check['status']],
                         ' · '.join(filter(None, map(self.link, check.get('evidence_refs', []))))]
                        for check in case['checks']]))
                evidence = self.root / identity / str(number)
                out.extend(self.browser_phases(evidence))
                links = [self.link(evidence / name, label) for name, label in (
                    ('case-result.json', '用例结果'), ('opencode-browser/events.json', '浏览器操作'),
                    ('opencode-browser/preparation/execution.json', '准备阶段用量'),
                    ('opencode-browser/execution/execution.json', '执行阶段用量'),
                    ('preparation.json', '准备阶段'), ('browser-cleanup.json', '浏览器停止证明'))]
                out.append(' · '.join(filter(None, links)))
        if self.review:
            out += ['# 预处理决策与配套 SQL',
                    '这里保留需求、依赖、冲突和造数判断依据。SQL 来自与本次运行匹配的预处理计划。',
                    self.review]
        return '\n\n'.join(filter(None, out)) + '\n'

    @staticmethod
    def browser_phases(evidence):
        out = []
        preparation = read_evidence(evidence / 'preparation.json', {})
        if isinstance(preparation, dict) and preparation.get('observed'):
            out.append('模型保存的准备判断 · ' + cell(preparation['observed']))
        for phase, label in (('preparation', '前置准备'), ('execution', '正式执行与验收')):
            directory = evidence / 'opencode-browser' / phase
            summary = read_evidence(directory / 'execution.json', {})
            events = read_evidence(directory / 'events.json', [])
            if not summary and not events:
                continue
            out.append('**' + label + '**')
            if isinstance(summary, dict) and summary:
                out.append(table(['阶段状态', '轮次', '耗时（秒）'],
                                 [[summary.get('status'), summary.get('turns'), summary.get('duration_seconds')]]))
            rows, step = [], 0
            for event in events if isinstance(events, list) else []:
                if not isinstance(event, dict):
                    continue
                part = event.get('part')
                part = part if isinstance(part, dict) else {}
                kind = event.get('type')
                if kind == 'step_start':
                    step += 1
                    rows.append([step, '开始', ''])
                elif kind == 'tool_use':
                    state = part.get('state')
                    state = state if isinstance(state, dict) else {}
                    tool = str(part.get('tool', ''))
                    arguments = state.get('input')
                    action = arguments.get('action') if isinstance(arguments, dict) else None
                    if isinstance(action, str) and re.fullmatch('[a-z_]{1,40}', action):
                        tool += ' / ' + action
                    rows.append([step, tool, state.get('status')])
                elif kind in {'step_finish', 'error'}:
                    rows.append([step, '结束' if kind == 'step_finish' else '异常', part.get('reason')])
            if rows:
                out.append(table(['轮次', '记录', '结果'], rows))
        return out

    @staticmethod
    def event_summary(event):
        details = [STATES.get(event.get('status'), event.get('status'))]
        if event.get('registered_rows') is not None:
            details.append(f'本次登记 {event["registered_rows"]} 行')
        if event.get('duration') is not None:
            details.append(f'耗时 {event["duration"]:.2f} 秒')
        if event.get('browser_stopped') is not None:
            details.append('浏览器已停止' if event['browser_stopped'] else '停止未确认')
        reason = event.get('reason')
        details.extend([STATES.get(reason, reason), event.get('lease_id')])
        return ' · '.join(filter(None, details))

    def save(self, report, state, *, strict=True):
        try:
            write_text(self.render(report, state), self.output)
        except OSError as error:
            if strict:
                raise
            with self.mutex:
                self.warning = type(error).__name__
