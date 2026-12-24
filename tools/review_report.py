"""Offline human review of saved preprocessing plans; no model or database calls.

Run: python -m tools.review_report PATH/TO/preprocess-plan.json
"""
import argparse
from collections import Counter, defaultdict
from html import escape
import json
from pathlib import Path

from adapters import load_platform
from parsers.markdown_parser import read_scenario
from contracts.browser import auxiliary_api
from runtime.resource_service import build_public_plan, validated_documents
from workflow.resource_analysis import document_conflicts, feature_schedule, parallel_batches


def cell(value):
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False)
    return escape(str(value if value is not None else '—'), quote=False).replace('\\', '\\\\').replace('|', '\\|').replace('\n', '<br>')


def table(headers, rows):
    return '\n'.join(['| ' + ' | '.join(map(cell, headers)) + ' |',
                      '| ' + ' | '.join('---' for _ in headers) + ' |'] +
                     ['| ' + ' | '.join(map(cell, row)) + ' |' for row in rows])


def block(value, language=''):
    value = str(value or '未保存')
    fence = '```'
    while fence in value:
        fence += '`'
    return fence + language + '\n' + value + '\n' + fence



_PROTECTED_NOTE_PREFIXES = (
    '唯一索引无法精确编译，按业务模块互斥：',
    '排他约束按业务模块互斥：',
    '唯一键默认值无法确定，按业务模块互斥：',
    '唯一值无法确定，按业务模块互斥：',
    '无法精确确定显式主键范围：',
    '未确认数据库主键分配方式：',
)
_COLLISION_NOTE_PREFIX = '批内固定身份或唯一值重叠，模块独占：'
_GLOBAL_NOTE_KEYWORDS = (
    '共享组规划失败的成员独立串行执行',
    '缺少明确的结构化范围',
    '按独占处理',
    '未知跨表依赖',
    '影响范围未知的默认表达式',
    '未确认的关联',
    '不支持或有歧义的关联',
    '唯一键元数据不完整',
    '未建模的 setup 触发器写入',
    '全局或未知范围',
    '无法界定',
    '未知写入',
)


def _tag_rule_reasons(doc, tag):
    reasons = []
    for note in doc.get('scope_notes') or []:
        if not isinstance(note, str):
            continue
        matched = None
        for prefix in _PROTECTED_NOTE_PREFIXES:
            if note.startswith(prefix):
                suffix = note[len(prefix):]
                if suffix == tag:
                    matched = prefix.rstrip('：')
                elif suffix.startswith(tag + '.'):
                    matched = note
                break
        if matched is None and note.startswith(_COLLISION_NOTE_PREFIX):
            tables = [part.strip() for part in note[len(_COLLISION_NOTE_PREFIX):].split(',')]
            if tag in tables:
                matched = '批内固定身份或唯一值重叠，按模块独占'
        if matched and matched not in reasons:
            reasons.append(matched)
    return reasons


def exclusive_reasons(doc):
    resources = doc.get('resources') or {}
    states = (doc.get('analysis') or {}).get('scene', {}).get('shared_states') or []
    reasons = []
    if resources.get('exclusive'):
        found = []
        for state in states:
            if state.get('key') == 'global' and state.get('mode') == 'modify':
                found.append('global（共享状态修改）：' + (state.get('reason') or '声明影响全局状态'))
        for target in doc.get('target_conditions') or []:
            if target.get('kind') in {'global', 'unknown'}:
                found.append('global（目标范围）：' + (target.get('evidence') or target['kind']))
        for note in doc.get('scope_notes') or []:
            if isinstance(note, str) and any(keyword in note for keyword in _GLOBAL_NOTE_KEYWORDS):
                found.append('global（规则保护）：' + note)
        if not found:
            found.append('global：声明为全局独占（未保存具体说明）')
        for item in found:
            if item not in reasons:
                reasons.append(item)
    for tag in sorted(set(resources.get('exclusive_tags', ())) | set(resources.get('collision_tags', ()))):
        found = []
        for state in states:
            if state.get('key') == tag and state.get('mode') == 'mutex':
                found.append(f"{tag}（临时执行互斥）：{state['reason']}")
            if state.get('key') == tag and state.get('mode') == 'modify':
                detail = state.get('reason') or '声明修改共享集合/配置'
                found.append(f'{tag}（共享状态修改）：{detail}')
        for note in _tag_rule_reasons(doc, tag):
            found.append(f'{tag}（规则保护）：{note}')
        if not found:
            found.append(f'{tag}：声明为模块独占（未保存具体说明）')
        for item in found:
            if item not in reasons:
                reasons.append(item)
    return reasons


def constraint_reasons(doc, predecessors=()):
    reasons = list(exclusive_reasons(doc))
    resources = doc.get('resources') or {}
    states = (doc.get('analysis') or {}).get('scene', {}).get('shared_states') or []
    for tag in resources.get('stable_tags') or []:
        matched = [s.get('reason') or '验收期间保持不变' for s in states
                   if s.get('key') == tag and s.get('mode') == 'stable']
        for detail in (matched or ['验收期间保持不变']):
            entry = f'{tag}（保持稳定）：{detail}'
            if entry not in reasons:
                reasons.append(entry)
    for key, val in sorted((resources.get('required_states') or {}).items()):
        matched = [s.get('reason') or '执行前依赖特定状态' for s in states
                   if s.get('key') == key and s.get('mode') == 'require']
        for detail in (matched or ['执行前依赖特定状态']):
            entry = f'{key}={val}（所需状态）：{detail}'
            if entry not in reasons:
                reasons.append(entry)
    if predecessors:
        reasons.append('建议前置文档：' + '、'.join(predecessors))
    return reasons


_SCOPE_BUCKETS = (
    ('exclusive', 'exclusive_tags', '模块独占'),
    ('destroy', 'destroy_tags', '容器销毁'),
    ('stable', 'stable_tags', '保持稳定'),
    ('write', 'runtime_tags', 'UI 写'),
    ('append', 'append_tags', '集合新增'),
    ('read', 'observed_tags', 'UI 读'),
    ('setup', 'setup_tags', '造数'),
    ('cleanup', 'cleanup_tags', '清理'),
)


def _doc_label(doc_id, names, feature_ids=None):
    name = names[doc_id]
    feature = (feature_ids or {}).get(doc_id)
    return f'{name}（{feature}）' if feature else name


