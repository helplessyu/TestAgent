"""离线单文件执行报告；默认显示已记录的调试内容。"""
import html
import json
import os
import re
from copy import deepcopy
from collections import Counter
from pathlib import Path
from urllib.parse import quote
from runtime.report import normalize_report_case, report_status

STAGES = {'read_input': '读取用例', 'assess': '自动化评估', 'check_capability': '能力检查', 'prepare_data': '准备数据', 'execute_test': '浏览器执行', 'cleanup': '清理恢复', 'report': '生成报告', 'run': '运行'}
STAGES.update(plan_scenario='场景复用评估', plan_resources='资源范围规划',
              )
STATUS = {'PASS': '通过', 'FAIL': '失败', 'SKIP': '跳过', 'INFO': '记录', 'UNKNOWN': '未记录', 'PENDING': '尚未执行'}
KINDS = {'json.repair': 'JSON 格式修复', 'node.start': '节点开始', 'node.end': '节点结束', 'route': '下一步路由', 'model.request': '模型请求', 'model.response': '模型最终回复', 'tool.request': '工具请求', 'tool.response': '工具返回', 'observation': '页面观察', 'decision': '公开决策', 'acceptance.plan': '验收方案', 'data.policy': '数据策略', 'data.setup': '造数记录', 'data.cleanup': '数据清理', 'ui.backup': '界面备份', 'ui.restore': '界面恢复', 'error': '错误', 'run.start': '运行开始', 'run.end': '运行结束'}
KINDS['acceptance.result'] = '验收结果'


def escape(value):
    return html.escape(str(value), quote=True)


def _pretty(value):
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, indent=2, default=str)


def _pre(value):
    return '<pre>{}</pre>'.format(escape(_pretty(value)))


def _details(title, value, opened=False):
    return '<details{}><summary>{}</summary>{}</details>'.format(' open' if opened else '', escape(title), _pre(value))


def _status(value):
    value = str(value or 'UNKNOWN').upper()
    value = {'OK': 'PASS', 'CLEAN': 'PASS', 'DIRTY': 'FAIL', 'SUPPORTED': 'PASS', 'NOT_NEEDED': 'SKIP', 'NOT_REQUIRED': 'SKIP', 'SKIPPED': 'SKIP'}.get(value, value)
    return report_status(value)


def _badge(value):
    status = _status(value)
    return '<span class="badge {}">{} · {}</span>'.format(status if status in STATUS else 'UNKNOWN', escape(status), escape(STATUS.get(status, '记录')))


def _read_json(path, default=None):
    try:
        return json.loads(path.read_text(encoding='utf-8-sig'))
    except (OSError, UnicodeError, ValueError, TypeError):
        return default


def _path(value):
    try:
        return Path(value).resolve() if value and isinstance(value, (str, os.PathLike)) else None
    except (OSError, ValueError, TypeError):
        return None


def _artifact_context(result):
    state = result.get('graph_state') or {}
    # Explicit API callers may choose their case evidence directory's location.
    explicit = _path(result.get('artifacts_dir'))
    if explicit and explicit.is_dir():
        return explicit, explicit
    refs = []
    refs.extend((state.get(key) or {}).get(field) for key, field in (('cleanup_result', 'details_ref'), ('test_result', 'cleanup_ref'), ('data_result', 'cleanup_ref')))
    for ref in refs:
        candidate = _path(ref)
        if candidate and candidate.exists():
            candidate = candidate if candidate.is_dir() else candidate.parent
            if candidate.parent.name == 'evidence':
                return candidate, candidate
    return None, None


def _safe_file(value, evidence_root, output):
    if not evidence_root or not isinstance(value, str) or re.match(r'^[a-z][a-z0-9+.-]*://|^javascript:|^data:', value, re.I):
        return None
    try:
        candidate = Path(value)
        candidate = (candidate if candidate.is_absolute() else evidence_root / candidate).resolve()
        if not candidate.is_file() or not candidate.is_relative_to(evidence_root.resolve()):
            return None
        return quote(os.path.relpath(candidate, output.parent).replace('\\', '/'), safe='/.-_~'), candidate
    except (OSError, ValueError, TypeError):
        return None


def _links(refs, evidence_root, output):
    links = []
    for ref in refs if isinstance(refs, list) else []:
        safe = _safe_file(ref, evidence_root, output)
        if safe:
            url, path = safe
            links.append('<a class="file-link" href="{}" target="_blank" rel="noopener">{}</a>'.format(escape(url), escape(path.name)))
    return ' '.join(dict.fromkeys(links)) or '<span class="muted">无可用证据文件</span>'


def _load_events(result, directory):
    state = result.get('graph_state') or {}
    candidates = [result.get('debug_trace_ref'), (state.get('run') or {}).get('debug_trace_ref')]
    if directory:
        candidates.append(directory / 'debug-trace.jsonl')
    case_id, run_id = str((result.get('case') or {}).get('case_id', '')), str(result.get('run_id', ''))
    warnings = []
    seen = set()
    for candidate in candidates:
        path = _path(candidate)
        if not path or not path.is_file() or path in seen:
            continue
        seen.add(path)
        if not directory or not path.is_relative_to(directory.resolve()):
            warnings.append('调试日志引用超出本用例证据目录，已拒绝读取。')
            continue
        events = []
        try:
            with path.open(encoding='utf-8-sig') as stream:
                for line_number, line in enumerate(stream, 1):
                    if not line.strip():
                        continue
                    try:
                        event = json.loads(line)
                        if not isinstance(event, dict):
                            raise ValueError('event must be an object')
                        if event.get('case_id') and case_id and str(event['case_id']) != case_id:
                            continue
                        if event.get('run_id') and run_id and str(event['run_id']) != run_id:
                            continue
                        events.append(event)
                    except (ValueError, TypeError):
                        warnings.append('调试日志第 {} 行损坏，已保留其余有效事件。'.format(line_number))
        except (OSError, UnicodeError):
            warnings.append('调试日志无法读取。')
        if events:
            return events, warnings, False
    return [], warnings, True


