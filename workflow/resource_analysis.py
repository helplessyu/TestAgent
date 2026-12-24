"""Bind document targets, compile resource scopes, and recommend dispatch order."""
from itertools import combinations
from uuid import UUID

from workflow.instance_paths import STATE_MODES, instance_scopes
from contracts.document_scope import resource_intent, check_target_bindings, access_write_scope
from runtime.resource_locks import ResourceOccupancy, conflict_reasons, member_claims, tag_resources
from tools.logical_relations import literal as _literal


def allocate_targets(document_id, analysis, *, reserved=None, occupied=None, shared_parents=None):
    targets = resource_intent(analysis.get('resource_intent'), identity_only=True) or []
    if reserved is None:
        reserved = set()
    reserved.update(item['row_id'] for item in targets if item['row_id'])
    shared_parents = shared_parents or {}
    owners = list(range(len(targets)))
    def root(index):
        while owners[index] != index:
            index = owners[index]
        return index
    rows = [i for i, t in enumerate(targets) if t['scope'] == 'ROW']
    paired = {}
    for i in sorted(rows, key=lambda n: ('parent_key' not in targets[n], not targets[n]['binding'], n)):
        child = targets[i]
        if child['kind'] not in shared_parents:
            if 'parent_key' in child:
                raise ValueError('parent_key 仅用于已确认的共享主键目标：' + child['key'])
            continue
        parent_table = shared_parents[child['kind']]
        parents = [j for j in rows if targets[j]['kind'] == parent_table]
        used = paired.setdefault(child['kind'], set())
        if 'parent_key' in child:
            candidates = [j for j in parents if targets[j]['key'] == child['parent_key']]
            if not candidates:
                raise ValueError('parent_key 未指向对应父表 ROW 目标：' + child['key'])
        else:
            candidates = [j for j in parents if child['binding'] and targets[j]['binding']
                          and targets[j]['row_id'] == child['row_id']]
            if not candidates:
                candidates = [j for j in parents if j not in used]
                if len(candidates) > 1:
                    raise ValueError('共享主键存在多个父目标，须用 parent_key 明确配对：' + child['key'])
        if candidates:
            parent = candidates[0]
            if set(child.get('case_ids', [])) != set(targets[parent].get('case_ids', [])):
                raise ValueError('共享主键父子目标须归属相同用例')
            owners[root(i)] = root(parent)
            used.add(parent)
    groups = {}
    for i in rows:
        groups.setdefault(root(i), []).append(targets[i])
    candidate = (UUID(document_id).int & ((1 << 63)-1)) or 1
    for members in groups.values():
        tables = {t['kind'] for t in members}
        for table in tuple(tables):
            path = set()
            while table in shared_parents:
                if table in path:
                    raise ValueError('共享主键关系存在循环')
                path.add(table)
                table = shared_parents[table]
                tables.add(table)
        fixed = {t['row_id'] for t in members if t['binding']}
        if len(fixed) > 1:
            raise ValueError('共享主键配对目标的原文绑定 ID 不一致')
        if fixed:
            identity = fixed.pop()
            must_be_empty = ({t['kind'] for t in members if not t['binding']}
                             | (tables - {t['kind'] for t in members}))
            if occupied is not None and any(occupied(t, identity) for t in sorted(must_be_empty)):
                raise ValueError('共享主键绑定 ID 对应的新建目标已占用：' + identity)
        else:
            while (str(candidate) in reserved or occupied is not None
                   and any(occupied(t, str(candidate)) for t in sorted(tables))):
                candidate = candidate % (2**63-1) + 1
            identity = str(candidate)
        for item in members:
            item['row_id'] = identity
        reserved.add(identity)
    return targets