def _isolated_instances_summary(resources, *, shared_roots=()):
    scopes = (resources or {}).get('scopes') or {}
    roots = defaultdict(lambda: defaultdict(set))
    for bucket in ('exclusive', 'destroy', 'stable', 'write', 'append', 'read'):
        for tbl, paths in (scopes.get(bucket) or {}).items():
            for path in paths:
                roots[path.partition('/')[0]][tbl].add(path)
    if not roots:
        for bucket in ('setup', 'cleanup'):
            for tbl, paths in (scopes.get(bucket) or {}).items():
                for path in paths:
                    roots[path.partition('/')[0]][tbl].add(path)
    if not roots:
        return '无（未分配独立实例）'
    by_root_table = defaultdict(list)
    for root in sorted(roots):
        by_root_table[root.partition(':')[0]].append(root)
    lines = []
    for root_table, root_list in sorted(by_root_table.items()):
        if len(root_list) == 1:
            root = root_list[0]
            children = [f'{t}×{len(paths)}' for t, paths in sorted(roots[root].items()) if t != root_table]
            tags = (['共享'] if root in shared_roots else []) + ([f'含 {"、".join(children)}'] if children else [])
            lines.append(f'{root}（{"，".join(tags)}）' if tags else root)
            continue
        ids = [r.partition(':')[2] for r in root_list]
        child_paths = defaultdict(set)
        for root in root_list:
            for t, paths in roots[root].items():
                if t != root_table:
                    child_paths[t].update(paths)
        children = [f'{t}×{len(paths)}' for t, paths in sorted(child_paths.items())]
        head = f'{root_table}:{"、".join(ids)}' if len(ids) <= 2 else f'{root_table}×{len(ids)}（{ids[0]} 等）'
        lines.append(f'{head}（含 {"、".join(children)}）' if children else head)
    return '\n'.join(lines)


def _module_level_summary(resources):
    if not resources:
        return '—'
    if resources.get('exclusive'):
        return '全局独占'
    scopes = resources.get('scopes') or {}
    lines = []
    for bucket, field, label in _SCOPE_BUCKETS:
        scoped = scopes.get(bucket) or {}
        tags = [t for t in (resources.get(field) or []) if t not in scoped]
        if bucket == 'exclusive':
            for t in resources.get('collision_tags') or []:
                if t not in tags:
                    tags.append(t)
        if tags:
            lines.append(f'{label}：{"、".join(sorted(tags))}')
    if resources.get('required_states'):
        lines.append('特定状态：' + '、'.join(sorted(resources['required_states'])))
    return '\n'.join(lines) if lines else '无（全实例隔离）'


def _unscoped_tag_modes(resources, tag):
    if not resources:
        return []
    scopes = resources.get('scopes') or {}
    modes = []
    for bucket, field, label in _SCOPE_BUCKETS:
        tags = resources.get(field) or []
        if tag in tags and tag not in (scopes.get(bucket) or {}):
            modes.append(label)
    if tag in (resources.get('collision_tags') or []) and '模块独占' not in modes:
        modes.append('跨单元碰撞独占')
    return modes


def _scope_summary_table(resources):
    if not resources:
        return '未编译'
    scopes = resources.get('scopes') or {}
    rows = []
    for bucket, field, label in _SCOPE_BUCKETS:
        tags = resources.get(field) or []
        scoped = scopes.get(bucket) or {}
        scoped_items = []
        for tbl in sorted(t for t in tags if t in scoped):
            paths = scoped[tbl]
            roots = sorted({p.partition('/')[0] for p in paths})
            root_hint = roots[0] if len(roots) == 1 else f'{roots[0]} 等 {len(roots)} 个根'
            scoped_items.append(f'{tbl}×{len(paths)}（{root_hint}）')
        unscoped = sorted(t for t in tags if t not in scoped)
        if scoped_items or unscoped:
            rows.append([label, '\n'.join(scoped_items) or '—', '、'.join(unscoped) or '—'])
    if not rows:
        return '无表级或实例级声明。'
    return table(['阶段 / 约束', '已隔离实例（按表与根路径汇总）', '未限定实例（全模块）'], rows)


def business_modules(doc):
    labels = load_platform(doc.get('platform', 'generic')).module_labels
    tags = doc['resources']
    return '、'.join(sorted({labels.get(t, t) for field in ('observed_tags', 'runtime_tags')
                           for t in tags.get(field, [])})) or '—'


def _short_constraint(resources):
    if not resources:
        return ''
    if resources.get('exclusive'):
        return '全局独占'
    parts = [part for part in (
        f'独占：{"、".join(resources["exclusive_tags"])}' if resources.get('exclusive_tags') else '',
        f'保持稳定：{"、".join(resources["stable_tags"])}' if resources.get('stable_tags') else '',
        f'特定状态：{"、".join(sorted(resources["required_states"]))}' if resources.get('required_states') else '',
    ) if part]
    return '；'.join(parts)


def _batch_note(only_id, docs, batch_count):
    if batch_count <= 1:
        return '本批仅 1 篇文档'
    res = ((docs or {}).get(only_id) or {}).get('resources') or {}
    if res.get('exclusive'):
        return '全局独占，须与其他批次错开'
    parts = [part for part in (
        f'独占（{"、".join(res["exclusive_tags"])}）' if res.get('exclusive_tags') else '',
        f'保持稳定（{"、".join(res["stable_tags"])}）' if res.get('stable_tags') else '',
        f'特定状态要求（{"、".join(sorted(res["required_states"]))}）' if res.get('required_states') else '',
    ) if part]
    return '；'.join(parts) + '，须与其他批次错开' if parts else '需与其他批次错开'