def _reconstruct(result, trace, acceptance):
    """Reconstruct only recorded facts; never invent prompts, order, or time."""
    events = []

    def add(stage, kind, title, data, status='INFO', source='graph_state'):
        events.append({'seq': len(events) + 1, 'stage': stage, 'kind': kind, 'title': title, 'status': status, 'source': source, 'data': data, 'historical': True})

    state = result.get('graph_state') or {}
    if state.get('input'):
        add('read_input', 'node.end', '已读取用例输入', {'source_path': state['input'].get('source_path')}, 'PASS')
    decision = state.get('decision') or result.get('assessment') or {}
    if decision:
        add('assess', 'decision', '自动化与数据需求评估', decision)
    if decision.get('tool_support'):
        add('check_capability', 'node.end', '执行器能力判断', {'support': decision['tool_support'], 'reason': decision.get('tool_support_reason')}, 'PASS' if decision['tool_support'] == 'SUPPORTED' else 'FAIL')
    if result.get('route'):
        add('assess', 'route', '评估后的路由', {'from': 'assess', 'to': result['route'], 'reason': decision.get('reason')})
    data = state.get('data_result') or result.get('data_plan')
    if data:
        add('prepare_data', 'data.setup', '数据准备结果', data, _status(data.get('status', 'INFO')))
    elif str(decision.get('needs_data', decision.get('needs_db_data', ''))).upper() == 'NO':
        add('prepare_data', 'data.policy', '无需准备数据', {'reason': '评估记录为无需造数'}, 'SKIP')
    if acceptance:
        add('execute_test', 'acceptance.plan', '原文预期的验收方案', acceptance, source='acceptance-plan.json')
    turns = [(e.get('turn', 0), 0, 'decision', e) for e in trace.get('decisions', []) if isinstance(e, dict)]
    turns += [(e.get('turn', 0), 1, 'tool.response', e) for e in trace.get('actions', []) if isinstance(e, dict)]
    for turn, _, kind, entry in sorted(turns, key=lambda x: (str(x[0]).zfill(12), x[1])):
        add('execute_test', kind, '第 {} 轮 · {}'.format(turn, '公开决策' if kind == 'decision' else '已执行动作'), entry, 'FAIL' if entry.get('error') else _status(entry.get('status', 'INFO')), 'browser-trace.json')
    for observation in trace.get('observations', []):
        if isinstance(observation, dict):
            add('execute_test', 'observation', '页面观察 {}（相对动作顺序未记录）'.format(observation.get('id', '')), observation, source='browser-trace.json')
    browser = result.get('browser_result') or state.get('test_result') or {}
    if browser:
        add('execute_test', 'node.end', '浏览器执行结果', browser, _status(browser.get('status')))
    cleanup = state.get('cleanup_result')
    if cleanup:
        values = [_status(cleanup[k]) for k in ('sql', 'ui') if k in cleanup]
        status = 'PASS' if values and all(v in ('PASS', 'SKIP') for v in values) else 'INFO'
        if 'FAIL' in values:
            status = 'FAIL'
        add('cleanup', 'node.end', '数据清理与界面恢复', cleanup, status)
    return events


def _decision_view(data):
    if not isinstance(data, dict):
        return _details('结构化决策', data, True)
    pieces = []
    for key, label in (('kind', '决策类型'), ('reason', '公开判断依据'), ('memory', '公开工作记忆'), ('action', '下一步操作'), ('checks', '验收判断'), ('acceptance_plan', '验收方案')):
        if key in data:
            pieces.append('<div class="decision-field"><b>{}</b>{}</div>'.format(escape(label), _pre(data[key])))
    pieces.append(_details('完整结构化决策', data, not pieces))
    return ''.join(pieces)


def _event_payload(event):
    data, kind = event.get('data') or {}, event.get('kind', '')
    if not isinstance(data, dict):
        return _pre(data)
    if kind == 'model.request':
        model = data.get('model') or ('保存模型项 ' + str(data['model_config_id']) if data.get('model_config_id') else '模型名未记录')
        meta = ' · '.join(str(value) for value in (data.get('service', '未记录'), model, data.get('request_id', '未记录')))
        return '<p class="muted">{}</p>{}{}{}'.format(escape(meta), _details('System Prompt · 系统提示词', data.get('system_prompt', '未记录')), _details('Input · 本次完整输入', data.get('input', '未记录')), _details('调用配置（不含凭据）', {k: v for k, v in data.items() if k not in {'system_prompt', 'input'}}))
    if kind == 'model.response':
        return _details('模型最终回复（公开内容）', data.get('content', '未记录'), True) + (_decision_view(data['parsed']) if data.get('parsed') is not None else '') + _details('调用信息 / Usage', {k: data[k] for k in ('request_id', 'duration_ms', 'usage', 'completed', 'completion_reason') if k in data})
    if kind == 'route':
        return '<p class="route">{} <span>→</span> {}</p><p><b>路由依据：</b>{}</p>'.format(escape(data.get('from', '当前节点')), escape(data.get('to', '未记录')), escape(data.get('reason', '未记录')))
    if kind == 'json.repair':
        meta = {k: v for k, v in data.items() if k not in {'original', 'corrected', 'diff', 'repair_log'}}
        return (_pre(meta) + (_details('修复前', data['original']) if 'original' in data else '')
                + (_details('修复后', data['corrected']) if 'corrected' in data else '')
                + (_details('修复差异', data['diff']) if 'diff' in data else '')
                + (_details('本地解析器修复记录', data['repair_log']) if 'repair_log' in data else ''))
    if kind == 'decision':
        return _decision_view(data.get('decision', data)) + (_pre(data['error']) if data.get('error') else '')
    if kind in ('tool.request', 'tool.response'):
        return _details('工具调用参数与返回', data, True)
    if kind == 'observation':
        return '<p>URL：{}</p>{}'.format(escape(data.get('url', '未记录')), _details('页面快照 / 操作结果', data))
    return _pre(data)


