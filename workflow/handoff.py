"""Expand compact model declarations into document-owned runtime references."""
from collections import defaultdict, deque
import re

from tools.logical_relations import literal


def shared_rows(scope, data, created, known):
    """Only ambiguous container tables require an explicit ID from one member."""
    result = {}
    for member, fields in data.items():
        if fields.get('shared', {}).keys() - {t for t, ids in scope if member in ids}:
            raise ValueError('shared 只能指定当前文档获准的共享层')
    for table, members in scope:
        refs = {data[m]['shared'][table] for m in members.intersection(data)
                if table in data[m].get('shared', {})}
        previous = known.get((table, members))
        if previous:
            refs.add(previous)
        if not refs:
            refs = {identity for kind, identity in created if kind == table}
        if len(refs) != 1:
            raise ValueError(f'共享层 {table} 无法唯一确定，请在一个成员的 testData.shared 指定该表 ID')
        identity = refs.pop()
        if ((table, identity) in created) != (previous is None):
            raise ValueError(f'共享行 {table} {identity} 必须由首次使用它的批次创建且只创建一次')
        for member in members.intersection(data):
            if identity in data[member].get('extra', {}).get(table, ()):
                raise ValueError(f'文档 {member} 的共享行 {table} {identity} 已归入 shared，'
                                 f'请从 testData.extra.{table} 移除此 ID，私有行需使用独立 ID')
        result[table, members] = identity
    return result


def declarations(raw):
    if not isinstance(raw, dict) or raw.keys() - {'accounts', 'extra', 'shared'}:
        raise ValueError('testData 只允许 accounts、extra、shared，无需重复目标和辅助行')
    for field, values in raw.items():
        if not isinstance(values, dict):
            raise ValueError('testData.' + field + ' 必须是对象')
        for name, value in values.items():
            ids = value if field == 'extra' else [value]
            if (not name.strip() or not isinstance(ids, list) or not ids
                    or any(not isinstance(i, str) or not re.fullmatch('[1-9][0-9]*', i) for i in ids)):
                raise ValueError('testData.' + field + ' 需要有效名称和正整数字符串 ID')
    return raw


def private_refs(doc, data, rows, platform, shared_parents=()):
    refs = {}
    seen = set()
    bound = {t['key'] for t in doc['target_conditions'] if t.get('binding')}

    def add(key, table, identity, *, alias=False):
        if (table, identity) not in rows and key not in bound:
            raise ValueError(f'{table} {identity} 不在本次新增行中')
        if key in refs or (not alias and (table, identity) in seen):
            raise ValueError(f'重复声明定位键或目标 {key}，已分配的 ROW 无需再声明')
        seen.add((table, identity))
        refs[key] = dict(table=table, id=identity)

    for t in doc['target_conditions']:
        if t['scope'] == 'ROW':
            add(t['key'], t['kind'], t['row_id'])
    targets = set(seen)
    for role, identity in data.get('accounts', {}).items():
        tables = platform.login_tables or doc['analysis']['scene']['login_tables']
        candidates = [t for t in tables if (t, identity) in rows
                      and t not in shared_parents and t not in platform.shared_primary_keys]
        if len(candidates) != 1:
            raise ValueError(f'登录角色 {role} 未唯一匹配新建账号，请核对 login_tables 和 ID')
        table = candidates[0]
        add('account_' + role, table, identity, alias=(table, identity) in targets)
    for table, ids in data.get('extra', {}).items():
        for identity in ids:
            add(f'{table}_{identity}', table, identity)
    return refs


def add_row_ref(refs, table, identity, *, shared=False):
    key = 'shared_' + table if shared else f'{table}_{identity}'
    if key in refs:
        raise ValueError('定位键冲突，请更换账号角色名：' + key)
    refs[key] = dict(table=table, id=identity)


def document_handoff(doc, raw, writes, platform, shared_parents):
    data = declarations(raw)
    if data.get('shared'):
        raise ValueError('单篇不允许声明组级共享行')
    rows = {(r['table'], identity) for r in writes if r.get('count', 1) == 1
            and (identity := literal(r['values'].get('id'))) and identity.isdecimal()}
    refs = private_refs(doc, data, rows, platform, shared_parents)
    explicit = {(ref['table'], ref['id']) for ref in refs.values()}
    for table, identity in sorted(rows - explicit):
        add_row_ref(refs, table, identity)
    return refs


def ownership_metadata(metadata, shared_parents):
    # Keep the database snapshot unchanged for runtime schema checks.
    metadata = dict(metadata)
    for child in metadata.keys() & shared_parents.keys():
        parent = shared_parents[child]
        info = metadata[child]
        parents = info.get('parents', {})
        if parents.get('id', parent) != parent or info.get('parent_keys', {}).get('id', 'id') != 'id':
            raise ValueError('共享主键与已有关联冲突：' + child)
        if 'id' not in parents:
            metadata[child] = dict(info, parents={**parents, 'id': parent})
    return metadata


def propagate(owners, links, audit_links, *, by_case=False):
    children = defaultdict(set)
    for child, column, parent in links:
        if (column, parent[0]) not in audit_links:
            children[parent].add(child)
    queue = deque(row for row, members in owners.items() if by_case or len(members) == 1)
    while queue:
        parent = queue.popleft()
        for child in children[parent]:
            if child in owners:
                if by_case and not owners[child] <= owners[parent]:
                    raise ValueError('专属子记录跨用例引用目标：' + child[0])
                continue
            owners[child] = owners[parent]
            queue.append(child)


def case_data_owners(targets, data, footprint, metadata, audit_links=()):
    owners = {(t['kind'], t['row_id']): set(t['case_ids']) for t in targets if t.get('case_ids')}
    if not owners:
        return {}
    links = []
    for row in footprint['writes']:
        table, values = row['table'], row['values']
        info = metadata.get(table, {})
        identity = literal(values.get('id'))
        if identity is None:
            continue
        for column, parent in info.get('parents', {}).items():
            value = literal(values.get(column))
            if value is not None and info.get('parent_keys', {}).get(column, 'id') == 'id':
                links.append(((table, identity), column, (parent, value)))
    propagate(owners, links, audit_links, by_case=True)
    return {key: sorted(owners[ref['table'], ref['id']]) for key, ref in data.items()
            if (ref['table'], ref['id']) in owners}


def complete_owners(rows, owners, links, audit_links):
    propagate(owners, links, audit_links)
    missing = rows.keys() - owners.keys()
    if missing:
        sample = ', '.join(f'{t}:{i}' for t, i in sorted(missing)[:16])
        raise ValueError(f'无法确定 {len(missing)} 行归属，请在所属文档 testData.extra 按表补充 ID：{sample}')
