"""Host-issued auxiliary primary keys for one document in a preprocessing batch."""
import re
from threading import Lock
from uuid import UUID

from adapters import get_platform
from contracts.document_scope import check_case_targets, model_targets
from tools.logical_relations import literal
from workflow.resource_analysis import allocate_targets


MAX_IDS_PER_TABLE = 1000


def check_counts(counts):
    if not isinstance(counts, dict) or not counts:
        raise ValueError('allocate-ids 需要非空的表名到数量的 JSON 对象')
    for table, count in counts.items():
        if type(count) is not int or not 1 <= count <= MAX_IDS_PER_TABLE:
            raise ValueError(f'{table} 辅助领号数量须为 1 至 {MAX_IDS_PER_TABLE} 的整数')


def shared_primary_keys(environment, catalog):
    candidates = {table: set() for table in catalog}
    for table, info in catalog.items():
        for fk in info.get('foreign_keys', []):
            if fk['columns'] == ['id'] and fk['keys'] == ['id'] and fk['schema'] == 'public':
                candidates[table].add(fk['table'])
    snapshot = getattr(environment, 'relation_snapshot', None)
    for relation in snapshot.get('relations', []) if isinstance(snapshot, dict) else []:
        if (relation.get('enabled') is True and relation['table'] in candidates
                and relation['column'] == 'id' and relation['target_column'] == 'id'):
            candidates[relation['table']].add(relation['target_table'])
    for child, parent in get_platform(environment).shared_primary_keys.items():
        if child in candidates:
            candidates[child].add(parent)
    result = {}
    for child, parents in candidates.items():
        info = catalog[child]
        if info.get('primary_key') != ['id'] or info.get('id_type') not in {'int2', 'int4', 'int8'}:
            continue
        verified = {p for p in parents if p in catalog and p != child
                    and catalog[p].get('primary_key') == ['id']
                    and catalog[p].get('id_type') == info['id_type']}
        if len(verified) > 1:
            raise ValueError('共享主键父表存在歧义：' + child)
        if verified:
            result[child] = verified.pop()
    for child in result:
        path, table = set(), child
        while table in result:
            if table in path:
                raise ValueError('共享主键关系存在循环：' + child)
            path.add(table)
            table = result[table]
    return result