def batch_section(batches, names, groups, *, docs=None, codes=None, feature_ids=None):
    if not batches:
        return []
    rows, totals = [], []
    for index, batch in enumerate(batches, 1):
        group_entries, members = [], []
        total = len(batch['documents'])
        rounds = batch.get('member_rounds', {})
        for group in batch['groups']:
            items = groups.get(group, [])
            members.extend(items)
            order = rounds.get(group, [items])
            total += max(map(len, order))
            label = ' → '.join('、'.join(_doc_label(m, names, feature_ids) for m in wave) for wave in order)
            group_entries.append(f'{codes[group] if codes else group}（{len(items)} 篇）：{label}')
        standalone = list(batch['documents'])
        all_ids = members + standalone
        totals.append(total)
        mode = f'可并行（{total} 篇）' if total > 1 else f'单跑（{total} 篇）'
        note = ('批内文档无资源冲突，可同时并行' if total > 1
                else _batch_note(all_ids[0], docs, len(batches)) if all_ids else '空批次')
        if rounds:
            mode = f'组内分轮（建议并发 {total} 篇）'
            note = '箭头表示组内建议轮次，组内只造数和清理一次，其他兼容单元可同时运行'
        rows.append([index, mode, '；'.join(group_entries) if group_entries else '无',
                     '、'.join(f'{codes[m]} {_doc_label(m, names, feature_ids)}' if codes else _doc_label(m, names, feature_ids)
                              for m in standalone) if standalone else '无', note])
    parallel_count = sum(total > 1 for total in totals)
    serial_count = len(totals) - parallel_count
    summary = (f'共 {len(batches)} 个批次，单批最高可并行 {max(totals)} 篇'
               f'（可并行批次 {parallel_count} 个，单跑批次 {serial_count} 个）；'
               '每个造数组共用一套 SQL，实际并发受资源锁和 worker 上限控制。')
    if any(batch.get('member_rounds') for batch in batches):
        summary = (f'共 {len(batches)} 个外部批次。按建议轮次估算，单批并发峰值为 {max(totals)} 篇。'
                   '实际按资源互斥动态派发，不要求所有组同步换轮。')
    return ['## 建议并行批次', summary,
            table(['批次', '执行方式', '造数组及成员', '独立文档', '说明'], rows)]


def _shared_rows(manifest, units):
    group_plans = manifest.get('group_plans', {})
    grouped = {unit for unit in units.values() if unit in group_plans}
    shared = []
    for group in sorted(grouped):
        owners = defaultdict(set)
        for document, data in group_plans[group]['testData'].items():
            if units.get(document) == group:
                for ref in data.values():
                    owners[ref['table'], ref['id']].add(document)
        shared.extend((group, kind, row, sorted(members)) for (kind, row), members in sorted(owners.items())
                      if len(members) > 1)
    return grouped, shared


def _sample_card(manifest, ready, names, units):
    members = defaultdict(list)
    for doc in ready:
        members[units[doc['document_id']]].append(doc)
    sample = max(ready, key=lambda d: len(members[units[d['document_id']]]))
    identity = sample['document_id']
    unit = units[identity]
    grouped = unit != identity
    plan = manifest.get('group_plans', {}).get(unit) if grouped else sample.get('sql_plan')
    check = (plan or {}).get('preflight') or {}
    api = auxiliary_api(unit, grouped) if plan else {}
    example = [['S · 功能点', sample.get('title') or names[identity]],
               ['S · 原文', sample.get('source_path')],
               ['S · 覆盖用例', '、'.join(sample.get('case_ids', []))],
               ['S′ · 数据准备', f'与另外 {len(members[unit]) - 1} 篇共用一套 SQL' if grouped else
                '独立造数' if plan else '无需新增数据，仍通过接口领取和释放租约']]
    if sample.get('source_hash'):
        try:
            source = read_scenario(sample['source_path'])
        except (ValueError, OSError):
            source = None
        if source and source.source_hash == sample['source_hash']:
            case = next((c for c in source.cases if c.case_id in sample['case_ids']), None)
            if case:
                example[3:3] = [['S · 原文示例', case.case_id + ' · ' + case.name],
                                ['S · 前置条件', case.preconditions], ['S · 步骤', case.steps],
                                ['S · 预期', case.expected]]
    example.append(['S′ · 依赖模块', business_modules(sample)])
    for action, endpoint in api.items():
        example.append(['S′ · ' + action, endpoint['method'] + ' ' + endpoint['url']])
    if check.get('ok') and check.get('rolled_back'):
        example.append(['预检证据', ('本组' if grouped else '本篇') + f'登记 {check["registered_rows"]} 行，已回滚'])
    return ['### 概念示例：从原始场景 S 到增强场景 S′',
            'S 保留原文前置、步骤与预期；S′ 在其上补充数据准备/清理接口、共享关系与资源约束。'
            '执行端通过 `GET /plan` 获取含用例原文的 S′，运行时经 setup 领取测试数据与身份。',
            '**示例 · ' + cell(names[identity]) + '**', table(['交付内容', '本批次实际值'], example)]


