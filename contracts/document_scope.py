"""Structured document resource intentions, before IDs are allocated."""
import re


DOCUMENT_PLAN_FIELDS = ('source_hash', 'case_ids', 'target_conditions', 'sql_plan', 'resources', 'relation_snapshot', 'platform', 'analysis')


def normalize_scene_path(value):
    if not isinstance(value, str):
        raise ValueError('公共路径必须为字符串')
    return ' > '.join(part.strip() for part in value.split('>'))


def restrict_shared_path(scene, targets):
    """Keep only the model-approved prefix above every case-owned row."""
    rows = {t['kind'] for t in targets if t['scope'] == 'ROW'}
    path = scene['base_scene'].split(' > ') if scene['can_share_base'] else []
    depth = next((i for i, table in enumerate(path) if table in rows), len(path))
    scene.update(base_scene=' > '.join(path[:depth]), can_share_base=depth > 0)
    return rows


def valid_state_key(key, catalog=None):
    if not isinstance(key, str) or not re.fullmatch(r'(?:state\.)?[a-z_][a-z_0-9]*', key):
        return False
    if key in {'state.global', 'state.unknown'}:
        return False
    if catalog is None or key == 'global':
        return True
    if key.startswith('state.'):
        return key.removeprefix('state.') not in catalog
    return key in catalog


def state_value(value):
    if type(value) not in (bool, int) and not (isinstance(value, str) and value and value == value.strip()):
        raise ValueError('共享状态值必须为布尔值、整数或已去除首尾空白的非空字符串')
    # JSON booleans and integers are distinct even though False == 0 in Python.
    return type(value), value


def check_required_state(required, key, value):
    typed = state_value(value)
    if key in required and state_value(required[key]) != typed:
        raise ValueError('同一共享状态要求的值相互矛盾')
    required[key] = value


def access_unknown(values, *, catalog=None, allow_legacy=True):
    """Classify uncertainty explicitly; legacy text remains unbounded uncertainty."""
    if not isinstance(values, list):
        raise ValueError('access.unknown 必须为数组')
    result = []
    for item in values:
        if allow_legacy and isinstance(item, str) and item.strip():
            result.append(item)
            continue
        if not isinstance(item, dict):
            raise ValueError('未知项必须为结构化对象')
        description, impact, tables, reason = (item.get(k) for k in ('description', 'impact', 'tables', 'reason'))
        if isinstance(tables, list) and any(
                not isinstance(table, str) or not re.fullmatch('[a-z_][a-z_0-9]*', table) for table in tables):
            raise ValueError('未知项 tables 须填不带 schema 前缀的纯表名（只填表名，不要填写 schema.表名）')
        if (not isinstance(description, str) or not description.strip() or impact not in ('WRITE', 'NONE')
                or not isinstance(reason, str) or not reason.strip() or not isinstance(tables, list)
                or any(table in {'global', 'unknown'} for table in tables)
                or impact == 'NONE' and tables):
            raise ValueError('未知项须声明写入影响、表范围及判断依据')
        if catalog is not None and any(table not in catalog for table in tables):
            raise ValueError('未知项涉及的表不在数据库目录中')
        bounded = item.get('bounded_tables', [])
        if not isinstance(bounded, list) or any(t not in tables for t in bounded):
            raise ValueError('bounded_tables 必须是已核实影响边界的 tables 子集')
        entry = dict(description=description, impact=impact, tables=sorted(set(tables)), reason=reason)
        if bounded:
            entry['bounded_tables'] = sorted(set(bounded))
        result.append(entry)
    return result


def access_write_scope(analysis, targets):
    """Minimum conservative business write coverage, independent of setup SQL."""
    tables, notes, exclusive = set(), set(), False
    access = analysis.get('access', {})
    declared = access.get('writes', [])
    if not isinstance(declared, list):
        declared = [None]
    covered = {t['kind'] for t in targets if t['mode'] == 'WRITE'}
    for table in declared:
        if not isinstance(table, str) or not re.fullmatch('[a-z_][a-z_0-9]*', table) or table in {'global', 'unknown'}:
            exclusive = True
            notes.add('业务写入未映射到明确表，按独占处理')
        elif table not in covered:
            tables.add(table)
    try:
        unknown = access_unknown(access.get('unknown', []))
    except ValueError:
        unknown = ['未知项分类无效']
    for item in unknown:
        if isinstance(item, str):
            exclusive = True
            notes.add('未分类的未知访问，按独占处理：' + item)
        elif item['impact'] == 'WRITE':
            if item['tables']:
                tables.update(item['tables'])
                for table in item['tables']:
                    notes.add('可能写入尚未核验，计入运行期影响：' + table + '；' + item['description'])
            else:
                exclusive = True
                notes.add('可能写入的表范围未知，按独占处理：' + item['description'])
    return tables, exclusive, notes