class PlanningIDs:
    def __init__(self, environment, document_id, catalog, reserved, targets, *, group=None, document=None):
        self.environment, self.catalog, self.reserved = environment, catalog, reserved
        self.seed = UUID(document_id).int
        self.group, self.document = group, document
        self.revised = False
        self.issued, self.capabilities, self.cursors = {}, {}, {}
        self.shared_parents = shared_primary_keys(environment, catalog)
        self.shared_used = {}
        self.lock = Lock()
        self._set_targets(targets)

    def current_targets(self):
        docs = self.group.docs if self.group else {self.document['document_id']: self.document}
        return {'layers': self.group.layers if self.group else [], 'implicitParents': self.implicit_parents,
                'targets': {m: {t['key']: t['row_id'] for t in d['target_conditions'] if t['scope'] == 'ROW'}
                            for m, d in docs.items()}}

    def split_shared(self, member, table, reason):
        with self.lock:
            self.group.split(member, table, reason)
            self._set_targets(self.group.targets)
            return self.current_targets()

    def revise_targets(self, member, value, reason):
        with self.lock:
            docs = self.group.originals if self.group else [self.document]
            doc = next((d for d in docs if d and d['document_id'] == member), None)
            if doc is None or not isinstance(value, list) or not reason.strip():
                raise ValueError('目标修正须指定本次文档、完整目标数组和 reason')
            targets = model_targets(value, doc['case_ids'], self.catalog)
            analysis = doc['analysis']
            previous = analysis['resource_intent']

            check_case_targets(targets, doc['case_ids'], analysis.get('no_row_case_ids', []))
            original = {t['key']: t for t in previous}
            if not targets and any(t.get('case_ids') for t in previous):
                raise ValueError('修正不得清空用例目标')
            for t in targets:
                old = original.get(t['key'], {})
                if old.get('case_ids') and t.get('case_ids') != old['case_ids']:
                    raise ValueError('已有目标不得更换所属用例')
                if len(t.get('case_ids', [])) > 1 and t['evidence'] != old.get('evidence'):
                    raise ValueError('修正不得合并独立用例目标')

            def bindings(rows):
                return {(t['key'], t['kind'], t['row_id'], tuple(t.get('case_ids', []))) for t in rows if t['binding']}

            if bindings(targets) != bindings(previous):
                raise ValueError('不得更改原文明示绑定，请保留原编号、表和 ID')
            if previous == targets:
                return self.current_targets()
            record = dict(field='resource_intent', previous=previous, value=targets, reason=reason.strip())
            updated = dict(analysis, resource_intent=targets,
                           initial_resource_intent=analysis.get('initial_resource_intent', previous),
                           corrections=[*analysis.get('corrections', []), record])
            reserved = self.reserved.copy()
            allocated = allocate_targets(member, updated, reserved=reserved, occupied=self.environment.target_occupied,
                                         shared_parents=self.shared_parents)
            if self.group:
                revised = [dict(d, analysis=updated, target_conditions=allocated) if d is doc else d for d in docs]
                self.group.rebuild(revised, self.group.layers)
                doc.update(analysis=updated, target_conditions=allocated)
                self.group.originals = docs
                allocated = self.group.targets
            else:
                doc.update(analysis=updated, target_conditions=allocated)
            self.reserved.update(reserved)
            self._set_targets(allocated)
            self.revised = True
            return self.current_targets()

    def _set_targets(self, targets):
        self.targets = {(t['kind'], t['row_id']) for t in targets if t['scope'] == 'ROW'}
        implicit = {}
        for table, identity in tuple(self.targets):
            while table in self.shared_parents:
                table = self.shared_parents[table]
                if (table, identity) not in self.targets:
                    implicit.setdefault(table, set()).add(identity)
                    self.targets.add((table, identity))
        self.implicit_parents = {table: sorted(ids) for table, ids in sorted(implicit.items())}

    def capability(self, table):
        if not isinstance(table, str) or not re.fullmatch('[a-z_][a-z_0-9]*', table) or table not in self.catalog:
            raise ValueError('辅助 ID 只能用于真实 public 表')
        if table not in self.capabilities:
            info = self.catalog[table]
            bits = {'int2': 16, 'int4': 32, 'int8': 64}.get(info.get('id_type'))
            supported = info.get('primary_key') == ['id'] and bits is not None
            reason = '需要单列整数主键 id'
            if supported:
                columns = self.environment.table_structure(table)['columns']
                column = next((c for c in columns if c['name'] == 'id'), None)
                supported = bool(column) and column.get('generated', 'NEVER') == 'NEVER' and (
                    column.get('identity', 'NO') == 'NO' or column.get('identity_generation') == 'BY DEFAULT')
                reason = '主键不允许或尚未确认允许显式赋值'
            self.capabilities[table] = (2 ** (bits - 1) - 1 if supported else None, reason)
        return self.capabilities[table]

    def allocate(self, table, count):
        return self.allocate_many({table: count})[table]

    def allocate_many(self, counts):
        check_counts(counts)
        with self.lock:
            results, limits = {}, {}
            for table in counts:
                maximum, reason = self.capability(table)
                if table in self.shared_parents:
                    results[table] = dict(supported=False, ids=[], reuse_parent=self.shared_parents[table],
                                          reason='共享主键子表必须沿用本候选新建父记录的 ID，不独立领号或使用默认 ID')
                elif maximum is None:
                    results[table] = dict(supported=False, ids=[], reason=reason)
                else:
                    limits[table] = maximum
            if sum(map(len, self.issued.values())) + sum(counts[t] for t in limits) > 5000:
                raise ValueError('单次规划辅助领号总数不能超过 5000')

            # Publish only after every table has passed its occupancy checks.
            pending, cursors = set(), {}
            for table, maximum in limits.items():
                ids, cursors[table] = self._choose(table, counts[table], maximum, pending)
                pending.update(ids)
                results[table] = dict(supported=True, table=table, ids=ids)
            self.reserved.update(pending)
            self.cursors.update(cursors)
            for table in limits:
                self.issued.setdefault(table, []).extend(results[table]['ids'])
            return results

    def _choose(self, table, count, maximum, pending):
        candidate = self.cursors.get(table, (self.seed & maximum) or 1)
        chosen, scanned = [], 0
        # Keep each occupied_ids query within the database adapter’s 200-ID limit.
        while len(chosen) < count:
            batch = []
            while len(batch) < min(200, count - len(chosen)) and scanned < min(maximum, 10000):
                value = str(candidate)
                candidate = candidate % maximum + 1
                scanned += 1
                if value not in self.reserved and value not in pending:
                    batch.append(value)
            if not batch:
                raise ValueError('未能在有界查找范围内确认足够空闲 ID')
            occupied = self.environment.occupied_ids(table, batch)
            if not isinstance(occupied, set) or not occupied <= set(batch):
                raise ValueError('无法确认辅助 ID 是否占用')
            chosen.extend(value for value in batch if value not in occupied)
        return chosen, candidate

    def validate(self, footprint):
        created, shared_used = set(), {}
        for row in footprint['writes']:
            if row.get('count', 1) != 1:
                continue  # generate_series retains the existing scope rules.
            table, identity = row['table'], literal(row['values'].get('id'))
            authorized = (table, identity) in self.targets or identity in self.issued.get(table, [])
            if table in self.shared_parents:
                parent = self.shared_parents[table]
                maximum, _ = self.capability(table)
                if (identity is None or not re.fullmatch('[1-9][0-9]*', identity) or maximum is None
                        or int(identity) > maximum or (parent, identity) not in created):
                    raise ValueError('共享主键必须沿用本候选已先创建且经宿主确认的父记录 ID：' + table + ' → ' + parent)
                occupied = self.environment.occupied_ids(table, [identity])
                if not isinstance(occupied, set) or not occupied <= {identity} or occupied:
                    raise ValueError('共享主键子记录已存在或无法确认空闲：' + table + ':' + identity)
                shared_used.setdefault(table, set()).add(identity)
                authorized = True
            elif not authorized:
                maximum, _ = self.capability(table)
                if maximum is not None:
                    raise ValueError('普通辅助 INSERT 必须使用本表宿主领号：allocate-ids {"' + table
                                     + '":1} --json；不得省略、派生或挪用其他表的 ID')
            if authorized and identity is not None:
                created.add((table, identity))
        self.shared_used = shared_used

    def snapshot(self):
        return {table: list(ids) for table, ids in sorted(self.issued.items())}

    def shared_snapshot(self):
        return {table: {'parent': self.shared_parents[table], 'ids': sorted(ids)}
                for table, ids in sorted(self.shared_used.items())}