def _delivery_section(manifest, docs, ready, names, units, grouped, shared, batches, grouped_members, codes, feature_ids=None):
    group_plans = manifest.get('group_plans', {})
    shared_roots_by_group = defaultdict(set)
    for group, kind, row, _ in shared:
        shared_roots_by_group[group].add(f'{kind}:{row}')
    upstream = defaultdict(list)
    for edge in manifest.get('scenario_plan', {}).get('dependencies', []):
        if edge['before'] in names:
            upstream[edge['after']].append(_doc_label(edge['before'], names, feature_ids))
    batch_of = {}
    for index, batch in enumerate(batches, 1):
        batch_members = [m for g in batch['groups'] for m in grouped_members.get(g, [])] + list(batch['documents'])
        for doc_id in batch_members:
            batch_of[doc_id] = (index, len(batch_members))
    out = ['<a id="scenarios"></a>', '## 执行场景 S′、辅助 API 与造数复用']
    missing = sum(unit != document and unit not in grouped for document, unit in units.items())
    if missing:
        out.append(f'缺少保存的组级计划：{missing} 篇。')
    if ready:
        members = defaultdict(list)
        for doc in ready:
            members[units[doc['document_id']]].append(doc)
        unit_rows = []
        for key, unit_docs in members.items():
            is_group = key != unit_docs[0]['document_id']
            calls = auxiliary_api(key, is_group)
            plan = group_plans.get(key) if is_group else unit_docs[0].get('sql_plan')
            preflight = (plan or {}).get('preflight') or {}
            count = preflight.get('registered_rows')
            if count is None:
                check_text = '无需造数' if not plan else '未预检'
            else:
                check_text = f'{count} 行' + ('（已回滚）' if preflight.get('rolled_back') else '')
            setup_tables = '、'.join(sorted({t for d in unit_docs for t in d['resources'].get('setup_tags', [])})) or '—'
            clean_tables = '、'.join(sorted({t for d in unit_docs for t in d['resources'].get('cleanup_tags', [])})) or '—'
            tables_text = f'造数 / 清理：{setup_tables}' if setup_tables == clean_tables else f'造数：{setup_tables}\n清理：{clean_tables}'
            unit_rows.append([
                '、'.join(_doc_label(d['document_id'], names, feature_ids) for d in unit_docs),
                f'组级（{codes[key]}）' if is_group else ('独立造数' if plan else '无需造数'),
                check_text,
                '\n'.join(e['method'] + ' ' + e['url'] for e in calls.values()),
                tables_text,
            ])
        out += ['### 辅助 API 与执行单位',
                '每个执行单位只列一次。无需造数时下列路径仅用于框架申请和释放租约，S′ 省略辅助 API。',
                table(['成员场景', '造数方式', '预检登记', '辅助 API（相对路径）', '造数 / 清理涉及表'], unit_rows)]
    else:
        out.append('尚无已规划的 S′，本轮没有可展示的辅助 API。')
    doc_rows = []
    for index, doc in enumerate(docs, 1):
        identity = doc['document_id']
        link = f'[{_doc_label(identity, names, feature_ids)}](#document-{index})'
        status = doc.get('status')
        case_count = len(doc.get('case_ids', []))
        if status == 'PLANNED' and doc.get('resources'):
            unit = units[identity]
            plan = doc.get('sql_plan') or {}
            group_id = plan.get('group_id')
            source = group_plans.get(group_id, {}) if group_id else plan
            count = (source.get('preflight') or {}).get('registered_rows')
            if group_id:
                row_note = f'整组 {count} 行' if count is not None else '未预检'
                prep = f'组级（{codes[group_id]}）· {row_note}'
            elif doc.get('sql_plan'):
                prep = f'独立造数 · {count} 行' if count is not None else '独立造数 · 未预检'
            else:
                prep = '无需造数'
            if not group_id:
                prep = codes[unit] + ' · ' + prep
            isolated_text = _isolated_instances_summary(doc['resources'], shared_roots=shared_roots_by_group.get(group_id, ()))
            module_scope_text = _module_level_summary(doc['resources'])
            if identity in batch_of:
                b_idx, b_size = batch_of[identity]
                waves = batches[b_idx - 1].get('member_rounds', {}).get(group_id)
                if waves:
                    wave = next(n for n, ids in enumerate(waves, 1) if identity in ids)
                    schedule = f'第 {b_idx} 批 · 组内分轮 · 建议第 {wave} 轮'
                elif b_size > 1:
                    schedule = f'可并行 · 第 {b_idx} 批（同批 {b_size} 篇）'
                    if batches[b_idx - 1].get('member_rounds'):
                        schedule = f'第 {b_idx} 批 · 可与其他准备单元并行'
                elif len(batches) > 1:
                    short = _short_constraint(doc['resources'])
                    schedule = f'串行单跑 · 第 {b_idx} 批（{short}）' if short else f'串行单跑 · 第 {b_idx} 批'
                else:
                    schedule = '单篇运行 · 第 1 批'
            else:
                schedule = '—'
            reasons = constraint_reasons(doc, upstream[identity])
            reason_text = '\n'.join(reasons) if reasons else '—'
        else:
            prep = '未预检'
            isolated_text = '—'
            module_scope_text = '—'
            schedule = '未入批'
            reason_text = doc.get('error') or '尚未完成规划'
        doc_rows.append([link, status, case_count, prep, isolated_text, module_scope_text, schedule, reason_text])
    out += ['### 全批次场景清单（含隔离实例与并发标注，点击直达明细）',
            table(['场景', '状态', '用例数', '造数与预检', '已分配隔离实例', '全模块范围（未限定实例）', '并发调度', '独占依据 / 约束与错误'], doc_rows)]
    plan_meta = manifest.get('scenario_plan') or {}
    reviews = plan_meta.get('sharing_reviews')
    if reviews is not None:
        out.extend(['<a id="sharing-reviews"></a>', '### 共享候选审核'])
        if reviews:
            labels = {'SHARE': '接受', 'SHORTEN': '缩短路径', 'REJECT': '拒绝整组合并', 'UNREVIEWED': '审核未完成'}
            rows = []
            by_id = {d['document_id']: d for d in docs}
            for review in reviews:
                members = []
                for index, key in zip(review.get('indexes', range(1, len(review['members']) + 1)), review['members']):
                    doc = by_id[key]
                    targets = doc.get('analysis', {}).get('initial_resource_intent', doc.get('target_conditions', []))
                    counts = Counter(t['kind'] for t in targets if t['scope'] == 'ROW')
                    detail = '、'.join(f'{kind} × {count}' for kind, count in counts.items())
                    members.append(f'文档{index} {_doc_label(key, names, feature_ids)}' + (f'（独立目标 {detail}）' if detail else ''))
                impacts = review.get('affected_containers', {})
                reasons = '\n'.join(f'{p}（影响 {impacts[p]}）：{r}' if p in impacts else f'{p}：{r}'
                                    for p, r in review['reasons'].items())
                if review.get('validation_error'):
                    reasons = review['validation_error']
                if review.get('resource_conflicts'):
                    reasons += '\n' + '\n'.join(f'{p}：{r}' for p, r in review['resource_conflicts'].items())
                model = labels[review.get('model_decision', review['decision'])]
                if review.get('model_path'):
                    model += ' · ' + review['model_path']
                rows.append([review['candidate_id'], '\n'.join(members), review['base_scene'], model, labels[review['decision']],
                             review['shared_path'] or '—', reasons or '未取得完整有效的审核答复'])
            out.extend(['审核决定包含 SQL 规划前的逻辑实例冲突检查。独立目标按文档分别准备，表名相同不代表同一行。实际共享情况见造数与预检结果。',
                        table(['编号', '候选成员', '候选路径', '模型建议', '审核决定', '获准路径', '逐层依据与程序冲突'], rows)])
        else:
            out.append('本批没有至少两篇文档具有可共享的公共路径。')
    if shared:
        boundary = [f'{g["base_scene"]}（{"仅共享所列路径，登录账号按文档和角色独立" if g.get("independent_logins") is True else "旧计划未确认账号隔离"}）'
                    for g in plan_meta.get('groups', [])]
        out.append('### 跨文档共享行')
        if boundary:
            out.append('共享边界：' + '；'.join(boundary) + '。')
        out.append(table(['组', '共享表', '行主键', '使用文档'], [
            [codes[group], kind, row, '、'.join(_doc_label(i, names, feature_ids) for i in members)] for group, kind, row, members in shared]))
    elif plan_meta.get('groups'):
        source_names = {d['document_id']: d['source_path'] for d in docs}
        out += ['### 候选造数分组',
                table(['共享父级路径', '候选文档', '共享边界'], [
                    [g['base_scene'], [source_names.get(i, i) for i in g['members']],
                     '仅共享所列路径，登录账号按文档和角色独立' if g.get('independent_logins') is True else '旧计划未确认账号隔离']
                    for g in plan_meta['groups']])]
    if ready:
        out.extend(_sample_card(manifest, ready, names, units))
    return out