def expand_cases(numbers, case_ids):
    if not isinstance(numbers, list) or any(type(i) is not int or not 1 <= i <= len(case_ids) for i in numbers):
        raise ValueError('用例编号必须是本文档从 1 开始的整数')
    return [case_ids[i - 1] for i in numbers]


def numbered_targets(doc):
    numbers = {key: i for i, key in enumerate(doc.get('case_ids', []), 1)}
    return [dict(t, case_ids=[numbers[c] for c in t['case_ids']]) if 'case_ids' in t else t
            for t in doc['target_conditions']]


def model_targets(values, case_ids, catalog):
    targets, errors = inspect_model_targets(values, case_ids, catalog)
    if errors:
        raise ValueError('\n'.join(errors))
    return targets


def inspect_model_targets(values, case_ids, catalog):
    if not isinstance(values, list):
        return [], [f'resource_intent 必须为数组，实际为 {values!r}']
    targets, errors = [], []
    for i, raw in enumerate(values):
        path = f'resource_intent[{i}]'
        if not isinstance(raw, dict):
            errors.append(f'{path} 必须是对象，实际为 {raw!r}')
            continue
        if 'key' in raw:
            errors.append(f"{path}.key={raw['key']!r} 请删除，目标由宿主自动编号")
        item = dict(raw, key=f't{i + 1}')
        if 'case_ids' in item:
            numbers = item.pop('case_ids')
            if item.get('scope') == 'TABLE':
                errors.append(f"{path}.case_ids={numbers!r}，TABLE 禁止填写 case_ids，请删除该字段")
            else:
                try:
                    item['case_ids'] = expand_cases(numbers, case_ids)
                except ValueError as error:
                    errors.append(f"{path}.case_ids={numbers!r}，{error}")
                    continue
        try:
            targets.extend(resource_intent([item], catalog=catalog, identity_only=True))
        except ValueError as error:
            errors.append(f'{path} {error}')
    return targets, errors


def resource_intent(values, *, catalog=None, identity_only=False):
    if values is None:
        return None
    if not isinstance(values, list):
        raise ValueError('resource_intent 必须为数组')
    result, keys = [], set()
    for value in values:
        if not isinstance(value, dict):
            raise ValueError('资源目标必须是对象')
        key, kind, binding, scope = (value.get(name) for name in ('key', 'kind', 'binding', 'scope'))
        mode = value.get('mode') if not identity_only else 'READ'
        if 'id' in value:
            raise ValueError('目标字段 id 已改为 row_id，请重新预处理')
        identity, requirements = value.get('row_id'), value.get('requirements', [])
        invalid = []
        if not isinstance(key, str) or not key.strip() or key in keys:
            invalid.append(f'key={key!r} 必须为非空且不重复的字符串')
        if not isinstance(kind, str) or not re.fullmatch(r'[a-z_][a-z_0-9]*', kind):
            invalid.append(f'kind={kind!r} 必须为小写表名、global 或 unknown')
        if type(binding) is not bool:
            invalid.append(f'binding={binding!r} 必须为布尔值')
        if scope not in ('ROW', 'TABLE'):
            invalid.append(f'scope={scope!r} 必须为 ROW 或 TABLE')
        if mode not in ('READ', 'WRITE'):
            invalid.append(f'mode={mode!r} 必须为 READ 或 WRITE')
        if not isinstance(requirements, list) or any(not isinstance(t, str) or not t.strip() for t in requirements):
            invalid.append(f'requirements={requirements!r} 必须为字符串数组，每项非空')
        if invalid:
            raise ValueError('，'.join(invalid))
        if binding:
            if (not isinstance(identity, str) or not re.fullmatch('[1-9][0-9]*', identity)
                    or int(identity) > 2**63-1 or scope != 'ROW' or kind in {'global', 'unknown'}):
                raise ValueError('明确目标必须有合法数字 ID')
        elif identity is not None:
            raise ValueError('未指定对象时不能臆造 ID')
        if kind in {'global', 'unknown'} and scope != 'TABLE':
            raise ValueError('全局或未知范围必须使用 TABLE')
        if catalog is not None and kind not in {'global', 'unknown'}:
            if kind not in catalog:
                raise ValueError('目标表不在数据库目录中：' + kind)
            if scope == 'ROW' and (catalog[kind]['primary_key'] != ['id']
                                      or catalog[kind]['id_type'] != 'int8'):
                raise ValueError('目标分配只支持 bigint 单列 id，其他表须声明集合范围：' + kind)
        evidence = value.get('evidence', '')
        if not isinstance(evidence, str):
            raise ValueError('资源依据必须是文本')
        keys.add(key)
        item = dict(key=key, kind=kind, binding=binding, scope=scope, row_id=identity,
                    requirements=requirements, evidence=evidence)
        if 'case_ids' in value:
            ids = value['case_ids']
            if scope == 'TABLE':
                raise ValueError(f'{key} 为 TABLE，禁止填写 case_ids，实际为 {ids!r}')
            if (not isinstance(ids, list) or not ids
                    or any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids)):
                raise ValueError('ROW.case_ids 必须是非空且不重复的用例编号数组')
            item['case_ids'] = ids
        if 'parent_key' in value:
            if not isinstance(value['parent_key'], str) or not value['parent_key'].strip() or scope != 'ROW':
                raise ValueError('共享主键 parent_key 必须引用父表 ROW 目标')
            item['parent_key'] = value['parent_key']
        if not identity_only:
            item['mode'] = mode
        result.append(item)
    return result