def compile_resources(analysis, targets, footprint, metadata, *, setup_tables=None, platform='generic', refs=None):
    check_target_bindings(targets, footprint)
    notes = set()
    access = analysis.get('access', {})
    observed = set(access.get('reads', []))
    rows = (footprint or {}).get('writes', [])
    setup = {row['table'] for row in rows}
    cleanup = set((footprint or {}).get('cleanup_tables', []))
    declared = (analysis.get('scope_phase') == 'SQL_AGENT_FINAL'
                and analysis.get('resource_intent') == [] and not targets
                and all(isinstance(access.get(field), list) for field in ('reads', 'writes', 'unknown'))
                and (access['reads'] or access['writes'] or not (rows or cleanup or setup_tables)))
    exclusive = not analysis.get('resource_intent') and not declared
    if {item['key'] for item in analysis.get('resource_intent') or []} != {item['key'] for item in targets}:
        exclusive = True
    if exclusive:
        notes.add('缺少明确的结构化范围')

    uncertain_tables, uncertain_exclusive, uncertain_notes = access_write_scope(analysis, targets)
    exclusive = exclusive or uncertain_exclusive
    notes.update(uncertain_notes)
    protected = set()

    runtime = {t['kind'] for t in targets if t['mode'] == 'WRITE'} | uncertain_tables
    for table in runtime | setup:
        if table in uncertain_tables and table not in metadata:
            exclusive = True
            notes.add('业务写入表缺少关系元数据，按独占处理：' + table)
        info = metadata.get(table, {})
        if info.get('unknown_dependencies'):
            exclusive = True
            notes.add('约束或触发器存在未知跨表依赖：' + table)
        if info.get('unknown_defaults') and table in runtime:
            exclusive = True
            notes.add('UI 写入可能执行影响范围未知的默认表达式：' + table)
        if info.get('unsupported_unique'):
            protected.add(table)
            notes.add('唯一索引无法精确编译，按业务模块互斥：' + table)
        for constraint in info.get('exclusions', []):
            protected.add(table)
            notes.add('排他约束按业务模块互斥：' + table + '.' + constraint['name'])

    for target in targets:
        table = target['kind']
        if table in {'global', 'unknown'}:
            exclusive = True
            notes.add(target.get('evidence') or '全局或未知范围')
            continue
        if target['mode'] == 'READ':
            observed.add(table)

    owned = None if refs is None else {(v['table'], str(v['id'])) for v in refs.values()}
    created = {(row['table'], _literal(row['values'].get('id'))) for row in rows} if owned is not None else None
    for row in rows:
        table, values = row['table'], row['values']
        row_id = _literal(values.get('id'))
        info = metadata.get(table)
        if not isinstance(info, dict):
            exclusive = True
            notes.add('缺少写入表的关系元数据：' + table)
            continue
        if any(column not in values or values[column].lower() == 'default'
               for column in info.get('unknown_defaults', [])):
            exclusive = True
            notes.add('将执行影响范围未知的默认表达式：' + table)
        for relation in info.get('logical_relations', []):
            if relation['column'] in values and relation.get('source') == 'model':
                label = '待人工核验' if relation.get('review_status') == 'pending' else '人工已确认'
                notes.add('语义推断关联（' + label + '）：' + table + '.' + relation['column']
                          + ' → ' + relation['target_table'] + '.' + relation['target_column'])
        if _literal(values.get('id')) is None:
            if 'id' in values and values['id'].lower() not in {'default', 'null'}:
                protected.add(table)
                exclusive = True
                notes.add('无法精确确定显式主键范围：' + table)
            elif not info.get('id_allocator'):
                protected.add(table)
                exclusive = True
                notes.add('未确认数据库主键分配方式：' + table)
            else:
                notes.add('主键由数据库发号器生成，计入造数范围：' + table)
        for column, value in values.items():
            if value.lower() == 'null' or column == 'id':
                continue
            needs_parent = (column in info.get('unresolved_columns', [])
                            or column.endswith('_id') and column not in info.get('non_foreign_keys', []))
            if needs_parent and column not in info.get('parents', {}):
                exclusive = True
                notes.add('未确认的关联：' + table + '.' + column)
        for column, parent in info.get('parents', {}).items():
            value = _literal(values.get(column))
            if column not in values or values[column].lower() == 'null':
                continue
            key = info.get('parent_keys', {}).get(column, 'id')
            if value is None or parent is None:
                exclusive = True
                notes.add('不支持或有歧义的关联：' + table + '.' + column)
            else:
                if (owned is None or row_id is None
                        or ((table, row_id) in owned and ((parent, value) in owned or (parent, value) not in created))):
                    observed.add(parent)
                if key != 'id' and [key] not in metadata.get(parent, {}).get('unique', []):
                    exclusive = True
                    notes.add('关联目标唯一键元数据不完整：' + parent + '.' + key)
        unique = info.get('unique', [])
        for columns in unique:
            if columns == ['id']:
                continue
            missing = [column for column in columns if column not in values]
            if missing:
                if any(info.get('defaults', {}).get(column) is not False for column in missing):
                    protected.add(table)
                    notes.add('唯一键默认值无法确定，按业务模块互斥：' + table + '.' + ','.join(missing))
                continue
            if any(values[column].lower() == 'null' for column in columns):
                continue
            if any(_literal(values[column]) is None for column in columns):
                protected.add(table)
                notes.add('唯一值无法确定，按业务模块互斥：' + table + '.' + ','.join(columns))

    if setup_tables is not None:
        cleanup.intersection_update(setup_tables)
        if set(setup_tables) - setup:
            exclusive = True
            setup.update(setup_tables)
            notes.add('预检出现未建模的 setup 触发器写入')
    scene = analysis.get('scene', {})
    states = scene.get('shared_states', [])
    resources = tag_resources(states, setup=setup, cleanup=cleanup, runtime=runtime,
                              observed=observed, protected=protected, exclusive=exclusive)
    if not resources['exclusive']:
        scopes = instance_scopes(platform, metadata, rows, refs, targets, scene, access, protected, resources)
        if scopes:
            resources['scopes'] = scopes
        for state in states:
            mode = STATE_MODES[state['mode']]
            if state.get('impact') in ('self', 'container', 'account') and state['key'] not in scopes.get(mode, {}):
                notes.add('实例范围未核实，保留模块保护：' + state['key'])
    return resources, sorted(notes)


