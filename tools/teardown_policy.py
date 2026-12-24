"""Restricted DELETE and nullable-FK cycle breaking within a registered creator."""
from collections import defaultdict
import re

from contracts.data_plan import sql_signatures
from tools.sql_policy import Tokens, parse_insert_header, parse_values_tuples


OWNERSHIP_FILTER = ("id IN (SELECT row_id FROM data_control.resources "
                    "WHERE run_id=current_setting('data_control.cleaning_run')::uuid "
                    "AND creator_run_id=current_setting('data_control.cleaning_creator')::uuid "
                    "AND table_name='<表名>' AND details->>'origin'='setup' AND NOT retired)")


def ownership_filter(table):
    if not re.fullmatch(r'[a-z_][a-z_0-9]*', table):
        raise ValueError('清理表名不受支持')
    return OWNERSHIP_FILTER.replace('<表名>', table)


def _setup_tables_and_columns(setup_sql):
    order, written_cols, backfills = [], defaultdict(set), []
    for statement in sql_signatures(setup_sql):
        tokens = Tokens(statement)
        if statement[0] == 'update':
            tokens.take('update')
            table = tokens.table()
            tokens.take('set')
            column = tokens.identifier()
            backfills.append((table, column))
            written_cols[table].add(column)
        elif statement[0] == 'insert':
            table, _, columns, _ = parse_insert_header(tokens)
            if tokens.peek() == 'select':
                written_cols[table].update(columns)
            elif tokens.peek() == 'values':
                for values in parse_values_tuples(tokens):
                    written_cols[table].update(col for col, val in zip(columns, values) if val.lower() != 'null')
        else:
            continue
        if table not in order:
            order.append(table)
    return order, written_cols, backfills


def _foreign_key_edges(tables, environment, catalog):
    edges = []
    table_set = set(tables)
    for table in tables:
        info = catalog.get(table) if isinstance(catalog, dict) else None
        if isinstance(info, dict) and isinstance(info.get('foreign_keys'), list):
            for fk in info['foreign_keys']:
                parent = fk.get('table')
                cols = fk.get('columns') or ()
                if fk.get('schema', 'public') == 'public' and parent in table_set and parent != table and cols:
                    edges.append((table, cols[0] if len(cols) == 1 else None, parent))
            continue
        if environment is not None and hasattr(environment, 'foreign_keys'):
            fks = environment.foreign_keys(table)
            if isinstance(fks, list):
                for fk in fks:
                    if isinstance(fk, dict):
                        parent = fk.get('table')
                        if parent in table_set and parent != table:
                            edges.append((table, fk.get('column'), parent))
    return edges


def build_teardown_sql(setup_sql, environment=None, *, catalog=None, column_validator=None, protected_tables=()):
    """Derive FK-reverse DELETE statements (and nullable-FK cycle breaks) from setupSql."""
    if not isinstance(setup_sql, str) or not setup_sql.strip():
        return ''
    if column_validator is None and environment is not None and hasattr(environment, 'nullable_foreign_key'):
        column_validator = environment.nullable_foreign_key
    order, written_cols, backfills = _setup_tables_and_columns(setup_sql)
    tables = [t for t in order if t not in protected_tables]
    if not tables:
        return ''
    rank = {t: i for i, t in enumerate(reversed(tables))}
    edges = _foreign_key_edges(tables, environment, catalog)
    updates, cleared = [], set()
    for table, col in backfills:
        if table in rank and (table, col) not in cleared and column_validator and column_validator(table, col) is True:
            cleared.add((table, col))
            updates.append(f'UPDATE public.{table} SET {col} = NULL WHERE {ownership_filter(table)};')
    active = [e for e in edges if (e[0], e[1]) not in cleared]

    def topo_sort(current_edges):
        indegree = {t: 0 for t in tables}
        after = defaultdict(list)
        seen_pairs = set()
        for child, _, parent in current_edges:
            if (child, parent) not in seen_pairs:
                seen_pairs.add((child, parent))
                after[child].append(parent)
                indegree[parent] += 1
        ready = sorted([t for t, deg in indegree.items() if deg == 0], key=rank.get)
        result = []
        while ready:
            node = ready.pop(0)
            result.append(node)
            for nxt in after[node]:
                indegree[nxt] -= 1
                if indegree[nxt] == 0:
                    ready.append(nxt)
                    ready.sort(key=rank.get)
        return result

    ordered = topo_sort(active)
    while len(ordered) < len(tables):
        remaining = set(tables) - set(ordered)
        cycle_edges = [e for e in active if e[0] in remaining and e[2] in remaining]
        # Drop nullable FK edges that setupSql never populated with a non-NULL value first.
        unused = next((e for e in cycle_edges if e[1] and e[1] not in written_cols[e[0]]
                       and column_validator and column_validator(e[0], e[1]) is True), None)
        if unused is not None:
            active.remove(unused)
            ordered = topo_sort(active)
            continue
        breakable = next((e for e in cycle_edges if e[1]
                          and column_validator and column_validator(e[0], e[1]) is True), None)
        if breakable is None:
            raise ValueError('无法自动推导清理顺序（存在不可空循环外键），请显式提供 teardownSql')
        table, col, _ = breakable
        if (table, col) not in cleared:
            cleared.add((table, col))
            updates.append(f'UPDATE public.{table} SET {col} = NULL WHERE {ownership_filter(table)};')
        active = [e for e in active if not (e[0] == table and e[1] == col)]
        ordered = topo_sort(active)
    deletes = [f'DELETE FROM public.{table} WHERE {ownership_filter(table)};' for table in ordered]
    return '\n'.join(updates + deletes)


def validate_teardown_sql(sql, available_tables, *, column_validator=None, protected_tables=()):
    statements = sql_signatures(sql)
    if not statements:
        raise ValueError('teardownSql 必须包含 DELETE')
    tables, deleted = set(), set()
    for statement in statements:
        tokens = Tokens(statement)
        operation = tokens.take()
        if operation == 'delete':
            tokens.take('from')
        elif operation != 'update':
            raise ValueError('teardownSql 仅允许 DELETE 和可空外键置 NULL')
        table = tokens.table()
        if table not in available_tables or table in protected_tables:
            raise ValueError('清理目标表未核实或不是允许的业务表：' + table)
        if operation == 'update':
            tokens.take('set')
            column = tokens.identifier()
            tokens.take('=')
            tokens.take('null')
            if column_validator is None or column_validator(table, column) is not True:
                raise ValueError('清理解环只能将已核实的可空物理外键置 NULL')
        tokens.take('where')
        expected = sql_signatures(ownership_filter(table))[0]
        if tuple(tokens.values[tokens.pos:]) != expected:
            raise ValueError('清理必须按当前运行、创建身份及表名登记的主键限定范围')
        tables.add(table)
        if operation == 'delete':
            deleted.add(table)
    return {'tables': sorted(tables), 'delete_tables': sorted(deleted)}
