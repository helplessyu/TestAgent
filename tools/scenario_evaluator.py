"""文档规划及结构化范围契约校验。"""

from typing import Optional
import re
from exceptions import IntegrationError

from runtime.state_store import write_json
from tools.model_client import ModelClient
from contracts.document_scope import (check_case_targets, expand_cases, inspect_model_targets, check_required_state,
                                      valid_state_key, normalize_scene_path, restrict_shared_path)


def validate_shared_states(states, catalog):
    if not isinstance(states, list):
        raise ValueError('shared_states 必须为数组')
    cleaned, required, collection_modes, changes = [], {}, {}, {}
    for state in states:
        if not isinstance(state, dict):
            raise ValueError('shared_states 每项必须为对象')
        key, mode, reason = state.get('key'), state.get('mode'), state.get('reason')
        reason = reason.strip() if isinstance(reason, str) else ''
        if not valid_state_key(key, catalog):
            raise ValueError(f'shared_states.key 不合法（须为目录中的真实表名、state.<名称> 或 global）：{key!r}')
        if key == 'global' and mode != 'modify':
            raise ValueError('shared_states 中 global 的 mode 必须为 modify')
        if mode == 'mutex' and not key.startswith('state.'):
            raise ValueError('mutex 仅用于非表状态 state.<名称>')
        if mode not in ('stable', 'modify', 'require', 'mutex', 'append', 'destroy'):
            raise ValueError(f'shared_states[{key}].mode 必须为 stable、modify、require、mutex、append 或 destroy')
        if mode in ('append', 'destroy'):
            if key.startswith('state.') or state.get('impact') != 'container':
                raise ValueError(f"shared_states[{key}] 的 {mode} 要求真实表和 impact=container，"
                                 f"当前 impact={state.get('impact')!r}，container={state.get('container')!r}")
            if mode == 'append' and key == state.get('container'):
                raise ValueError(f'shared_states[{key}] 不能追加到自身。指定不同的父表；新增无父容器的根对象用 modify + global，移除 container')
            if mode == 'destroy' and key != state.get('container'):
                raise ValueError(f'shared_states[{key}] 销毁容器时 container 必须填 {key}')
        if not reason:
            raise ValueError(f'shared_states[{key}] 缺少非空 reason')
        item = {'key': key, 'mode': mode, 'reason': reason}
        if key != 'global' and not key.startswith('state.'):
            impact = state.get('impact')
            if impact not in ('self', 'container', 'account', 'global'):
                raise ValueError(f'shared_states[{key}] 必须明确 impact：self/container/account/global')
            item['impact'] = impact
            if impact == 'container':
                parent = state.get('container')
                if not valid_state_key(parent, catalog) or parent == 'global' or parent.startswith('state.'):
                    raise ValueError(f'shared_states[{key}] 容器必须是目录中的真实表名')
                item['container'] = parent
            elif 'container' in state:
                raise ValueError('仅 impact=container 允许声明容器')
        value = state.get('value')
        if mode == 'require':
            if isinstance(value, str):
                value = value.strip()
            check_required_state(required, key, value)
            item['value'] = value
        elif value is not None:
            raise ValueError(f'shared_states[{key}] 仅 mode=require 时允许填写 value')
        if item.get('impact') == 'container' and mode in ('append', 'stable'):
            parent = item['container']
            if collection_modes.setdefault((key, parent), mode) != mode:
                raise ValueError(
                    f'{key} @ {parent} 不可同时声明 append 和 stable。'
                    '仅验证新增目标出现、修改生效、提交被拒绝或指定目标未被创建时移除 stable，保留独立新增的 append。'
                    '若同一集合既有新增又明确验收总数、为空、整体排序或完整清单，将两项合并为 modify + container。')
        if item in cleaned:
            continue
        if 'container' in item and mode in ('modify', 'append', 'destroy'):
            # A collection modification covers additions, but destruction stays explicit.
            group = (key, item['container'], 'destroy' if mode == 'destroy' else 'write')
            previous = changes.setdefault(group, item)
            if previous is not item:
                if mode == 'modify':
                    previous['mode'] = mode
                previous['reason'] += '；' + reason
                continue
        cleaned.append(item)
    return cleaned