def collision_tags(documents):
    """Detect colliding setup literals once per batch. Only the affected module is reserved."""
    writers, readers = {}, {}
    for doc in documents:
        identity = doc['document_id']
        plan = doc['sql_plan'] or {}
        metadata = plan.get('scope_metadata', {})
        for target in doc['target_conditions']:
            if target['scope'] == 'ROW' and target['binding']:
                key = (target['kind'], ('id',), (target['row_id'],))
                readers.setdefault(key, set()).add(identity)
        for row in plan.get('sql_footprint', {}).get('writes', []):
            table, values = row['table'], row['values']
            info = metadata.get(table, {})
            for columns in {('id',), *map(tuple, info.get('unique', []))}:
                literals = tuple(_literal(values.get(c)) for c in columns)
                if None not in literals:
                    writers.setdefault((table, columns, literals), set()).add(identity)
            for column, parent in info.get('parents', {}).items():
                value = _literal(values.get(column))
                if value is not None and parent:
                    key = info.get('parent_keys', {}).get(column, 'id')
                    readers.setdefault((parent, (key,), (value,)), set()).add(identity)
    result = {}
    for key, owners in writers.items():
        if len(owners | readers.get(key, set())) > 1:
            for identity in owners:
                result.setdefault(identity, set()).add(key[0])
    return result


def protect_collisions(documents, group_plans=None):
    units = {}
    for item in documents:
        group = (item['sql_plan'] or {}).get('group_id')
        if group:
            unit = units.setdefault(group, dict(document_id=group, sql_plan=group_plans[group], target_conditions=[]))
            unit['target_conditions'].extend(item['target_conditions'])
        else:
            units[item['document_id']] = item
    collisions = collision_tags(units.values())
    for item in documents:
        tables = collisions.get((item['sql_plan'] or {}).get('group_id', item['document_id']))
        if tables:
            resources = item['resources']
            resources['collision_tags'] = sorted(tables)
            item.setdefault('scope_notes', []).append('批内固定身份或唯一值重叠，模块独占：' + ', '.join(sorted(tables)))


def recommend_order(manifest):
    ready = [item for item in manifest['documents'] if item['status'] == 'PLANNED']
    manifest['recommended_order'] = [item['document_id'] for exclusive in (False, True)
                                   for item in ready if item['resources']['exclusive'] == exclusive]


def _group_id(item):
    return item.get('group_id') or (item.get('sql_plan') or {}).get('group_id')


def _pack(units):
    batches = []
    for unit, claims in sorted(units.items(), key=lambda entry: any(r['exclusive'] for r in entry[1])):
        for occupancy, batch in batches:
            if all(not occupancy.conflicts(claim) for claim in claims):
                break
        else:
            occupancy, batch = ResourceOccupancy(), []
            batches.append((occupancy, batch))
        for claim in claims:
            occupancy.add(claim)
        batch.append(unit)
    return [batch for _, batch in batches]