def _plan_anomalies(plan, docs):
    source_names = {d['document_id']: d['source_path'] for d in docs}
    out = []
    if plan.get('warning'):
        out.append('分组分析提示。' + cell(plan['warning']))
    if plan.get('sharing_warning'):
        out.append(cell(plan['sharing_warning']))
    for revision in plan.get('revisions', []):
        out.append(table(['阶段', '共享路径', '成员'], [
            [label, layer['base_scene'], [source_names.get(m, m) for m in layer['members']]]
            for stage, label in [('initial', '初评'), ('final', '调整后')] for layer in revision[stage]]))
    for field, label in [('batch_retries', '保留共享组，逐篇定位'), ('fallbacks', '回退单篇的成员')]:
        if plan.get(field):
            out.append(table([label, '组级原因', '证据目录'], [
                [[source_names.get(i, i) for i in (entry.get('members') or entry['failed_batch'])],
                 entry['reason'], entry['evidence_dir']] for entry in plan[field]]))
    if plan.get('dependencies'):
        out.append(table(['先执行', '依赖方', '所需结果'], [
            [source_names.get(e['before'], e['before']), source_names.get(e['after'], e['after']), e['reason']]
            for e in plan['dependencies']]))
    return ['### 分组调整、回退与建议依赖', *out] if out else []


def _compact_conflicts(conflicts):
    grouped = defaultdict(list)
    for left, right, reasons, evidence in conflicts:
        grouped[tuple(reasons), tuple(evidence)].append((left, right))
    rows = []
    for (reasons, evidence), pairs in grouped.items():
        reason_text = '；'.join(reasons)
        evidence_text = '\n'.join(evidence) if evidence else '—'
        if len(pairs) > 1:
            common = set(pairs[0])
            for pair in pairs[1:]:
                common &= set(pair)
            if len(common) == 1:
                anchor = next(iter(common))
                peers = [b if a == anchor else a for a, b in pairs]
                rows.append([anchor, f'以下 {len(peers)} 篇：' + '、'.join(peers), reason_text, evidence_text])
                continue
        for left, right in pairs:
            rows.append([left, right, reason_text, evidence_text])
    return rows


def _feature_section(schedule, names, units, codes):
    if not schedule:
        return []
    features = schedule['features']
    rows = []
    for key, feature in features.items():
        for member, reason in zip(feature['members'], feature['reasons']):
            unit = units.get(member)
            setup = codes.get(unit, '未完成')
            rows.append([key, feature['name'], names[member], reason, setup])
    out = ['<a id="features"></a>', '## 业务功能分类',
           '功能点编码标识具体测试场景。L2 业务功能（F）仅用于按业务主题分类和汇报，不作为并发调度单位。',
           '实际造数与并发完全按执行单元（共享组 G / 独立文档 D）申请资源。一个 G 可跨多个 F，同一 F 也可分到不同的 G 或 D；下文凡提到 G / D 成员均在括号中标注所属 F。',
           table(['编号', '业务功能', '成员文档', '主归属理由', '执行单元'], rows)]
    edges = schedule['dependencies']
    if edges:
        out.append('### 跨集合建议依赖')
        out.append(table(['前序', '后序', '所需结果'], [[e['before'], e['after'], e['reason']] for e in edges]))
    return out


def _unit_labels(groups, separate):
    labels = {key: f'G{i}' for i, key in enumerate(groups, 1)}
    labels.update({d['document_id']: f'D{i}' for i, d in enumerate(separate, 1)})
    return labels


def _unit_relations(names, groups, separate, conflicts, labels, feature_ids=None):
    peers = defaultdict(dict)
    for (a, b), reasons in conflicts.items():
        peers[a][b] = peers[b][a] = reasons
    rows, matrix = [], []
    for key, label in labels.items():
        members = groups.get(key, [key])
        blocked = peers[key]
        compatible = [code for other, code in labels.items() if other != key and other not in blocked]
        waiting = [code for other, code in labels.items() if other in blocked]
        reasons = sorted({reason for hits in blocked.values() for reason in hits})
        title = '、'.join(_doc_label(m, names, feature_ids) for m in members)
        rows.append([label, title, len(members), '、'.join(compatible) or '无',
                     '、'.join(waiting) or '无', '；'.join(reasons) or '无'])
        matrix.append([label] + ['—' if other == key else '×' if other in blocked else '✓'
                                 for other in labels])
    total = len(labels) * (len(labels) - 1) // 2
    return ['<a id="unit-relations"></a>', '## 组级并行关系表',
            f'本轮有 **{len(groups)} 个共享组（G）** 和 **{len(separate)} 篇独立文档（D）**。'
            f'按执行单位两两比较，共 {total} 对，其中可并行 {total - len(conflicts)} 对，冲突 {len(conflicts)} 对。',
            '只有通过规划的文档参与比较。任意一对跨组成员命中冲突，两组就必须错开。'
            '同一行列出的可并行对象需分别判断，彼此之间仍可能冲突。',
            table(['编号', '执行单位与成员', '篇数', '可并行对象', '互斥对象', '冲突原因汇总'], rows),
            '### 组级冲突矩阵',
            '**✓** 两者无已声明的资源冲突　 **×** 必须错开　 **—** 同一执行单位',
            table(['编号', *labels.values()], matrix),
            '矩阵展示两两兼容性。建议批次给出一种排法，实际执行还受资源锁和并发上限约束。']


