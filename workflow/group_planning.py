"""Shared setup topology and checked per-document handoffs for preprocessing."""
from collections import defaultdict

from contracts.data_plan import sql_statements
from contracts.document_scope import resolve_ui_access, access_write_scope
from exceptions import DataPlanRejected
from workflow.scenario_planner import compatible_members, logical_conflict
from tools.logical_relations import literal
from tools.sql_policy import Tokens, parse_insert_header, parse_values_tuples
from workflow.handoff import add_row_ref, complete_owners, declarations, ownership_metadata, private_refs, shared_rows
from workflow.planning_corrections import apply_corrections


class SharingConflict(DataPlanRejected):
    def __init__(self, reason, excluded):
        super().__init__(reason)
        self.excluded = set(excluded)


class SharedWrite(ValueError):
    def __init__(self, violations):
        super().__init__('；'.join(violations.values()))
        self.members = set(violations)


def planning_units(documents, groups):
    """Emit each outer group once, including all its nested sharing decisions."""
    available = {d['document_id']: (source, d) for source, d in documents if d['status'] == 'ANALYZED'}
    roots, branches = {}, defaultdict(list)
    for group in groups:
        members = group['members']
        if all(m in available for m in members):
            root = roots.get(members[0], members[0])
            branches[root].append(group)
            for member in members:
                roots[member] = root
    for key, unit in available.items():
        if key not in roots:
            yield [unit], []
        elif roots[key] == key:
            layers = branches[key]
            yield [available[m] for m in layers[0]['members']], layers


def _retain_layers(layers, selected):
    # When pruning makes two layers identical, retain the deeper shared path.
    remaining = {}
    for layer in layers:
        members = [m for m in layer['members'] if m in selected]
        if len(members) >= 2:
            remaining[frozenset(members)] = dict(layer, members=members)
    return list(remaining.values())


def without_members(layers, failed):
    return _retain_layers(layers, set(layers[0]['members']) - failed)


def split_unit(unit, layers, limit, features=()):
    # Only commit the next slice. A later limit change still applies to the rest.
    count = (len(unit) + limit - 1) // limit
    size = (len(unit) + count - 1) // count
    if limit > 1:
        feature = {m: i for i, f in enumerate(features) for m in f['members']}
        branches = defaultdict(list)
        for i, layer in enumerate(layers[1:]):
            for member in layer['members']:
                branches[member].append(i)
        ids = [item['document_id'] for _, item in unit]
        ids.sort(key=lambda m: (branches[m] + [len(layers)], feature.get(m, -1)))

        def cost(cut):
            left, right = ids[cut - 1], ids[cut]
            depth = max((layers[i + 1]['base_scene'].count('>') for i in branches[left]
                         if i in branches[right]), default=0)
            extra_slice = len(unit) - cut > (count - 1) * limit
            return depth, extra_slice, feature.get(left) == feature.get(right), abs(size - cut), -cut

        size = min(range(2, limit + 1), key=cost)
        selected = set(ids[:size])
    else:
        selected = {unit[0][1]['document_id']}

    def part(chosen):
        pairs = [pair for pair in unit if pair[1]['document_id'] in chosen]
        return pairs, _retain_layers(layers, chosen)

    return part(selected), part(set(layers[0]['members']) - selected)