def _timeline(events, warnings, historical, evidence_root, output):
    hint = ('历史重建：仅展示已留存的 State / 浏览器轨迹；Prompt、时间与耗时未记录。观察与动作的精确对应顺序未知。' if historical and events else '详细日志未记录或未开启。启用 debug_trace 后重新执行，可查看 Prompt 与完整路由。' if not events else '按日志写入顺序展示，仅包含模型最终回复与公开决策。')
    rows = []
    for index, event in enumerate(events, 1):
        stage, status, kind = str(event.get('stage', 'run')), _status(event.get('status', 'INFO')), str(event.get('kind', ''))
        data = event.get('data') or {}
        refs = data.get('evidence_refs', data.get('evidence', [])) if isinstance(data, dict) else []
        timing = '时间未知 · 耗时未知' if event.get('historical') else '{} · 累计 {} ms'.format(event.get('time', '时间未记录'), event.get('elapsed_ms', '未知'))
        rows.append(('<details class="event" data-stage="{stage}" data-status="{status}"><summary><span class="seq">#{seq}</span>'
                     '<span class="event-title">{title}<small>{stage_label} / {kind}</small></span>{badge}</summary>'
                     '<div class="event-body"><p class="muted">{timing}<br>来源：{source}</p>{payload}{links}</div></details>').format(
                         stage=escape(stage), status=escape(status), seq=escape(event.get('seq', index)), title=escape(event.get('title') or KINDS.get(kind, kind)),
                         stage_label=escape(STAGES.get(stage, stage)), kind=escape(KINDS.get(kind, kind)), badge=_badge(status), timing=escape(timing),
                         source=escape(event.get('source', '未记录')), payload=_event_payload(event), links=_links(refs, evidence_root, output) if refs else ''))
    options = '<option value="">全部阶段</option>' + ''.join('<option value="{}">{}</option>'.format(k, v) for k, v in STAGES.items())
    statuses = '<option value="">全部状态</option>' + ''.join('<option value="{}">{} · {}</option>'.format(k, k, v) for k, v in STATUS.items())
    return ('<!-- DEBUG_TRACE:START --><section class="debug-trace" data-debug-trace="true"><div class="notice">DEBUG_TRACE · 调试记录<br>{}</div>{}'
            '<div class="filters"><input class="event-search" aria-label="搜索调试日志" placeholder="搜索 Prompt、判断依据、路由、工具输出…">'
            '<select class="stage-filter" aria-label="按阶段筛选">{}</select><select class="status-filter" aria-label="按状态筛选">{}</select>'
            '<button type="button" class="expand-events">展开当前事件</button><button type="button" class="collapse-events">折叠</button></div>'
            '<p class="event-count muted" aria-live="polite">共 {} 条记录</p><div class="timeline">{}</div><p class="filter-empty muted" hidden>没有符合筛选条件的事件。</p>'
            '</section><!-- DEBUG_TRACE:END -->').format(escape(hint), ''.join('<p class="warning">{}</p>'.format(escape(w)) for w in warnings), options, statuses, len(events), ''.join(rows))


def _stage_bar(events, decision=None):
    states = {stage: 'UNKNOWN' for stage in STAGES if stage != 'run'}
    for event in events:
        stage, kind, status = event.get('stage'), event.get('kind'), _status(event.get('status', 'INFO'))
        if stage not in states:
            continue
        if kind == 'node.end':
            states[stage] = status
        elif status == 'FAIL':
            states[stage] = status
        elif states[stage] == 'UNKNOWN':
            states[stage] = 'SKIP' if status == 'SKIP' else 'INFO'
    decision = decision or {}
    needs_data = str(decision.get('needs_data', decision.get('needs_db_data', ''))).upper()
    skipped_data_route = any(event.get('kind') == 'route' and isinstance(event.get('data'), dict)
                             and event['data'].get('from') == 'check_capability'
                             and event['data'].get('to') == 'execute_test' for event in events)
    if states['prepare_data'] == 'UNKNOWN' and needs_data == 'NO' and skipped_data_route:
        states['prepare_data'] = 'SKIP'
    states['report'] = 'PASS'  # This rendered page proves its own generation only.
    return '<ol class="stage-bar">{}</ol>'.format(''.join('<li class="{}"><span>{}</span><small>{}</small></li>'.format(status if status in STATUS else 'UNKNOWN', escape(STAGES[stage]), escape(STATUS.get(status, '记录'))) for stage, status in states.items()))