def render_report(manifest):
    docs = manifest.get('documents', [])
    ready = [d for d in docs if d.get('status') == 'PLANNED' and d.get('resources')]
    if any('setup_tags' not in d['resources'] for d in ready):
        raise ValueError('旧计划缺少业务 Tag，请重新预处理')
    complete = bool(docs) and len(ready) == len(docs) and not manifest.get('input_errors')
    names = {d['document_id']: d.get('scenario_id', d['document_id']) for d in docs}
    units = {d['document_id']: (d.get('sql_plan') or {}).get('group_id', d['document_id']) for d in ready}
    states = {d['document_id']: (d.get('analysis') or {}).get('scene', {}).get('shared_states', []) for d in ready}
    conflicts = []
    pairs = list(document_conflicts(ready))
    compatible = len(ready) * (len(ready) - 1) // 2 - len(pairs)
    unit_conflicts = defaultdict(set)
    docs_by_id = {d['document_id']: d for d in ready}
    schedule = feature_schedule(manifest.get('scenario_plan', {}), ready, pairs)
    features = schedule['features'] if schedule else {}
    feature_ids = {m: f for f, feature in features.items() for m in feature['members']}
    for pair in pairs:
        a, b = pair['documents']
        reasons = pair['reasons']
        tags = {reason.partition('：')[0] for reason in reasons}
        if '全局独占声明' in tags:
            tags.add('global')
        evidence = [_doc_label(identity, names, feature_ids) + ' · ' + state['key'] + ' · ' + state['reason']
                    for identity in (a, b) for state in states[identity]
                    if state['key'] in tags and state.get('reason')]
        for identity in (a, b):
            doc = docs_by_id[identity]
            label = _doc_label(identity, names, feature_ids)
            for tag in sorted(tags):
                if tag == 'global' and doc['resources'].get('exclusive'):
                    for item in exclusive_reasons(doc):
                        if item.startswith('global（规则保护）'):
                            entry = label + ' · ' + item
                            if entry not in evidence:
                                evidence.append(entry)
                elif tag != 'global':
                    for note in _tag_rule_reasons(doc, tag):
                        entry = f'{label} · {tag} · {note}'
                        if entry not in evidence:
                            evidence.append(entry)
                    unscoped_modes = _unscoped_tag_modes(doc['resources'], tag)
                    if unscoped_modes:
                        entry = f'{label} · {tag} · 全模块（{"、".join(unscoped_modes)}）'
                        if entry not in evidence:
                            evidence.append(entry)
        conflicts.append((_doc_label(a, names, feature_ids), _doc_label(b, names, feature_ids), reasons, evidence))
        if units[a] != units[b]:
            unit_conflicts[tuple(sorted((units[a], units[b])))].update(reasons)
    grouped, shared = _shared_rows(manifest, units)
    separate = [d for d in ready if d['document_id'] == units[d['document_id']]]
    no_setup = sum(not d.get('sql_plan') for d in separate)
    reuses = sum(len(row[3]) for row in shared)
    reuse_line = (f'组内共享复用：计划新建 {len(shared)} 行公共数据，被成员文档共用 {reuses} 次'
                  f'（少建 {reuses - len(shared)} 行；同文档多次引用只计 1 次）。'
                  if shared else '组内共享复用：无跨文档共享行。')
    grouped_members = defaultdict(list)
    for identity, unit in units.items():
        if identity != unit:
            grouped_members[unit].append(identity)
    batches = parallel_batches(ready)
    failed = sum(d.get('status') == 'FAIL' for d in docs)
    other = len(docs) - len(ready) - failed
    input_errors = len(manifest.get('input_errors') or [])
    if complete:
        completeness = '完整（全部文档已规划）'
    else:
        gaps = [part for part in (
            f'{failed} 篇失败' if failed else '',
            f'{other} 篇未完成' if other else '',
            f'{input_errors} 项输入错误' if input_errors else '',
        ) if part]
        detail = '、'.join(gaps) + '，以下冲突与分批仅统计成功文档' if gaps else '无文档'
        completeness = f'不完整（{detail}）'
    out = ['# 预处理人工审核报告',
           '## 批次总览',
           f'- 文档：{len(docs)}；成功：{len(ready)}；失败：{failed}；其他状态：{other}；'
           f'用例：{sum(len(d.get("case_ids", [])) for d in docs)}。\n'
           f'- 批次完整性：{completeness}；全局独占文档：{sum(bool(d["resources"]["exclusive"]) for d in ready)}。\n'
           f'- 造数复用：组级 SQL {len(grouped)} 套，独立 SQL {len(separate) - no_setup} 套，无需造数 {no_setup} 篇；{reuse_line}\n'
           f'- 文档级冲突对：{len(conflicts)}；无冲突可并行对：{compatible}。']
    codes = _unit_labels(grouped_members, separate)
    numbers = {d['document_id']: i for i, d in enumerate(docs, 1)}
    titles = {m: d.get('title') or names[m] for m, d in docs_by_id.items()}

    def member_rows(members):
        rows = []
        for m in members:
            f = feature_ids.get(m)
            feature = f + ' ' + features[f]['name'] if f else '未归类'
            rows.append([feature, f'[{titles[m]}](#document-{numbers[m]})', names[m]])
        return rows

    public = None
    nav = ['[并行批次](#batches)', '[场景与 API 总表](#scenarios)', '[冲突与待核验](#conflicts)', '[审核明细](#audit-details)']
    if ready:
        nav.insert(0, '[组级并行关系与冲突矩阵](#unit-relations)')
    if schedule:
        nav.insert(0, '[业务功能分类](#features)')
    if 'sharing_reviews' in manifest.get('scenario_plan', {}):
        nav.append('[共享候选审核](#sharing-reviews)')
    if manifest.get('paused'):
        out.append('**预处理已暂停，以下为阶段结果，尚未生成最终 S′。**')
    elif ready and manifest.get('mode') == 'preprocess':
        try:
            public = build_public_plan(validated_documents(manifest))
        except (ValueError, OSError) as error:
            out.append('**S′ 校验未通过，以下仅供审核。** ' + cell(error))
        else:
            nav.append('[增强测试场景 S′ JSON](#scenarios-json)')
    if ready:
        nav.insert(0, '[编号与文档对照](#unit-index)')
    out.append(' · '.join(nav))
    if ready:
        out.extend(['<a id="unit-index"></a>', '## 编号与文档对照',
                    'F 按业务功能分类。G 表示共用一套 SQL 的文档组。D 表示单独执行的文档。'
                    '每篇已通过的文档只属于一个 G 或 D，组内成员不另编 D 号。一个 G 可以跨多个 F，同一 F 也可以分到不同的 G 或 D。',
                    '点击 G 编号查看组级 SQL，点击文档名查看单篇详情。未通过预检的文档没有执行编号。'])
        for heading, shared_unit in [('共享组', True), ('独立文档', False)]:
            rows = []
            for key, code in codes.items():
                if (key in grouped_members) == shared_unit:
                    link = f'[{code}](#sql-{code})' if key in manifest.get('group_plans', {}) else code
                    rows.extend([[link, *row] for row in member_rows(grouped_members.get(key, [key]))])
            if rows:
                out.extend(['### ' + heading, table(['执行编号', '业务功能', '文档名称', '场景编码'], rows)])
    out.extend(_feature_section(schedule, names, units, codes))
    if ready:
        out.extend(_unit_relations(names, grouped_members, separate, unit_conflicts, codes, feature_ids))
    out.append('<a id="batches"></a>')
    out.extend(batch_section(batches, names, grouped_members, docs=docs_by_id, codes=codes, feature_ids=feature_ids))
    if ready:
        out.append('**辅助接口与锁生命周期**：`申请资源 → setup（共享组仅调 1 次）→ 成员执行期间保活 heartbeat → 全部停止 → teardown → 核验残留 → 解锁`。'
                   'setup 传 `{"request_id":"<新 UUID>"}` 返回 `ACTIVE` 后执行；teardown 传 `{"lease_id":"<租约 ID>","browser_stopped":true}`，清理核验通过后释放锁。')
    out.extend(_delivery_section(manifest, docs, ready, names, units, grouped, shared, batches, grouped_members, codes, feature_ids))
    out += ['<a id="conflicts"></a>', '## 冲突拆解与待人工核验',
            '下表按文档列出冲突依据。共享组按整组申请资源，跨组调度请查看组级冲突矩阵。']
    if conflicts:
        out += ['### 冲突配对及原因（同类冲突已合并）',
                table(['冲突源 / 文档 A', '受影响文档 / 文档 B', '命中资源与规则', '文档声明依据'],
                      _compact_conflicts(conflicts))]
    group_pairs = [(a, b) for a, b in sorted(unit_conflicts) if a in grouped_members or b in grouped_members]
    if group_pairs:
        out += ['### 涉及组级租约的阻塞',
                '申请组级租约时预留全组成员的资源，任一成员命中冲突时整组等待。',
                table(['执行单位 A', '执行单位 B', '命中资源与规则'],
                      [[codes[a], codes[b], '；'.join(sorted(unit_conflicts[a, b]))]
                       for a, b in group_pairs])]
    if 'scenario_plan' in manifest:
        out.extend(_plan_anomalies(manifest['scenario_plan'], docs))
    relations = {}
    for snapshot in [manifest.get('relation_snapshot', {})] + [d.get('relation_snapshot', {}) for d in docs]:
        for r in snapshot.get('relations', []):
            if r.get('review_status') == 'pending':
                key = tuple(r.get(k) for k in ('table', 'column', 'target_table', 'target_column'))
                relations[key] = r.get('reason', '')
    out.append('### 待人工核验的语义关联')
    out.append(table(['表', '列', '目标表', '目标列', '推断理由'],
                     [list(k) + [v] for k, v in sorted(relations.items())]) if relations else '无保存的待核验关联。')
    if manifest.get('input_errors') or manifest.get('skipped_files'):
        out += ['### 输入错误与跳过文件', block(json.dumps({k: manifest.get(k, [])
                  for k in ('input_errors', 'skipped_files')}, ensure_ascii=False, indent=2), 'json')]
    out += ['<a id="audit-details"></a>', '## 审核明细（组级 SQL 与单篇详情）']
    plans = manifest.get('group_plans', {})
    for identity in sorted(plans, key=lambda k: int(codes[k][1:]) if k in codes else len(codes) + 1):
        group = plans[identity]
        code = codes.get(identity, '未归组')
        members = grouped_members.get(identity, [])
        functions = '、'.join(dict.fromkeys(feature_ids[m] for m in members if m in feature_ids))
        out.extend([f'<a id="sql-{code}"></a>', f'### {code} 组级 SQL 与回滚预检 ' + functions,
                    table(['业务功能', '成员文档', '场景编码'], member_rows(members)),
                    cell(group.get('dataSummary') or group['reason']),
                    block(group['setupSql'], 'sql'),
                    block(group['teardownSql'], 'sql'), block(json.dumps(group['preflight'], ensure_ascii=False))])
    for i, d in enumerate(docs, 1):
        m = d['document_id']
        code = codes.get(units.get(m), '未入批')
        title = d.get('title') or names[m]
        out += [f'<a id="document-{i}"></a>', f"### {code} {feature_ids.get(m, '未归类')} {title} · {names[m]}"]
        out.extend(document_card(d, code))
    if public is not None:
        out.extend(['<a id="scenarios-json"></a>', '## 附录 · 增强测试场景 S′ JSON',
                    '以下为 `GET /plan` 的交付内容，仅含规划通过的场景。执行端按相同的组接口合并准备，'
                    '按依赖标签安排并发，遇到 RESOURCE_BUSY 排队重试。共享成员全部停止后统一清理。'
                    '无辅助 API 时由执行框架维护文档租约。报告正文含私有 SQL，请勿整体转交。',
                    block(json.dumps(public, ensure_ascii=False, indent=2), 'json')])
    return '\n\n'.join(out) + '\n'


