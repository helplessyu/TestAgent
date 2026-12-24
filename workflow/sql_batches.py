"""Bound model output without changing the group's execution or ownership boundary."""
import json
import re
from uuid import uuid4
from schemas import PreparedData

from contracts.data_plan import sql_statements, sql_signatures
from workflow.handoff import declarations, shared_rows
from tools.logical_relations import literal
from exceptions import IntegrationError, PlanningOutputError


MAX_ROWS = 20


def partition(weights):
    """First-fit decreasing, keeping whole documents and their original display order."""
    bins, sizes = [], []
    for member in sorted(weights, key=weights.get, reverse=True):
        size = weights[member]
        index = next((i for i, used in enumerate(sizes) if used + size <= MAX_ROWS), len(bins))
        if index == len(bins):
            bins.append(set())
            sizes.append(0)
        bins[index].add(member)
        sizes[index] += size
    order = {m: i for i, m in enumerate(weights)}
    return sorted((tuple(sorted(b, key=order.get)) for b in bins), key=lambda b: order[b[0]])


def merge(parts):
    # A DELETE covers the whole creator/table. Keep the earliest creating batch's
    # cleanup position so shared parents outlive later batches' private rows.
    teardown = ''
    if all((p.get('teardownSql') or '').strip() for p in parts):
        updates, deletes = {}, {}
        for plan in reversed(parts):
            for tokens, sql in sql_statements(plan['teardownSql']):
                statements = updates if tokens[0] == 'update' else deletes
                statements.pop(tokens, None)
                statements[tokens] = sql
        teardown = '\n'.join([*updates.values(), *deletes.values()])
    result = dict(status='GENERATED', validation_status='NOT_RUN',
                  setupSql='\n;\n'.join(p['setupSql'] for p in parts),
                  teardownSql=teardown,
                  expectedSetupRows=sum(p['expectedSetupRows'] for p in parts),
                  inspectedTables=sorted({t for p in parts for t in p['inspectedTables']}),
                  corrections=[c for p in parts for c in p.get('corrections', [])],
                  sql_batches=[list(p['testData']) for p in parts])
    for name in ('reason', 'dataSummary'):
        result[name] = '\n'.join(p.get(name, '') for p in parts)
    for name in ('testData', 'uiAccess'):
        result[name] = {m: v for p in parts for m, v in p[name].items()}
    return result


BATCH_FAILURES = {'BROWSER_DISABLED_BY_USER', 'PROCESS_FAILED', 'DOOM_LOOP', 'INCOMPLETE_OUTPUT', 'OUTPUT_TRUNCATED',
                  'PLANNING_STEPS_EXHAUSTED', 'PLANNING_TIMEOUT',
                  'NETWORK_ERROR', 'HTTP_502', 'HTTP_503', 'HTTP_504'}