def _check_table(checks, plan, expected, evidence_root, output, partial=False, case_status=None):
    checks, plan = (checks if isinstance(checks, list) else []), (plan if isinstance(plan, list) else [])
    if not checks:
        status = 'FAIL' if case_status == 'FAIL' else 'UNKNOWN'
        observation = '用例未通过，此项未完成核验。' if status == 'FAIL' else '未记录逐项核对结果。'
        checks = [{**p, 'status': status, 'observation': observation} for p in plan if isinstance(p, dict)]
        checks = checks or [{'expected': line, 'status': status, 'observation': observation}
                            for line in str(expected or '').splitlines() if line.strip()]
    rows = []
    for index, check in enumerate(checks, 1):
        if not isinstance(check, dict):
            continue
        item = next((p for p in plan if isinstance(p, dict) and p.get('expectation_index') == check.get('expectation_index', index)), {})
        status = check.get('status')
        if not status and isinstance(check.get('passed'), bool):
            status = 'PASS' if check['passed'] else 'FAIL'
        ids = check.get('observation_ids') or []
        rows.append('<tr><td><b>{}</b></td><td>{}</td><td>{}</td><td>{}</td><td>{}<p class="muted">{}</p></td><td>{}</td></tr>'.format(
            escape(check.get('expected', check.get('criterion', item.get('expected', '未记录')))), escape(check.get('method', item.get('method', '未记录'))), _badge(status),
            escape('原文预期' if check.get('basis', item.get('basis')) == 'original_expected' else check.get('basis', item.get('basis', '未记录'))), escape(check.get('observation', check.get('observed', '未记录'))),
            escape('观察编号：' + ', '.join(map(str, ids))) if ids else '', _links(check.get('evidence', check.get('evidence_refs', [])), evidence_root, output)))
    note = '<p class="notice">当前用例存在已执行的浏览器动作，尚无完整验收表；请查看时间线。</p>' if partial else ''
    return note + '<div class="table-scroll"><table><thead><tr><th>原文预期</th><th>检查方法</th><th>结果</th><th>判断依据</th><th>实际观察</th><th>证据</th></tr></thead><tbody>{}</tbody></table></div>'.format(''.join(rows) or '<tr><td colspan="6">未记录验收项。</td></tr>')


def _gallery(browser, trace, evidence_root, output, screenshots=None, unavailable=None):
    refs, labels, seen, figures = [], {}, set(), []
    extra_refs = list(browser.get('evidence') or [])
    notes = {}
    for check in browser.get('checks') or []:
        extra_refs.extend(check.get('evidence', check.get('evidence_refs', [])))
    for screenshot in screenshots or []:
        ref = screenshot.get('path')
        if not ref:
            continue
        refs.append(ref)
        stage = {'preparation': '前置准备', 'execution': '正式执行', 'verification': '预期核验', 'failure': '失败现场'}.get(screenshot.get('stage'), '截图')
        labels[ref] = stage + ' · ' + str(screenshot.get('label', '页面现场'))
        notes[ref] = screenshot.get('note', '')
    refs.extend(extra_refs)
    for observation in trace.get('observations', []):
        if isinstance(observation, dict):
            for ref in observation.get('evidence_refs') or []:
                refs.append(ref)
                labels[ref] = observation.get('id', '')
    for ref in refs:
        safe = _safe_file(ref, evidence_root, output)
        if not safe:
            continue
        url, path = safe
        if path.suffix.lower() not in ('.png', '.jpg', '.jpeg', '.webp', '.gif') or url in seen:
            continue
        seen.add(url)
        figures.append('<figure><a href="{url}" target="_blank" rel="noopener"><img src="{url}" loading="lazy" alt="{label}"></a><figcaption><b>{label}</b><p>{note}</p>{name}</figcaption></figure>'.format(url=escape(url), name=escape(path.name), label=escape(labels.get(ref, '截图')), note=escape(notes.get(ref, ''))))
    content = '<p class="muted">{} 张真实截图；点击查看原图。链接仅指向本轮 evidence 目录中存在的文件。</p><div class="gallery">{}</div>'.format(len(figures), ''.join(figures)) if figures else '<p class="muted">未记录可用截图。</p>'
    for item in unavailable or []:
        reason = str(item.get('reason', '未返回截图'))
        content += '<p class="notice">未能采集「{}」：{}</p>'.format(escape(item.get('label', '页面现场')), escape(reason))
    return content


def _metrics_view(value):
    if not isinstance(value, dict):
        return '<p class="notice">耗时与模型用量未记录；不能视为零消耗。</p>'
    usage = value.get('model_usage') or {}
    seconds = value.get('duration_seconds', value.get('case_duration_seconds'))
    duration = '{:,.3f} 秒'.format(seconds) if isinstance(seconds, (int, float)) else '未记录'
    missing = value.get('unmetered_cases', 0)

    def tokens(key):
        if (usage.get('field_coverage') or {}).get(key):
            return '{:,}'.format(usage.get(key, 0))
        return '0' if usage.get('requests') == 0 and not missing else '未返回'

    cards = [('运行耗时', duration), ('已记录 Token', tokens('total_tokens')),
             ('模型接口请求', str(usage.get('requests', '未记录'))),
             ('未返回用量', '{} 个请求'.format(usage.get('requests_without_usage', 0)))]
    content = '<h3>耗时与模型用量</h3><div class="usage-grid">' + ''.join(
        '<div class="metric"><span>{}</span><strong>{}</strong></div>'.format(escape(k), escape(v)) for k, v in cards) + '</div>'
    content += '<p class="muted">输入 Token：{} · 输出 Token：{} · 缓存命中输入：{} · 缓存未命中输入：{}</p>'.format(
        tokens('prompt_tokens'), tokens('completion_tokens'), tokens('prompt_cache_hit_tokens'), tokens('prompt_cache_miss_tokens'))
    if value.get('started_at'):
        content += '<p class="case-meta">开始：{} · 结束：{}</p>'.format(escape(value['started_at']), escape(value.get('ended_at') or '运行中'))
    content += '<p class="muted">部分字段用量：{} 个请求 · 请求失败：{} 次 · 未记录统计的用例：{} 条。请求数包含重试；Chat2DB 内部调用次数和未返回的 Token 不在已记录合计中。</p>'.format(
        usage.get('requests_with_partial_usage', 0), usage.get('failed_requests', 0), missing)
    if not usage.get('usage_complete', False):
        content += '<p class="warning">用量不完整：以上仅为已返回字段的合计，不是全链路总消耗。</p>'
    if value.get('persistence_error'):
        content += '<p class="warning">本用例统计文件写入失败：{}</p>'.format(escape(value['persistence_error']))
    timings, stages = value.get('stage_timings') or {}, value.get('by_stage') or {}
    names = [k for k in STAGES if k in timings or k in stages]
    names.extend(k for k in stages if k not in names)
    rows = []
    for name in names:
        stage = stages.get(name) or {}
        known = (stage.get('field_coverage') or {}).get('total_tokens')
        total = '{:,}'.format(stage.get('total_tokens', 0)) if known else '未返回' if stage.get('requests') else '—'
        elapsed = '{:.3f}'.format(timings[name]) if name in timings else '未记录'
        rows.append('<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>'.format(
            escape(STAGES.get(name, name)), elapsed, stage.get('requests', 0), total,
            stage.get('requests_without_usage', 0)))
    if rows:
        content += '<div class="table-scroll"><table class="usage-table"><thead><tr><th>阶段</th><th>耗时（秒）</th><th>接口请求数</th><th>已记录 Token</th><th>未返回用量</th></tr></thead><tbody>{}</tbody></table></div>'.format(''.join(rows))
    return content