class GroupPlanning:
    def __init__(self, items, layers, platform):
        self.separate_batches = set()
        self.sql_batches = None
        self.originals = items
        self.changes = []
        self.docs = {d['document_id']: dict(d) for d in items}
        self.layers = layers
        self.metadata = {}
        self.platform = platform
        self.shared = set()
        for layer in layers:
            members = frozenset(layer['members'])
            for table in layer['base_scene'].split(' > '):
                if any(t == table and members <= owners for t, owners in self.shared):
                    continue
                self.shared.add((table, members))
                if any(t['kind'] == table and t['scope'] == 'ROW' for member in members
                       for t in self.docs[member]['target_conditions']):
                    raise ValueError('公共路径不得包含独立目标：' + table)

    @property
    def targets(self):
        return [t for d in self.docs.values() for t in d['target_conditions']]

    def rebuild(self, items, layers):
        revised = GroupPlanning(items, layers, self.platform)
        self.originals = items
        self.docs, self.layers, self.shared = revised.docs, revised.layers, revised.shared

    def split(self, member, table, reason):
        """Trim the shared branch while retaining its safe ancestors."""
        if not reason.strip() or not any(table == t and member in owners for t, owners in self.shared):
            raise ValueError('须指定成员实际共享的表及截断依据')
        branch = next(layer for layer in self.layers
                      if member in layer['members'] and table in layer['base_scene'].split(' > '))
        path = branch['base_scene'].split(' > ')
        prefix = ' > '.join(path[:path.index(table)])
        if not prefix:
            raise ValueError('无安全共享祖先，请返回 FAIL 由宿主拆组')
        layers = []
        for layer in self.layers:
            if set(layer['members']) <= set(branch['members']):
                if layer is not branch or any(prefix == p['base_scene'] and
                                              set(layer['members']) <= set(p['members']) for p in layers):
                    continue
                layer = dict(layer, base_scene=prefix)
            layers.append(layer)
        self.rebuild(self.originals, layers)
        self.changes.append(dict(document_id=member, field='base_scene', value=prefix, reason=reason.strip()))

    def reject_sharing(self, reason, excluded):
        # Keep verified restrictions for individual planning, never the unified IDs.
        for original in self.originals:
            analysis = self.docs[original['document_id']]['analysis']
            if analysis.get('initial_scene'):
                original['analysis'].update(initial_scene=analysis['initial_scene'], scene=analysis['scene'],
                    corrections=[c for c in analysis['corrections'] if c['field'] != 'dependencies'])
        raise SharingConflict(reason, excluded)

    def resolve(self, plan, catalog):
        for name in ('uiAccess', 'testData'):
            if not isinstance(plan.get(name), dict) or plan[name].keys() != self.docs.keys():
                raise ValueError(name + ' 必须按 document_id 完整覆盖本组')
        resolved = []
        for original in self.originals:
            self.docs[original['document_id']]['analysis'] = original['analysis']
        apply_corrections(list(self.docs.values()), plan, catalog, self)
        for key, doc in self.docs.items():
            scene = doc['analysis']['scene']
            if doc['analysis'].get('corrections'):
                path = scene['base_scene']
                if not scene['can_share_base'] or not path:
                    self.reject_sharing(f'文档 {key} 修正后不可共享', {key})
                if any(key in layer['members'] and not (path == layer['base_scene'] or
                       path.startswith(layer['base_scene'] + ' > ')) for layer in self.layers):
                    raise ValueError(f'文档 {key} 共享层级与修正路径不符，请先调用 split-shared')
        violations = {}
        for key, doc in self.docs.items():
            access, targets = resolve_ui_access(plan['uiAccess'][key], doc['target_conditions'], catalog=catalog)
            tables, exclusive, notes = access_write_scope({'access': access}, targets)
            if exclusive:
                violations[key] = f'文档 {key} UI 写入触发全局独占：' + '；'.join(sorted(notes))
                continue
            tables.update(t['kind'] for t in targets if t['mode'] == 'WRITE')
            path = next(layer['base_scene'] for layer in reversed(self.layers) if key in layer['members'])
            hits = [table for table in path.split(' > ') if table in tables]
            if hits:
                violations[key] = (f'文档 {key} UI 写入影响共享容器 {path}，冲突表：{"、".join(hits)}。'
                                 f'核实后用 split-shared 从 {hits[0]} 截断或返回 FAIL')
            resolved.extend(targets)
        if violations:
            raise SharedWrite(violations)
        for layer in self.layers:
            members = layer['members']

            def conflict(ids):
                return logical_conflict([self.docs[key] for key in ids], layer['base_scene'], catalog=catalog)

            reason = conflict(members)
            if reason:
                kept = compatible_members(members, conflict)
                self.reject_sharing('组内共享状态冲突：' + reason, set(members) - set(kept))
        return resolved

    def handoff_inputs(self, test_data, *, demote_shared=False):
        shared_layers = {(table, m) for table, members in self.shared for m in members}
        inputs = {}
        for member, doc in self.docs.items():
            refs = test_data[member]
            targets = doc['analysis'].get('allocation_targets', doc['target_conditions'])
            doc['target_conditions'] = targets
            keys = {t['key'] for t in targets if t['scope'] == 'ROW'}
            accounts, shared, extra = {}, {}, defaultdict(list)
            for key, ref in refs.items():
                table, identity = ref['table'], ref['id']
                if key in keys:
                    continue
                if key == 'shared_' + table:
                    if (table, member) in shared_layers:
                        shared[table] = identity
                    elif demote_shared:
                        extra[table].append(identity)
                elif key == f'{table}_{identity}':
                    extra[table].append(identity)
                elif key.startswith('account_'):
                    accounts[key.removeprefix('account_')] = identity
            inputs[member] = dict(accounts=accounts, shared=shared, extra=extra)
        return inputs

    def validate_handoff(self, plan, footprint, environment, shared_parents):
        # Frozen plans contain expanded refs. Replay the allocation and compare the entire handoff.
        inputs = self.handoff_inputs(plan['testData'])
        checked = self.validate(dict(testData=inputs), footprint, environment, shared_parents=shared_parents)
        if checked != plan['testData']:
            raise ValueError('共享组成员实例引用与造数归属不一致')

    def prune_plan(self, plan, reduced_layers, excluded):
        """Drop rows owned exclusively by evicted members so survivors skip LLM regeneration."""
        if not reduced_layers or not plan.get('setupSql') or not plan.get('teardownSql'):
            return None
        survivors = [m for m in self.docs if m not in excluded]
        if len(survivors) < 2:
            return None
        if any(c.get('document_id') in excluded and c.get('field') == 'dependencies'
               for c in plan.get('corrections', ())):
            return None
        kept_rows = {(ref['table'], str(ref['id'])) for m in survivors for ref in plan['testData'][m].values()}
        audit_cols = {col: parent for col, parent in self.platform.shared_audit_links}
        replacements = {}
        for table, identity in sorted(kept_rows):
            replacements.setdefault(table, identity)
        statements, remaining_tables, total_rows = [], set(), 0
        for raw_tokens, _ in sql_statements(plan['setupSql']):
            if raw_tokens[0] != 'insert':
                return None
            tokens = Tokens(raw_tokens)
            table, raw_table, columns, raw_columns = parse_insert_header(tokens)
            if tokens.peek() != 'values':
                return None
            try:
                tuples = parse_values_tuples(tokens, len(columns), raw=True)
            except ValueError:
                return None
            kept_tuples = []
            for exprs in tuples:
                identity = literal(dict(zip(columns, exprs)).get('id'))
                if identity is not None and (table, identity) in kept_rows:
                    for index, column in enumerate(columns):
                        parent = audit_cols.get(column)
                        if not parent:
                            continue
                        value = literal(exprs[index])
                        if value is not None and (parent, value) not in kept_rows:
                            fallback = replacements.get(parent)
                            if fallback is None:
                                return None
                            exprs[index] = f"'{fallback}'" if exprs[index].startswith("'") else fallback
                    kept_tuples.append('(' + ', '.join(exprs) + ')')
            if kept_tuples:
                remaining_tables.add(table)
                total_rows += len(kept_tuples)
                statements.append(f'INSERT INTO public.{raw_table} (' + ', '.join(raw_columns) + ') VALUES\n'
                                  + ',\n'.join(kept_tuples) + ';')
        if not statements:
            return None
        teardown = []
        for raw_tokens, sql in sql_statements(plan['teardownSql']):
            tokens = Tokens(raw_tokens)
            operation = tokens.take()
            if operation == 'delete':
                tokens.take('from')
            table = tokens.table()
            if table in remaining_tables:
                teardown.append(sql)
        pruned = dict(status='GENERATED', validation_status='NOT_RUN',
                      setupSql='\n'.join(statements), teardownSql='\n'.join(teardown),
                      expectedSetupRows=total_rows,
                      inspectedTables=list(plan.get('inspectedTables', sorted(remaining_tables))),
                      reason=plan.get('reason', ''), dataSummary=plan.get('dataSummary', ''),
                      uiAccess={m: plan['uiAccess'][m] for m in survivors},
                      testData={m: plan['testData'][m] for m in survivors})
        pruned['auxiliaryIds'] = {}
        for table, ids in plan.get('auxiliaryIds', {}).items():
            retained = [i for i in ids if (table, str(i)) in kept_rows]
            if retained:
                pruned['auxiliaryIds'][table] = retained
        corrections = [c for c in plan.get('corrections', ()) if c.get('document_id') in survivors]
        if corrections:
            pruned['corrections'] = corrections
        return pruned

    def validate(self, plan, footprint, environment, *, shared_parents=None):
        if shared_parents is None:
            shared_parents = self.platform.shared_primary_keys
        rows = {}
        for row in footprint['writes']:
            identity = literal(row['values'].get('id'))
            key = row['table'], identity
            if not identity or not identity.isdecimal() or int(identity) < 1 or row.get('count', 1) != 1 or key in rows:
                raise ValueError(f'组级造数须逐行使用明确且唯一的数字主键：{row["table"]} id={identity}。'
                                 '请批量领取主键，使用多行 VALUES 写出每条记录。')
            rows[key] = row['values']
        inputs = {m: declarations(data) for m, data in plan['testData'].items()}
        shared = shared_rows(self.shared, inputs, rows, {})
        owners, handoff = {}, {}
        for (table, members), identity in shared.items():
            if (table in self.platform.login_tables or table in self.platform.protected_tables
                    or any(table in self.docs[m]['analysis']['scene'].get('login_tables', []) for m in members)
                    or (table, identity) in owners):
                raise ValueError('共享实例与审核路径不一致，身份及私有行禁止复用')
            owners[table, identity] = members
        for member, doc in self.docs.items():
            data = handoff[member] = private_refs(doc, inputs[member], rows, self.platform, shared_parents)
            for row in {(ref['table'], ref['id']) for ref in data.values()}:
                if row not in rows or row in owners:
                    raise ValueError(f'私有行 {row} 必须由本组创建并唯一归属所属文档')
                owners[row] = {member}
        self.metadata = environment.scope_metadata({t for t, _ in rows})
        ownership = ownership_metadata(self.metadata, shared_parents)
        edges, links = defaultdict(set), []
        for row, values in rows.items():
            info = ownership[row[0]]
            for column, parent in info.get('parents', {}).items():
                value = literal(values.get(column))
                if value is None or parent in self.platform.readonly_reference_tables:
                    continue
                link = parent, value
                if info.get('parent_keys', {}).get(column, 'id') != 'id' or link not in rows:
                    raise ValueError(f'组级关联必须明确指向已分配的父行：{row[0]} id={row[1]} '
                                     f'{column}={value} → {parent}')
                links.append((row, column, link))
                edges[row].add(link)
        explicit = {row for row in owners if len(owners[row]) == 1}
        complete_owners(rows, owners, links, self.platform.shared_audit_links)
        for row, column, link in links:
            parent, value = link
            source_owners = owners[row]
            shared_audit = len(source_owners) > 1 and (column, parent) in self.platform.shared_audit_links
            parent_owners = owners[link]
            if not (source_owners <= parent_owners or shared_audit and parent_owners < source_owners):
                valid = sorted(record[1] for record, members in owners.items() if record[0] == parent
                               and (source_owners <= members or shared_audit and members < source_owners))
                raise ValueError(f'私有记录不得跨文档引用：{row[0]} id={row[1]} '
                                 f'{column}={value} → {parent}。允许引用的父行 ID：'
                                 + (', '.join(valid[:10]) if valid else '无，请创建同归属父行'))
        for layer in self.layers:
            members = set(layer['members'])
            path = [next((t, identity) for (t, ids), identity in shared.items() if t == table and members <= ids)
                    for table in layer['base_scene'].split(' > ')]
            if any(parent not in edges[child] for parent, child in zip(path, path[1:])):
                raise ValueError('共享层级缺少实际父子关联')
        for (table, identity), members in owners.items():
            for m in members:
                if (table, identity) in explicit:
                    continue
                add_row_ref(handoff[m], table, identity, shared=len(members) > 1)
        for member, doc in self.docs.items():
            data = handoff[member]
            logins = set(doc['analysis']['scene'].get('login_tables', []))
            assigned = {(ref['table'], ref['id']) for ref in data.values()}
            self.platform.validate_group_identity(assigned, rows)
            if logins and not any(table in logins for table, _ in assigned):
                raise ValueError('文档缺少独立登录身份')
        return handoff
