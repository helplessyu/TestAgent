"""Case-owned row counts, parent validation and reference samples."""
import json
from functools import partial
import re
from adapters import get_platform
from uuid import UUID

from contracts.data_plan import sql_literal
from exceptions import IntegrationError


SAMPLE_VALUE_BYTES = 512
SAMPLE_ROW_BYTES = 2048


class ReferenceScan(dict):
    """Candidate rows keyed by (table, id), plus unresolved references for this plan only."""
    def __init__(self, created=None):
        super().__init__()
        self.positions = {}
        self.pending = {}
        self.errors = []
        self.statement = self.line = 0
        for (table, identity), row in (created or {}).items():
            self.register(table, identity, row)

    def register(self, table, identity, row):
        self[table, identity] = row
        self.positions.setdefault((table, 'id', identity), self.statement)
        for column, value in row.items():
            if column != 'id':
                self.positions.setdefault((table, column, value), self.statement)

    def finish(self):
        forward = False
        for key, (lookup, locations) in self.pending.items():
            table, column, value, readonly = key
            target = self.positions.get((table, column, value)) if not readonly else None
            if target is not None:
                locations = [place for number, place in locations if number < target]
                if locations:
                    forward = True
                    self.errors.append('、'.join(locations) + f' 前向引用第 {target} 条 INSERT 的 {table}.{column}')
            elif not lookup():
                reason = '只读引用记录不存在或未获授权' if readonly else '关联记录不是本用例创建的数据'
                self.errors.append('、'.join(place for _, place in locations) + f' → {table}.{column}：{reason}')
        if self.errors:
            if forward:
                self.errors.append('请先插入父行；若存在循环引用，仅对非测试必需且可空的反向字段使用 NULL。')
            raise ValueError('\n'.join(self.errors))