def _test_data_row(source, data, evidence):
    count = data.get('created_row_count')
    recorded = '<p><b>已核对 {} 条</b></p>'.format(count) if type(count) is int else ''
    resources = data.get('resources')
    fields, tables = {}, []
    if isinstance(resources, dict):
        for name, value in resources.items():
            if not (isinstance(value, list) and value and all(isinstance(item, dict) and item for item in value)):
                fields[name] = value
                continue
            columns = dict.fromkeys(key for item in value for key in item)
            header = ''.join('<th scope="col">{}</th>'.format(escape(key)) for key in columns)
            rows = ''.join('<tr>{}</tr>'.format(''.join(
                '<td>{}</td>'.format(escape(_pretty(item.get(key, '—')))) for key in columns)) for item in value)
            tables.append(('<p><b>{}</b></p><div class="table-scroll"><table class="resource-table">'
                           '<thead><tr>{}</tr></thead><tbody>{}</tbody></table></div>').format(escape(name), header, rows))
    elif resources:
        recorded += _pre(resources)
    if data.get('summary'):
        fields = {'数据摘要': data['summary'], **fields}
    recorded += ''.join(tables)
    if fields:
        recorded += _details('其他数据字段', fields) if tables else _pre(fields)
    return '<tr><th scope="row">{}</th><td>{}</td><td>{}</td></tr>'.format(
        escape(source), recorded or '<span class="muted">未记录数据明细</span>', evidence)