def _initial_states(states, targets, catalog, platform):
    """Resolve a misplaced self claim only through a single verified ROW parent."""
    if not isinstance(states, list) or not catalog:
        return states
    rows = {t['kind'] for t in targets if t['scope'] == 'ROW'}
    result = []
    for raw in states:
        if not isinstance(raw, dict) or not isinstance(raw.get('key'), str):
            return states
        state = dict(raw)
        key, mode, impact = state['key'], state.get('mode'), state.get('impact')
        columns = platform.ownership_columns.get(key) if platform else None
        parents = [fk['table'] for fk in catalog.get(key, {}).get('foreign_keys', [])
                   if fk.get('schema') == 'public' and fk.get('keys') == ['id']
                   and len(fk.get('columns', [])) == 1
                   and (not platform or ((fk['columns'][0], fk['table']) not in platform.shared_audit_links
                                         and (key, fk['columns'][0]) not in platform.reference_links))
                   and (columns is None or fk['columns'][0] in columns)]
        if impact == 'self' and 'container' not in state:
            if mode == 'destroy' and key in rows:
                state.update(impact='container', container=key)
            elif key not in rows and mode in ('append', 'modify'):
                owners = [p for p in parents if p in rows]
                if len(owners) == 1:
                    state.update(impact='container', container=owners[0])
        elif (mode == 'append' and impact == 'account' and columns
              and parents == [state.get('container')]):
            state.update(impact='container')
        result.append(state)
    return result


def check_self_targets(states, targets):
    rows = {t['kind'] for t in targets if t['scope'] == 'ROW'}
    for state in states:
        if state.get('impact') == 'self' and state['key'] not in rows:
            raise ValueError('impact=self 必须对应本篇独立 ROW：' + state['key']
                             + '。关联行未独立分配时，按实际父表声明 impact=container、container=父表名。')


def validate_scene(document_id, plan, catalog, private_tables):
    base = normalize_scene_path(plan['base_scene'])
    share, requirements = plan['can_share_base'], plan['data_requirements']
    if type(share) is not bool:
        raise ValueError(f'can_share_base={share!r} 必须为布尔值')
    if share and not base:
        raise ValueError('base_scene 为空时 can_share_base 必须为 false')
    if not isinstance(requirements, str):
        raise ValueError(f'data_requirements={requirements!r} 必须为字符串')
    path = base.split(' > ') if base else []
    login_tables = plan['login_tables']
    if not isinstance(login_tables, list) or any(not isinstance(table, str) for table in login_tables):
        raise ValueError(f'login_tables={login_tables!r} 必须是表名字符串数组')
    if any(not part for part in path):
        raise ValueError('base_scene 路径段不能为空，请用 " > " 连接真实表名')
    bad = [table for table in path + login_tables if not re.fullmatch(r'[a-z_][a-z_0-9]*', table)]
    if bad:
        raise ValueError('base_scene / login_tables 表名格式不合法（只填不带 schema 前缀的小写纯表名）：'
                         + '、'.join(dict.fromkeys(bad)))
    if catalog is not None:
        unknown = [table for table in path + login_tables if table not in catalog]
        if unknown:
            raise ValueError('base_scene / login_tables 含不在数据库目录中的表：'
                             + '、'.join(dict.fromkeys(unknown)))
    if len(set(path)) != len(path):
        dups = list(dict.fromkeys(table for table in path if path.count(table) > 1))
        raise ValueError('base_scene 包含重复表名：' + '、'.join(dups))
    forbidden = [table for table in path if table in login_tables or table in private_tables]
    if forbidden:
        raise ValueError('base_scene 不能包含登录表或受保护系统表：' + '、'.join(dict.fromkeys(forbidden))
                         + '（请从该层截断，无安全祖先时清空 base_scene 并将 can_share_base 置 false）')
    return {'document': document_id, 'base_scene': base, 'can_share_base': share,
            'data_requirements': requirements.strip(), 'login_tables': login_tables,
            'shared_states': validate_shared_states(plan['shared_states'], catalog)}


def infer_candidate(scene, rows, catalog, private_tables):
    """Propose only unambiguous chains. Authorization and assertions still need group review."""
    states = scene['shared_states']
    if any(s['key'] == 'global' or s.get('impact') == 'global' for s in states):
        return ''
    excluded = set(scene['login_tables']) | private_tables
    excluded.update(s['key'] for s in states if s.get('impact') == 'account')
    excluded.update(s['container'] for s in states if s['mode'] == 'destroy')

    def chain(table, visited):
        if table in visited:
            return None
        parents = {fk['table'] for fk in catalog[table].get('foreign_keys', ())
                   if fk.get('schema', 'public') == 'public' and fk.get('table') in catalog
                   and fk['table'] not in excluded and fk['table'] != table}
        paths = [chain(p, visited | {table}) for p in parents]
        if None in paths:
            return None
        longest = max(paths, key=len, default=())
        if all(longest[:len(p)] == p for p in paths):
            return longest + (table,)
        return None

    anchors = {s['container'] for s in states if s.get('impact') == 'container'}
    paths = []
    for table in (anchors | rows) - excluded:
        path = chain(table, set())
        if path:
            prefix = path[:next((i for i, t in enumerate(path) if t in rows), len(path))]
            if prefix:
                paths.append(prefix)
    if not paths:
        return ''
    common = []
    for level in zip(*paths):
        if len(set(level)) != 1:
            break
        common.append(level[0])
    return ' > '.join(common)