class CaseDataQueries:
    def __init__(self, environment):
        self.environment = environment

    def stats(self, run_id, *, lease_id=None):
        owner, creator = str(UUID(lease_id or run_id)), str(UUID(run_id))
        tables = json.loads(self.environment.query(
            "SELECT coalesce(json_agg(DISTINCT table_name),'[]'::json) FROM data_control.resources "
            "WHERE run_id='%s'::uuid AND creator_run_id='%s'::uuid AND NOT retired;"
            % (owner, creator)))
        if not set(tables) <= set(self.environment.table_names()):
            raise IntegrationError('Data Control', 'INVALID_REGISTERED_TABLE')
        counts = {}
        for table in sorted(tables):
            quoted = '"' + table.replace('"', '""') + '"'
            predicate = ("EXISTS (SELECT 1 FROM data_control.resources r WHERE r.run_id='%s'::uuid "
                         "AND r.creator_run_id='%s'::uuid AND r.table_name=%s AND r.row_id=t.id "
                         "AND NOT r.retired)" % (owner, creator, sql_literal(table)))
            counts[table] = json.loads(self.environment.query(
                "SELECT json_build_object('ownedRows',count(*)) "
                'FROM public.' + quoted + ' t WHERE ' + predicate + ';'))
        return {'ownedRows': sum(item['ownedRows'] for item in counts.values())}

    def validate_worker_row(self, table, row, created_rows=None, *, context=None):
        """Business parents are case-owned; explicitly shared parents require a live write guard."""
        owner = (context.lease_id or context.run_id) if context is not None else self.environment.resources.lease_run
        creator = context.run_id if context is not None else self.environment.resources.case_run or owner
        if not owner or not creator:
            raise ValueError('没有本用例归属上下文，不能核验造数关联')
        owner, creator = str(UUID(owner)), str(UUID(creator))
        standalone = not isinstance(created_rows, ReferenceScan)
        scan = ReferenceScan(created_rows) if standalone else created_rows
        get_platform(self.environment).validate_owned_insert(self.environment, table, row)
        parents = {item['column']: item for item in self.environment.foreign_keys(table)}
        for column, parent in self.environment.logical_parents(table).items():
            parents.setdefault(column, parent)
        unresolved = {r['column'] for r in (self.environment.relation_snapshot or {}).get('unresolved', [])
                      if r['table'] == table and r['required']}
        identifiers = {r['column'] for r in (self.environment.relation_snapshot or {}).get('non_foreign_keys', [])
                       if r['table'] == table}
        platform = get_platform(self.environment)
        for column, value in row.items():
            if value.upper() == 'NULL':
                continue
            location = f'第 {scan.statement} 条 INSERT 第 {scan.line} 行 ' if scan.statement else ''
            location += table + '.' + column
            parent = parents.get(column)
            if parent is None:
                if column in unresolved or column.endswith('_id') and column not in identifiers:
                    scan.errors.append(location + '：无法核验本用例关联')
                continue
            if parent['schema'] != 'public' or parent['keys'] != 1:
                scan.errors.append(location + '：不支持核验该外键')
                continue
            target, key = parent['table'], parent['key']
            readonly = target in platform.readonly_reference_tables
            if readonly or key != 'id':
                if not re.fullmatch(r"(?:'(?:[^']|'')*'|[+-]?[0-9]+(?:\.[0-9]+)?|true|false)", value, re.I):
                    scan.errors.append(location + ('：只读' if readonly else '：本用例') + '关联值必须是明确的常量')
                    continue
                if readonly:
                    if value.startswith("'"):
                        value = value[1:-1].replace("''", "'")
                    elif value.lower() in {'true', 'false'}:
                        value = value.lower()
                    elif re.fullmatch(r'[+-]?[0-9]+', value):
                        value = str(int(value))
            else:
                match = re.fullmatch(r"(?:([+]?[0-9]+)|'([0-9]+)')(?:::(?:int|int4|int8|bigint|integer|numeric))?", value)
                if match is None or int(match[1] or match[2]) <= 0:
                    scan.errors.append(location + '：本用例关联 ID 必须是明确的数字常量')
                    continue
                value = str(int(match[1] or match[2]))
            if not readonly:
                own_value = row.get(key, '').strip("'") if key == 'id' else row.get(key)
                if (target, key, value) in scan.positions or (target == table and own_value == value):
                    continue
            ref = (target, key, value, readonly)
            if ref not in scan.pending:
                scan.pending[ref] = (partial(self._parent_exists, owner, creator, *ref), [])
            scan.pending[ref][1].append((scan.statement, location))
        if standalone:
            scan.finish()

    def _parent_exists(self, owner, creator, table, key, value, readonly):
        if readonly:
            return self.environment.query('SELECT data_control.readonly_reference_exists('
                + sql_literal(table) + ',' + sql_literal(key) + ',' + sql_literal(value) + ')::text;') == 'true'
        join, predicate = '', f'r.row_id={value}'
        if key != 'id':
            target = '"' + table.replace('"', '""') + '"'
            column = '"' + key.replace('"', '""') + '"'
            join = f'JOIN public.{target} p ON p.id=r.row_id '
            predicate = f'p.{column}={value}'
        return self.environment.query("SELECT EXISTS (SELECT 1 FROM data_control.resources r " + join +
            f"WHERE r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid "
            "AND r.table_name=" + sql_literal(table) +
            f" AND {predicate} AND NOT r.retired)::text;") == 'true'

    def reference_rows(self, table, names, *, context=None):
        if not names or context is None:
            return []
        quoted_columns = ','.join('"' + name.replace('"', '""') + '"::text AS "'
                                  + name.replace('"', '""') + '"' for name in sorted(names))
        return self._owned_rows(table, quoted_columns, context=context, limit=5)

    def sample_rows(self, table, columns, *, context=None, sample_filter=None):
        if not columns or context is None:
            return []
        projection = []
        for column in columns:
            name = '"' + column['name'].replace('"', '""') + '"'
            value = 't.' + name
            if column.get('type') in {'int8', 'numeric'}:
                value += '::text'
            value = 'to_jsonb(' + value + ')'
            projection.append('CASE WHEN octet_length(' + value + f'::text)>{SAMPLE_VALUE_BYTES} '
                              "THEN '{\"__sample_omitted__\":true,\"reason\":\"value_too_large\"}'::jsonb "
                              'ELSE ' + value + ' END AS ' + name)
        return self._owned_rows(table, ','.join(projection), context=context,
                                limit=2, sample_filter=sample_filter, row_bytes=SAMPLE_ROW_BYTES)

    def _owned_rows(self, table, projection, *, context, limit, sample_filter=None, row_bytes=None):
        quoted_table = 'public."' + table.replace('"', '""') + '"'
        owner, creator = str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))
        where = (" WHERE EXISTS (SELECT 1 FROM data_control.resources r "
                 f"WHERE r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid "
                 "AND r.table_name=" + sql_literal(table) + " AND r.row_id=t.id AND NOT r.retired)")
        if sample_filter:
            column, value = sample_filter
            where += ' AND t."' + column.replace('"', '""') + '"::text = ' + sql_literal(value)
        row = 'to_jsonb(ref)'
        if row_bytes is not None:
            row = f'CASE WHEN octet_length(to_jsonb(ref)::text)>{row_bytes} '
            row += "THEN '{\"__sample_omitted__\":true,\"reason\":\"row_too_large\"}'::jsonb ELSE to_jsonb(ref) END"
        return json.loads(self.environment.query(
                "SELECT coalesce(jsonb_agg(" + row + "), '[]'::jsonb) FROM (SELECT "
                + projection + ' FROM ' + quoted_table + ' t' + where + f' ORDER BY t.id LIMIT {limit}) ref;'))