def _render_case(document, raw_result, index, scenario_index, output):
    directory, evidence_root = _artifact_context(raw_result)
    result = normalize_report_case(deepcopy(raw_result))
    case, state = result.get('case') or {}, result.get('graph_state') or {}
    browser = result.get('browser_result') or state.get('test_result') or {}
    trace = _read_json(directory / 'browser-trace.json', {}) or {} if directory else {}
    plan_doc = _read_json(directory / 'acceptance-plan.json', {}) or {} if directory else {}
    checks_doc = _read_json(directory / 'browser-checks.json', {}) or {} if directory else {}
    trace = trace if isinstance(trace, dict) else {}
    plan_doc = plan_doc if isinstance(plan_doc, dict) else {'items': plan_doc} if isinstance(plan_doc, list) else {}
    checks_doc = checks_doc if isinstance(checks_doc, dict) else {}
    screenshots = _read_json(directory / 'screenshot-index.json', {}) or {} if directory else {}
    if (not isinstance(screenshots, dict) or screenshots.get('run_id') != result.get('run_id')
            or screenshots.get('case_id') != case.get('case_id')):
        screenshots = {}
    plan = plan_doc.get('items') or trace.get('acceptance_plan') or []
    events, warnings, historical = _load_events(raw_result, directory)
    if historical:
        events = _reconstruct(result, trace, plan)
    checks, extra = browser.get('checks') or checks_doc.get('checks') or [], checks_doc.get('additional_checks') or []
    error, assessment = result.get('error') or result.get('cleanup_error'), result.get('assessment') or state.get('decision') or {}
    overview = '<div class="overview-grid"><section><h3>执行结论</h3><p>{}</p>{}</section><section><h3>判断与路由</h3><p><b>{}</b></p><p>{}</p></section></div>'.format(
        escape(browser.get('observation', browser.get('summary', (state.get('final_result') or {}).get('summary', '未记录浏览器结论。')))),
        '<p class="warning">{}</p>'.format(escape(error)) if error else '', escape(result.get('route', '路由未记录')), escape(assessment.get('reason', '公开判断依据未记录。')))
    overview += _details('原始用例 · 步骤 / 预期',
                         {key: case.get(key, '未记录') for key in ('preconditions', 'steps', 'expected')})
    if result.get('resources'):
        overview += _details('并行读写范围', result['resources'])
    data_rows = []
    data_result = state.get('data_result') or result.get('data_plan') or {}
    test_data = data_result.get('test_data') or {}
    case_data = test_data
    if data_result.get('status') == 'READY' and case_data:
        evidence = '<p>本用例数据准备已核对</p>' + _links(
            ['setup-execution.json', data_result.get('plan_ref')], evidence_root, output)
        data_rows.append(_test_data_row('Text2SQL · 本用例', case_data, evidence))
    overview += '<details open><summary>本轮测试数据</summary><div class="event-body">'
    if data_rows:
        overview += ('<div class="table-scroll"><table class="test-data-table"><thead><tr>'
                     '<th>来源</th><th>数据记录</th><th>依据</th></tr></thead><tbody>{}</tbody></table></div>').format(''.join(data_rows))
    else:
        overview += '<p class="muted">未记录本轮测试数据。</p>'
    data_plan = result.get('data_plan') or state.get('data_result')
    if data_plan:
        overview += _details('数据方案与执行记录', data_plan)
    overview += '</div></details>'
    overview += _details('清理恢复结果', state.get('cleanup_result') or {'status': result.get('cleanup_status', '未记录'), 'error': result.get('cleanup_error')})
    provenance = _read_json(directory / 'opencode-browser' / 'skill-provenance.json', {}) if directory else {}
    if provenance:
        overview += _details('OpenCode · 现成 agent-browser skill 加载证明', provenance)
    tabs = [('overview', '用例概览', overview), ('timeline', '调试时间线 · {}'.format(len(events)), _timeline(events, warnings, historical, evidence_root, output)),
            ('checks', '验收核对 · {}'.format(len(checks)), _check_table(checks, plan, case.get('expected'), evidence_root, output,
                partial=bool(trace.get('actions') and not checks), case_status=result.get('status'))),
            ('gallery', '截图证据', _gallery(browser, trace, evidence_root, output, screenshots.get('screenshots'), screenshots.get('unavailable'))), ('state', '原始 State', _details('Graph State', state or '旧版入口未保存 Graph State。', True))]
    if extra:
        tabs[2] = ('checks', tabs[2][1], tabs[2][2] + '<h3>补充检查（与原文预期分开）</h3>' + _check_table(extra, [], '', evidence_root, output))
    buttons, panels = [], []
    for key, label, content in tabs:
        debug = ' data-debug-trace="true"' if key == 'timeline' else ''
        buttons.append('<button type="button" role="tab" id="tab-{i}-{key}" aria-controls="panel-{i}-{key}" aria-selected="{selected}" data-tab="{key}"{debug}>{label}</button>'.format(i=index, key=key, selected='true' if key == 'overview' else 'false', debug=debug, label=escape(label)))
        panels.append('<section class="tab-panel" role="tabpanel" id="panel-{i}-{key}" aria-labelledby="tab-{i}-{key}" data-panel="{key}"{hidden}{debug}>{content}</section>'.format(i=index, key=key, hidden='' if key == 'overview' else ' hidden', debug=debug, content=content))
    return ('<article class="case" id="case-{i}"><div class="case-heading"><div><p class="eyebrow">CASE {number}</p><h2>{title}</h2></div>{badge}</div>'
            '<p class="case-meta">用例：{case_id}<br>运行：{run_id}<br>场景文件：{source}<br>清理：{cleanup}</p>{stages}'
            '<div class="tabs" role="tablist" aria-label="用例详情">{buttons}</div>{panels}</article>').format(i=index, number=index + 1,
                title=escape(case.get('name', '未命名用例')), badge=_badge(result.get('status')), case_id=escape(case.get('case_id', '未记录')),
                run_id=escape(result.get('run_id', '未记录')), source=escape(document.get('source_path', '未记录')), cleanup=escape(result.get('cleanup_status', '未记录')),
                stages=_stage_bar(events, state.get('decision') or assessment), buttons=''.join(buttons), panels=''.join(panels))