def document_card(doc, code):
    analysis = doc.get('analysis') or {}
    plan = doc.get('sql_plan') or {}
    summary = ({'dataSummary': f'见 [{code} 组级 SQL 与回滚预检](#sql-{code})', 'reason': '共享组统一准备'}
               if plan.get('group_id') else plan or analysis.get('planning_summary', {}))
    scene = analysis.get('initial_scene', analysis.get('scene', {}))
    corrections = analysis.get('corrections', [])
    out = ['#### ① 文档概况与目标',
           table(['字段', '值'], [[k, doc.get(k)] for k in ('document_id', 'source_path', 'status', 'setup_executed', 'evidence_dir')]),
           '#### 单文档场景初评',
           *(['程序补充的候选路径与初评顾虑：' + cell(analysis['candidate_basis'])] if analysis.get('candidate_basis') else []),
           table(['原始字段', '含义', '初评结果'], [
               ['login_tables', '模型识别的登录相关表', scene.get('login_tables', '未保存')],
               ['base_scene', '公共场景路径', scene.get('base_scene', '未保存')],
               ['can_share_base', '是否允许共享基础场景', scene.get('can_share_base', '未保存')],
               ['data_requirements', '用例数据需求', scene.get('data_requirements', '未保存')],
               ['shared_states', '共享状态初评（不代表已加锁）', scene.get('shared_states', '未保存')],
               ['resource_intent', '需要预先准备的数据目标', analysis.get('initial_resource_intent', analysis.get('resource_intent', '未保存'))]]),
           '#### SQL 探查修正',
           table(['字段', '原值', '修正值', '修正原因'], [
               [c['field'], c.get('previous', '未保存'), c['value'], c.get('reason', c.get('evidence'))]
               for c in corrections])
           if corrections else '无修正记录。',
           *(['生效场景 ' + cell(analysis['scene'])] if corrections else []),
           '#### 目标分配与 UI 访问范围',
           '核实的实例与模块范围（未限定实例的表按全模块保护）：',
           _scope_summary_table(doc.get('resources')),
           'UI 范围来源：' + ('SQL Agent 在 SQL 规划后同次响应判定' if analysis.get('scope_phase') == 'SQL_AGENT_FINAL'
                             else '旧计划或尚未完成，不能视为新版最终 UI 判定'),
           '用例顺序：' + cell(doc.get('case_ids', [])),
           table(['目标', '表', '粒度', 'UI 意图', '行主键 row_id', '所属用例', '要求', '原文依据'],
                 [[t.get(k) for k in ('key', 'kind', 'scope', 'mode', 'row_id', 'case_ids', 'requirements', 'evidence')]
                  for t in doc.get('target_conditions', [])]),
           '#### ② 为什么造数',
           '以下业务解释引用模型保存的分析，不视为已经验证的应用行为。',
           '数据摘要：' + str(summary.get('dataSummary') or '未保存'),
           '规划理由：' + str(summary.get('reason') or '未保存')]
    if plan.get('auxiliaryIds'):
        out += ['宿主辅助领号记录（包含可能尚未使用的预留 ID）：',
                table(['表', '领到的 ID'], sorted(plan['auxiliaryIds'].items()))]
    if plan.get('sharedPrimaryKeys'):
        out += ['共享主键复用记录（已核验本候选新建父记录及子表空闲）：',
                table(['子表', '父表', '复用 ID'], [[child, info['parent'], info['ids']]
                      for child, info in sorted(plan['sharedPrimaryKeys'].items())])]
    if plan.get('implicitParents'):
        out += ['共享子目标所需的补充父行（身份继承子目标 ID，SQL 仍须实际创建）：',
                table(['父表', '要求新建的 ID'], sorted(plan['implicitParents'].items()))]
    if plan.get('group_id'):
        out += ['#### ③ 所属组与专属数据', f'[{code} 组级 SQL](#sql-{code})', block(json.dumps(plan['testData'], ensure_ascii=False))]
    else:
        rows = plan.get('sql_footprint', {}).get('writes', [])
        counts = defaultdict(int)
        for row in rows:
            counts[row['table']] += row.get('count', 1)
        out.append(table(['表', '静态计划行数'], sorted(counts.items())))
        out.append(table(['表', '行数', '主键表达式', '字段值（静态 SQL 足迹）'],
                         [[r['table'], r.get('count', '未知'), r['values'].get('id', '省略，数据库默认'), r['values']] for r in rows]))
        if any(r['values'].get('password', '').lower() == 'null' for r in rows):
            out.append('审核注意：存在 password=NULL 的造数账号；回滚预检不能证明这些账号可完成浏览器登录。')
        out += ['#### ③ 两套完整 SQL 与预检',
                'setupSql：准备文档共用前置。', block(plan.get('setupSql'), 'sql'),
                'teardownSql：清理已登记的 setup 数据；执行时需要宿主提供 cleaning_run/cleaning_creator 上下文。',
                block(plan.get('teardownSql'), 'sql'),
                '预检记录（回滚成功不等于浏览器用例通过）：',
                block(json.dumps(plan.get('preflight', {}), ensure_ascii=False, indent=2), 'json'),
                '清理顺序请按上方 teardownSql 的语句顺序审核；不把 setup 行数与 UI 运行时新增行数混为一谈。']
    out.append('#### ④ 资源锁声明与来源')
    resources = doc.get('resources', {})
    out.append('全局独占：' + str(resources.get('exclusive', '未编译')))
    if resources:
        scope_keys = resources.get('scopes', {}).get('exclusive', {})
        exclusive = resources['exclusive_tags']
        out.append(table(['业务 Tag 来源', '声明'], [
            [label, resources[field]] for label, field in (
                ('造数', 'setup_tags'), ('UI 写入', 'runtime_tags'), ('清理', 'cleanup_tags'),
                ('访问', 'observed_tags'), ('保持稳定', 'stable_tags'),
                ('所需状态', 'required_states'))] + [
            ['集合新增', resources.get('append_tags', [])],
            ['容器销毁', resources.get('destroy_tags', [])],
            ['跨执行单元碰撞保护', resources.get('collision_tags', [])],
            ['模块独占', [key for key in exclusive if key not in scope_keys]],
            ['实例独占', {key: scope_keys[key] for key in exclusive if key in scope_keys}]]))
    out.extend(['范围说明', block('\n'.join(doc.get('scope_notes', [])) or '无'),
                'SQL Agent 未知项：' + cell(analysis.get('access', {}).get('unknown', []))])
    for field in ('error', 'release_error'):
        if doc.get(field):
            out += [field + '（完整原文）：', block(doc[field])]
    return out


def generate_report(plan_path, output=None, *, clusters=None, baseline=None, example=None):
    plan_path = Path(plan_path)
    if bool(clusters) != bool(baseline) or (example and not clusters):
        raise ValueError('聚类报告需要同时指定 --clusters 和 --baseline')
    output = Path(output) if output else plan_path.with_name('review-report.md')
    if any(output.resolve() == Path(p).resolve() for p in (plan_path, clusters, baseline, example) if p):
        raise ValueError('报告不能覆盖输入计划')

    def load(path):
        return json.loads(Path(path).read_text(encoding='utf-8-sig'))

    manifest = load(plan_path)
    if clusters:
        from tools.cluster_report import render_experiment
        report = render_experiment(manifest, load(clusters), load(baseline), load(example) if example else None)
    else:
        report = render_report(manifest)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(report, encoding='utf-8')
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan_path', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--clusters', type=Path, help='按场景编码保存的独立聚类结果')
    parser.add_argument('--baseline', type=Path, help='同批文档的上轮联合规划结果')
    parser.add_argument('--example', type=Path, help='独立预检样本计划')
    args = parser.parse_args()
    print(generate_report(**vars(args)))


if __name__ == '__main__':
    main()