class ScenarioEvaluator:
    def __init__(self, model: Optional[ModelClient] = None, *, platform=None):
        self.platform = platform
        self.private_tables = platform.protected_tables | platform.login_tables if platform else frozenset()
        self.model = model if model is not None else ModelClient()

    def build_scenario_plan(self, document, *, catalog=None, evidence_dir=None):
        options = {'catalog': catalog}
        for attempt in range(2):
            capture, plan = {}, None
            if evidence_dir is not None:
                options['capture'] = capture
            try:
                plan = self.model.plan_document(document, **options)
                capture.setdefault('candidate', plan)
                result = self._validate(document, plan, catalog)
                scene = result['scene']
                rows = restrict_shared_path(scene, result['resource_intent'])
                reason = plan.get('no_shared_base_reason')
                if catalog and not scene['base_scene']:
                    candidate = infer_candidate(scene, rows, catalog, self.private_tables)
                    if candidate:
                        result['candidate_basis'] = dict(reason=reason or '初评未提供公共路径', path=candidate)
                        scene.update(base_scene=candidate, can_share_base=True)
                return result
            except (IntegrationError, KeyError, TypeError, ValueError) as error:
                incomplete = isinstance(error, IntegrationError)
                if incomplete and error.code != 'INCOMPLETE_SCOPE_PLAN':
                    raise
                if evidence_dir is not None and 'candidate' in capture:
                    write_json(dict(capture, attempt=attempt + 1, scenario_id=document.scenario_id, reason=str(error)),
                               evidence_dir / f'scenario-candidate-{attempt + 1}.json')
                if attempt:
                    if incomplete:
                        raise
                    raise IntegrationError('DeepSeek', 'INVALID_SCENARIO_PLAN', cause=str(error)) from None
                if isinstance(plan, dict) and not incomplete:
                    options['previous_candidate'] = plan
                else:
                    options.pop('previous_candidate', None)
                options['feedback'] = '上次响应未完整结束，请精简摘要和证据，完整覆盖所有用例。' if incomplete else str(error)

    def _validate(self, document, plan, catalog):
        if not isinstance(plan, dict):
            raise ValueError('初评结果必须为 JSON 对象')
        errors = []
        ids = [case.case_id for case in document.cases]
        values = plan.get('resource_intent')
        scope, target_errors = inspect_model_targets(values, ids, catalog)
        try:
            if not target_errors:
                plan = dict(plan, shared_states=_initial_states(plan['shared_states'], scope, catalog, self.platform))
            scene = validate_scene(document.scenario_id, plan, catalog, self.private_tables)
        except (KeyError, ValueError) as error:
            errors.append(f'场景字段校验失败：{error}')
        errors.extend(target_errors)
        if not errors:
            check_self_targets(scene['shared_states'], scope)
        exempt = None
        numbers = plan.get('no_row_case_ids', [])
        try:
            exempt = expand_cases(numbers, ids)
        except ValueError as error:
            errors.append(f'no_row_case_ids={numbers!r}，{error}')
        if exempt is not None and isinstance(values, list) and len(scope) == len(values):
            for target in scope:
                if target['scope'] == 'ROW' and len(ids) == 1:
                    target.setdefault('case_ids', ids)
            if len(ids) > 1 and not exempt and not any(t['scope'] == 'ROW' for t in scope):
                errors.append(f'无 ROW 目标，请在 no_row_case_ids 中列出全部用例 {list(range(1, len(ids) + 1))}')
            try:
                check_case_targets(scope, ids, exempt)
            except ValueError as error:
                errors.append(str(error))
        original = document.title + '\n' + '\n'.join(
            '\n'.join((case.name, case.preconditions, case.steps, case.expected)) for case in document.cases)
        for index, target in enumerate(scope):
            if len(target.get('case_ids', [])) > 1:
                quote = target['evidence'].strip()
                if not quote or quote not in original:
                    errors.append(f"resource_intent[{index}]（{target['kind']}）的共用依据 {quote!r} 未匹配原文，"
                                     "无明确跨用例同一对象要求时按用例拆成独立 ROW")
            if target['binding'] and (not target['evidence'] or target['evidence'] not in original
                                                  or not re.search(r'(?<![0-9])' + re.escape(target['row_id'])
                                                                   + r'(?![0-9])', target['evidence'])):
                errors.append(f"resource_intent[{index}].evidence={target['evidence']!r} 必须包含原文 ID {target['row_id']}")
        if errors:
            raise ValueError('请一次修正以下问题并返回完整 JSON（数组下标从 0 开始）：\n' + '\n'.join(errors))
        return {'scene': scene, 'resource_intent': scope, 'no_row_case_ids': exempt}