CSS = r'''
.test-data-table{min-width:480px}.test-data-table>thead th:nth-child(1){width:14%}.test-data-table>thead th:nth-child(2){width:66%}.test-data-table>thead th:nth-child(3){width:20%}.test-data-table td{max-width:none}.resource-table{min-width:0;table-layout:auto}.resource-table th{width:auto}.resource-table th,.resource-table td{min-width:0;padding:7px 9px}
.usage-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:12px 0}.usage-grid .metric strong{font-size:23px;overflow-wrap:anywhere}.usage-table{min-width:620px;table-layout:auto}.usage-table th{width:auto!important}.usage-table td{min-width:0!important;max-width:none!important}@media(max-width:750px){.usage-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
:root{color-scheme:light;--ink:#14243a;--muted:#66768a;--line:#dce5ef;--blue:#275ede;--green:#168262;--red:#c34848;--amber:#9b6a10}*{box-sizing:border-box}body{margin:0;background:#f1f5fa;color:var(--ink);font:14px/1.65 system-ui,-apple-system,'Segoe UI','Microsoft YaHei',sans-serif}main{max-width:1460px;margin:auto;padding:36px 32px 80px}h1{font-size:32px;letter-spacing:-1px;margin:5px 0 12px}h2{font-size:22px;margin:3px 0 10px}h3{font-size:16px;margin:12px 0}p{margin:8px 0}.eyebrow{font-size:11px;letter-spacing:1.8px;color:var(--blue);font-weight:800}.muted,small{color:var(--muted)}.topline,.case-heading,.filters{display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap}.summary-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;margin:22px 0 16px}.metric{background:white;border:1px solid var(--line);border-radius:12px;padding:17px 21px}.metric strong{display:block;font-size:30px;line-height:1.25}.metric span{color:var(--muted)}.metric.PASS strong{color:var(--green)}.metric.FAIL strong{color:var(--red)}.distribution{display:flex;height:9px;border-radius:10px;overflow:hidden;background:#dfe6ef}.distribution span{min-width:2px}.distribution .PASS{background:var(--green)}.distribution .FAIL{background:var(--red)}.distribution .UNKNOWN{background:#9aa7b6}.legend{display:flex;gap:18px;flex-wrap:wrap;margin:8px 0 22px;font-size:12px;color:var(--muted)}.case{background:#fff;border:1px solid var(--line);border-radius:16px;padding:25px;margin:24px 0;box-shadow:0 4px 18px #16345905}.case-heading{align-items:flex-start}.case-meta{font-size:12px;color:var(--muted);overflow-wrap:anywhere}.badge{font-weight:700;border-radius:7px;white-space:nowrap;font-size:11px;display:inline-block;padding:4px 9px;background:#edf1f5;color:#66768a}.badge.PASS{background:#e4f5ed;color:var(--green)}.badge.FAIL{background:#fce9e7;color:var(--red)}.badge.INFO{background:#eaf0ff;color:var(--blue)}.badge.SKIP{background:#f0edfa;color:#765a9b}.stage-bar{list-style:none;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,100px),1fr));gap:6px;padding:0;margin:12px 0}.stage-bar li{border-top:3px solid #cbd5e0;background:#f6f8fb;padding:5px 7px;border-radius:4px;font-size:12px;line-height:1.4}.stage-bar span,.stage-bar small{display:block}.stage-bar small{font-size:11px}.stage-bar .PASS{border-color:var(--green)}.stage-bar .FAIL{border-color:var(--red)}.stage-bar .INFO{border-color:var(--blue)}.stage-bar .SKIP{border-color:#9172bc}.tabs{display:flex;gap:5px;border-bottom:1px solid var(--line);overflow:auto;margin:14px 0 20px}button,input,select{font:inherit}button{border:1px solid var(--line);background:#fff;border-radius:7px;padding:7px 12px;cursor:pointer;color:var(--ink)}button:hover{background:#edf3ff}.tabs button{white-space:nowrap;border:0;border-bottom:3px solid transparent;border-radius:0;padding:12px 15px;color:var(--muted)}.tabs button[aria-selected=true]{border-color:var(--blue);color:var(--blue);font-weight:700}button:focus-visible,input:focus-visible,select:focus-visible,summary:focus-visible{outline:3px solid #8dafff;outline-offset:2px}.overview-grid{display:grid;grid-template-columns:1.2fr 1fr;gap:30px;margin-bottom:15px}.overview-grid>section{background:#f7f9fc;border-radius:10px;padding:14px 18px}details{border:1px solid var(--line);border-radius:8px;margin:10px 0;overflow:hidden}summary{padding:11px 14px;cursor:pointer;font-weight:600}details>pre{margin:0;border-radius:0}pre{background:#f6f8fb;border-radius:7px;padding:13px 16px;margin:8px 0;white-space:pre-wrap;overflow-wrap:anywhere;font:12px/1.7 ui-monospace,Consolas,monospace;max-height:600px;overflow:auto}table{width:100%;table-layout:fixed;border-collapse:collapse;min-width:1100px;font-size:12px}th:nth-child(1){width:17%}th:nth-child(2){width:20%}th:nth-child(3){width:9%}th:nth-child(4){width:10%}th:nth-child(5){width:29%}th:nth-child(6){width:15%}th,td{border-bottom:1px solid var(--line);padding:12px;vertical-align:top;text-align:left;white-space:pre-wrap;overflow-wrap:anywhere}th{background:#f1f5fa;color:#40546e;font-size:11px}td:first-child{min-width:150px}td:nth-child(2){max-width:320px}td:nth-child(5){min-width:200px}.table-scroll{overflow:auto;border:1px solid var(--line);border-radius:8px}.file-link{font-size:11px;display:inline-block;margin:2px 6px 2px 0;color:var(--blue);word-break:break-all}.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:15px}.gallery figure{margin:0;border:1px solid var(--line);border-radius:9px;overflow:hidden;background:#f7f9fc}.gallery img{display:block;width:100%;height:210px;object-fit:contain;background:#e8edf4}.gallery figcaption{font-size:11px;padding:9px 12px;color:var(--muted)}.notice{background:#edf3ff;border-left:3px solid var(--blue);padding:12px 15px;font-size:12px;margin:12px 0}.warning{background:#fff3df;border-left:3px solid #dba349;padding:12px;color:#81580e;overflow-wrap:anywhere}.filters{justify-content:flex-start;background:#f7f9fc;padding:12px;border-radius:8px}.filters input{min-width:200px;flex:1}.filters input,.filters select{border:1px solid var(--line);padding:8px;border-radius:6px;background:white}.timeline{border-left:2px solid #dce6f6;padding-left:16px;margin:15px 0}.event>summary{display:flex;align-items:center;gap:12px;font-weight:500}.event .seq{font:11px ui-monospace,monospace;color:var(--muted);min-width:36px}.event-title{flex:1;overflow-wrap:anywhere}.event-title small{display:block;font-size:10px}.event-body{border-top:1px solid var(--line);padding:12px 18px}.event-body>p{font-size:12px}.decision-field>b{font-size:12px;color:#425a79}.route{font-weight:750;font-size:17px!important}.route span{color:var(--blue);margin:0 13px}[hidden]{display:none!important}footer{color:var(--muted);font-size:12px;margin-top:25px}.empty{padding:35px;text-align:center;color:var(--muted)}@media(max-width:900px){main{padding:22px 14px}.summary-grid{grid-template-columns:repeat(3,1fr)}.gallery{grid-template-columns:repeat(2,1fr)}.overview-grid{grid-template-columns:1fr;gap:10px}.case{padding:17px}}@media(max-width:550px){.summary-grid{grid-template-columns:repeat(2,1fr)}.gallery{grid-template-columns:1fr}.event>summary{flex-wrap:wrap}.event-title{min-width:120px}.filters>*{width:100%}.tabs button{padding:10px}.topline{display:block}}@media print{main{max-width:none;padding:0}.filters,.tabs,[data-debug-trace]{display:none!important}.tab-panel[data-panel=overview],.tab-panel[data-panel=checks]{display:block!important}.case{break-inside:avoid;box-shadow:none}.summary-grid{grid-template-columns:repeat(3,1fr)}pre{max-height:none}.gallery img{height:auto}}
'''