class SQLBatches:
    def __init__(self, group, separate=()):
        self.group = group
        weights = {m: sum(t['scope'] == 'ROW' for t in doc['target_conditions'])
                   for m, doc in group.docs.items() if m not in separate}
        self.units = partition(weights)
        if separate:
            order = {m: i for i, m in enumerate(group.docs)}
            self.units.extend((m,) for m in group.docs if m in separate)
            self.units.sort(key=lambda unit: order[unit[0]])
        self.parts = {}
        self.writes = {}
        self.cached = {}
        self.shared = {}
        self.current = ()

    def resume(self, previous, allocator, issued):
        # Retry the same units when possible. Recheck shared IDs in execution order.
        units = []
        for members in previous.units:
            remaining = tuple(m for m in members if m in self.group.docs)
            if not remaining:
                continue
            if len(remaining) > 1 and self.group.separate_batches.intersection(remaining):
                units.extend((m,) for m in remaining)
                continue
            units.append(remaining)
            if members != remaining:
                continue
            if members in previous.parts:
                plan, writes = previous.parts[members], previous.writes[members]
            elif members in previous.cached:
                plan, writes = previous.cached[members]
            else:
                continue
            if plan.get('corrections'):
                continue
            self.cached[members] = plan, writes
            for row in writes:
                table = row['table']
                identity = literal(row['values'].get('id'))
                if identity in issued.get(table, ()):
                    allocator.issued.setdefault(table, []).append(identity)
        self.units = units

    def reject(self, reason, preflight):
        # Errors raised before merge already identify the active batch.
        if self.current:
            return set(self.current)
        if not self.parts:
            members, = self.units
            named = [m for m in members if f'文档 {m} ' in reason]
            self.current = tuple(named) if len(named) == 1 else members
            return set(members)
        numbers = {int(n) for n in re.findall(r'第 (\d+) 条 INSERT 第', reason)}
        table = (preflight or {}).get('table')
        column = (preflight or {}).get('column')
        mentioned = set(re.findall(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', reason))
        def matches(row):
            if row['table'] != table:
                return False
            if not column:
                return True
            if preflight.get('sqlstate') == '23502':
                value = row['values'].get(column, 'null').split('::', 1)[0].lower()
                return value in ('null', 'default')
            return column in row['values']

        affected = set()
        offset = 0
        for members in self.units:
            plan = self.parts[members]
            end = offset + len(sql_signatures(plan['setupSql']))
            if (any(offset < n <= end for n in numbers)
                    or any(matches(r) for r in self.writes[members])
                    or mentioned.intersection(members)):
                affected.add(members)
            offset = end
        if len(affected) == 1:
            self.current, = affected
        if affected:
            self.cached = {m: (p, self.writes[m]) for m, p in self.parts.items()
                           if m not in affected and not p.get('corrections')}
        self.parts, self.writes, self.shared = {}, {}, {}
        return {m for unit in affected or self.units for m in unit}

    def _scope(self, members):
        return [(table, owners) for table, owners in sorted(self.group.shared, key=lambda entry: entry[0])
                if owners.intersection(members)]

    def _hint(self, members):
        scope = [{'table': table, 'members': [m for m in members if m in owners],
                  'reuse_id': self.shared.get((table, owners))}
                 for table, owners in self._scope(members)]
        return '\n【SQL 规划批次】' + json.dumps(scope, ensure_ascii=False)

    def _accept(self, members, plan, writes):
        for field in ('testData', 'uiAccess'):
            if not isinstance(plan.get(field), dict) or plan[field].keys() != set(members):
                raise PlanningOutputError('INVALID_DATA_PLAN', field + ' 须精确覆盖本批文档')
        created = {(row['table'], literal(row['values'].get('id'))) for row in writes}
        for member in members:
            for target in self.group.docs[member]['target_conditions']:
                if (target['scope'] == 'ROW' and not target.get('binding')
                        and (target['kind'], target['row_id']) not in created):
                    raise ValueError(f"文档 {member} 目标 {target['key']} 必须在本批新建 "
                                     f"{target['kind']}.id={target['row_id']}")
        data = {m: declarations(raw) for m, raw in plan['testData'].items()}
        assigned = shared_rows(self._scope(members), data, created, self.shared)
        for (table, owners), identity in assigned.items():
            first = next(m for m in members if m in owners)
            data[first].setdefault('shared', {})[table] = identity
        self.shared.update(assigned)
        self.parts[members] = plan
        self.writes[members] = writes

    def generate(self, generate, validate):
        prepared = None
        index = 0
        while index < len(self.units):
            members = self.units[index]
            if members in self.parts:
                index += 1
                continue
            if members in self.cached:
                try:
                    self._accept(members, *self.cached.pop(members))
                except (ValueError, PlanningOutputError):
                    pass  # A changed parent invalidates this batch. Generate it with the new IDs.
                else:
                    index += 1
                    continue
            self.current = members
            try:
                prepared, plan = generate(members, self._hint(members) if len(self.units) > 1 else '')
            except IntegrationError as error:
                if (len(members) == 1 or error.service != 'OpenCode'
                        or error.code not in BATCH_FAILURES):
                    raise
                self.units[index:index+1] = [(m,) for m in members]
                continue
            if plan['status'] == 'FAIL':
                failed = plan.get('failed_document_id')
                if failed not in members:
                    failed = members[0] if len(members) == 1 else None
                return prepared, dict(plan, failed_batch=list(members), failed_document_id=failed)
            if len(self.units) == 1:
                self.current = ()
                return prepared, plan
            try:
                self._accept(members, plan, validate(plan)['sql_footprint']['writes'])
            except ValueError as error:
                raise PlanningOutputError('INVALID_DATA_PLAN', str(error)) from None
            index += 1
        self.current = ()
        if prepared is None:
            # Removing the last failing member can leave a fully cached group.
            prepared = PreparedData(str(uuid4()))
        return prepared, merge([self.parts[m] for m in self.units])