def parallel_batches(documents):
    groups, units = {}, {}
    for item in documents:
        identity = item['document_id']
        group = _group_id(item)
        units.setdefault(group or identity, []).append(item['resources'])
        if group:
            groups.setdefault(group, {})[identity] = [member_claims(item['resources'])]
    batches = []
    for compatible in _pack(units):
        batch = {'groups': [], 'documents': []}
        for unit in compatible:
            if unit not in groups:
                batch['documents'].append(unit)
                continue
            batch['groups'].append(unit)
            rounds = _pack(groups[unit])
            if len(rounds) > 1:
                batch.setdefault('member_rounds', {})[unit] = rounds
        batches.append(batch)
    return batches


def document_conflicts(ready):
    for left, right in combinations(ready, 2):
        group = _group_id(left)
        a, b = left['resources'], right['resources']
        if group and group == _group_id(right):
            a, b = member_claims(a), member_claims(b)
        reasons = conflict_reasons(a, b)
        if reasons:
            yield {'documents': [left['document_id'], right['document_id']], 'reasons': reasons}


def feature_schedule(scenario, ready, pairs):
    """Aggregate final resource conflicts without widening the runtime lease."""
    features = {f'F{i}': feature for i, feature in enumerate(scenario.get('features', []), 1)}
    if not features:
        return {}
    owner = {m: key for key, feature in features.items() for m in feature['members']}
    active = {d['document_id'] for d in ready}
    available = {key for key, feature in features.items() if active.issuperset(feature['members'])}
    conflicts = {}
    internal_conflicts = []
    for pair in pairs:
        a, b = sorted(owner[m] for m in pair['documents'])
        if a == b:
            internal_conflicts.append(dict(feature=a, **pair))
        else:
            conflicts.setdefault((a, b), set()).update(pair['reasons'])
    dependencies = []
    parents = {key: set() for key in features}
    for edge in scenario.get('dependencies', []):
        a, b = owner[edge['before']], owner[edge['after']]
        if a != b:
            parents[b].add(a)
            dependencies.append(dict(before=a, after=b, reason=edge['reason']))

    # A document DAG can become cyclic after folding documents into business features.
    batches, done = [], set()
    while available - done:
        batch = []
        for key in features:
            if key not in available or key in done or not parents[key] <= done:
                continue
            if not any(tuple(sorted((key, other))) in conflicts for other in batch):
                batch.append(key)
        if not batch:
            break
        batches.append(batch)
        done.update(batch)
    internal = {pair['feature'] for pair in internal_conflicts}
    matrix = {}
    for a in features:
        matrix[a] = {}
        for b in features:
            if a == b:
                value = '×' if a in internal else '—'
            elif tuple(sorted((a, b))) in conflicts:
                value = '×'
            elif a not in available or b not in available:
                value = '?'
            else:
                value = '✓'
            matrix[a][b] = value
    blocked = available - done
    return dict(features=features, dependencies=dependencies, matrix=matrix, batches=batches,
                internal_conflicts=internal_conflicts,
                incomplete=[k for k in features if k not in available],
                blocked=[k for k in features if k in blocked],
                conflicts=[dict(features=[a, b], reasons=sorted(reasons))
                           for (a, b), reasons in conflicts.items()])


def conflict_report(manifest):
    ready = [item for item in manifest['documents'] if item['status'] == 'PLANNED']
    pairs = list(document_conflicts(ready))
    return {
        'complete': bool(ready) and len(ready) == len(manifest['documents']) and not manifest['input_errors'],
        'documents': [{key: item[key] for key in ('document_id', 'scenario_id', 'title', 'source_path', 'evidence_dir', 'status', 'resources',
                       'target_conditions', 'scope_notes', 'error', 'release_error') if key in item}
                      for item in manifest['documents']],
        'conflicts': [pair['documents'] for pair in pairs],
        'conflict_details': pairs,
        'feature_schedule': feature_schedule(manifest.get('scenario_plan', {}), ready, pairs),
        'batches': parallel_batches(ready),
        'input_errors': manifest['input_errors'], 'skipped_files': manifest['skipped_files'],
        'relation_review': manifest.get('relation_snapshot', {}),
    }