JS = r'''
document.querySelectorAll('.case').forEach(card=>{
 const tabs=[...card.querySelectorAll('[data-tab]')];
 const select=button=>{tabs.forEach(tab=>tab.setAttribute('aria-selected',String(tab===button)));card.querySelectorAll('[data-panel]').forEach(panel=>panel.hidden=panel.dataset.panel!==button.dataset.tab)};
 tabs.forEach(button=>{button.addEventListener('click',()=>select(button));button.addEventListener('keydown',event=>{if(!['ArrowRight','ArrowLeft','Home','End'].includes(event.key))return;event.preventDefault();const visible=tabs.filter(tab=>tab.isConnected);const next=event.key==='Home'?0:event.key==='End'?visible.length-1:(visible.indexOf(button)+(event.key==='ArrowRight'?1:-1)+visible.length)%visible.length;visible[next].focus();select(visible[next])})});
 const debug=card.querySelector('.debug-trace');if(!debug)return;
 const events=[...debug.querySelectorAll('.event')],search=debug.querySelector('.event-search'),stage=debug.querySelector('.stage-filter'),status=debug.querySelector('.status-filter');
 const filter=()=>{let count=0;const term=search.value.trim().toLocaleLowerCase();events.forEach(event=>{event.hidden=!!((stage.value&&event.dataset.stage!==stage.value)||(status.value&&event.dataset.status!==status.value)||(term&&!event.textContent.toLocaleLowerCase().includes(term)));if(!event.hidden)count++});debug.querySelector('.event-count').textContent=`显示 ${count} / ${events.length} 条记录`;debug.querySelector('.filter-empty').hidden=count!==0};
 search.addEventListener('input',filter);stage.addEventListener('change',filter);status.addEventListener('change',filter);
 debug.querySelector('.expand-events').addEventListener('click',()=>events.filter(event=>!event.hidden).forEach(event=>event.open=true));debug.querySelector('.collapse-events').addEventListener('click',()=>events.forEach(event=>event.open=false));
});
'''


def _document_section(document, index):
    record = document.get('document_run') or {}
    if not record:
        return ''
    preconditions = document.get('source_preconditions')
    if preconditions is None:
        preconditions = dict.fromkeys((result.get('case') or {}).get('preconditions')
                                      for result in document.get('cases', []))
    original = ''.join(_pre(text) for text in preconditions if isinstance(text, str) and text.strip())
    return ('<section class="case" id="document-run-{}"><h2>文档运行 · {}</h2>{}'
            '<h3>原始前置条件</h3>{}{}</section>').format(
                index, escape(document.get('title', '')), _badge(record.get('status')),
                original, _details('沙箱与清理记录', record))


def write_html(report, output: Path):
    """Render escaped recorded facts and validated local evidence links."""
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    documents = report.get('documents', [])
    cases = [(index, document, result) for index, document in enumerate(documents) for result in document.get('cases', [])]
    counts, total = Counter(_status(result.get('status')) for _, _, result in cases), len(cases)
    cards = [('用例总数', total, 'UNKNOWN'), ('通过', counts['PASS'], 'PASS'), ('失败', counts['FAIL'], 'FAIL')]
    metrics = ''.join('<div class="metric {}"><span>{}</span><strong>{}</strong></div>'.format(status, label, count) for label, count, status in cards)
    usage_section = _metrics_view(report.get('metrics'))
    segments = ''.join('<span class="{}" style="width:{:.3f}%" title="{}: {}"></span>'.format(status if status in STATUS else 'UNKNOWN', count * 100 / max(total, 1), escape(status), count) for status, count in counts.items())
    legend = ''.join('<span>{} · {} {}</span>'.format(escape(status), escape(STATUS.get(status, '其他')), count) for status, count in counts.items())
    sections = ''.join(_document_section(document, index) for index, document in enumerate(documents))
    sections += ''.join(_render_case(document, result, index, scenario_index, output)
                        for index, (scenario_index, document, result) in enumerate(cases))
    if report.get('input_errors'):
        sections = '<div class="warning"><b>输入错误</b>{}</div>'.format(_pre(report['input_errors'])) + sections
    summary = {'mode': report.get('mode', '未记录'), 'summary': report.get('summary') or {}, 'halted': report.get('halted', False)}
    page = ('<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>E2E 执行与调试报告</title><style>{css}</style></head><body><main><header><div class="topline"><div><p class="eyebrow">EXECUTION REPORT / LOCAL ARTIFACT</p>'
            '<h1>E2E 执行与调试报告</h1></div><span class="badge INFO">{mode}</span></div>'
            '<div class="summary-grid">{metrics}</div>{usage_section}<div class="distribution" role="img" aria-label="执行结果分布">{segments}</div><div class="legend">{legend}</div>'
            '</header>{sections}{summary}'
            '<footer>离线报告 · 所有动态文本均转义 · 未记录的阶段不标记为成功。</footer>'
            '</main><script>{js}</script></body></html>').format(css=CSS, mode=escape(summary['mode']), metrics=metrics, usage_section=usage_section, segments=segments, legend=legend,
                sections=sections or '<div class="empty">此报告没有用例执行记录。</div>', summary=_details('运行汇总', summary), js=JS)
    output.write_text(page, encoding='utf-8')