def resolve_ui_access(value, allocated, *, catalog):
    """Resolve SQL Agent access against host-allocated identities; no new row IDs."""
    if not isinstance(value, dict):
        raise ValueError('SQL Agent 必须返回 uiAccess')
    access = {}
    for mode in ('reads', 'writes'):
        tables = value.get(mode)
        if isinstance(tables, list) and any(
                not isinstance(t, str) or not re.fullmatch('[a-z_][a-z_0-9]*', t) for t in tables):
            raise ValueError(f'uiAccess.{mode} 须填不带 schema 前缀的纯表名（只填表名，不要填写 schema.表名）')
        if (not isinstance(tables, list) or any(not isinstance(t, str) or t not in catalog for t in tables)):
            raise ValueError('uiAccess 读写表必须来自真实数据库目录')
        access[mode] = sorted(set(tables))
    access['unknown'] = access_unknown(value.get('unknown'), catalog=catalog, allow_legacy=False)
    modes = value.get('targets')
    required = {t['key'] for t in allocated if t['scope'] == 'ROW'}
    if (not isinstance(modes, dict) or modes.keys() != required
            or any(mode not in ('READ', 'WRITE') for mode in modes.values())):
        raise ValueError('uiAccess.targets 仅接受全部已分配 ROW 编号到 READ/WRITE 的映射，'
                         '表级访问写入 reads/writes。需要的编号：' + str(sorted(required)))
    targets = []
    for t in allocated:
        mode = modes.get(t['key'], 'WRITE' if t['kind'] in access['writes'] else 'READ')
        targets.append(dict(t, mode=mode))
    return access, targets


def check_case_targets(targets, case_ids, no_row_case_ids=()):
    rows = [(index, t) for index, t in enumerate(targets) if t['scope'] == 'ROW']
    if not rows and not no_row_case_ids:
        return
    errors = []
    valid_exempt = isinstance(no_row_case_ids, (list, tuple)) and all(i in case_ids for i in no_row_case_ids)
    if not valid_exempt or len(set(no_row_case_ids)) != len(no_row_case_ids):
        errors.append('no_row_case_ids 只能列出本文档不重复的用例编号')
    exempt = set(no_row_case_ids) if valid_exempt else set()
    covered = set()
    missing_rows = []
    for index, row in rows:
        ids = row.get('case_ids')
        if not isinstance(ids, list) or not ids:
            missing_rows.append(f'resource_intent[{index}]（{row["kind"]}）')
            continue
        if any(i not in case_ids for i in ids) or len(set(ids)) != len(ids):
            errors.append(f'resource_intent[{index}]（{row["kind"]}）的 case_ids 必须是不重复的本文档用例编号')
            continue
        covered.update(ids)
    if missing_rows:
        errors.append('以下 ROW 缺少必填字段 case_ids（请填写从 1 开始的整数数组，例如 [1]）：' + '、'.join(missing_rows))
    overlap = [i for i, key in enumerate(case_ids, 1) if key in covered and key in exempt]
    missing = [i for i, key in enumerate(case_ids, 1) if key not in covered and key not in exempt]
    if overlap:
        errors.append(f'用例 {overlap} 同时出现在 ROW.case_ids 和 no_row_case_ids，请只保留一方')
    if missing:
        errors.append(f'遗漏用例 {missing}，请把 {missing} 中无需预置行的编号加入顶层 "no_row_case_ids"，需预置行的补入对应 ROW.case_ids，每个编号只选一方')
    if errors:
        raise ValueError('\n'.join(errors))


def check_target_bindings(targets, footprint):
    created = set()
    for row in (footprint or {}).get('writes', []):
        identity = row['values'].get('id', '')
        if re.fullmatch(r"\+?[0-9]+|'[0-9]+'", identity):
            created.add((row['table'], str(int(identity.strip("'")))))
    seen = set()
    for target in targets:
        if target['scope'] == 'ROW':
            row = (target['kind'], target['row_id'])
            if row in seen:
                raise ValueError('独立目标重复使用同一行：' + target['key'])
            seen.add(row)
            if row not in created and (not target['binding'] or target.get('mode') == 'WRITE'):
                raise ValueError('目标必须由本计划自建，不能用锁授权历史写入：' + target['key'])
