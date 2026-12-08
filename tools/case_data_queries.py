"""Case-owned row counts, parent validation and reference samples."""
import json
import re
from uuid import UUID

from contracts.data_plan import sql_literal
from exceptions import IntegrationError
from runtime.resource_plan import range_predicate


SAMPLE_VALUE_BYTES = 512
SAMPLE_ROW_BYTES = 2048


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
        """Every supplied business parent must be owned by this case."""
        owner = (context.lease_id or context.run_id) if context is not None else self.environment.resources.lease_run
        creator = context.run_id if context is not None else self.environment.resources.case_run or owner
        if not owner or not creator:
            raise ValueError('没有本用例归属上下文，不能核验造数关联')
        owner, creator = str(UUID(owner)), str(UUID(creator))
        created_rows = created_rows or {}
        worker = self.environment.ensure().get('worker')
        if table == 'user_account' and worker and row.get('id', '').strip("'") == worker['user_id']:
            raise ValueError('默认用例账号已经存在，不能作为新增用户再次插入')
        parents = {item['column']: item for item in self.environment.foreign_keys(table)}
        # Existing application conventions without physical FK constraints.
        for column in ('created_by_id', 'updated_by_id', 'deleted_by_id'):
            if column in row and column not in parents:
                parents[column] = {'column': column, 'table': 'user_account',
                                   'schema': 'public', 'key': 'id', 'keys': 1}
        if table == 'user_prefs':
            parents['id'] = {'column': 'id', 'table': 'user_account',
                             'schema': 'public', 'key': 'id', 'keys': 1}
        named = self.environment.named_parents(table)
        for column, value in row.items():
            if value.upper() == 'NULL':
                continue
            parent = parents.get(column)
            inferred = parent is None and column in named
            if inferred:
                candidates = named[column]
                if len(candidates) != 1:
                    raise ValueError('存在多个候选关联：' + table + '.' + column)
                parent = candidates[0]
            if parent is None:
                if column.endswith('_id'):
                    raise ValueError('无法核验本用例关联：' + table + '.' + column)
                continue
            if parent['schema'] != 'public' or parent['keys'] != 1 or (parent['key'] != 'id' and not inferred):
                raise ValueError('不支持核验该外键：' + table + '.' + column)
            if parent['key'] != 'id':
                # Only literal values can identify a parent without executing model expressions.
                if not re.fullmatch(r"(?:'(?:[^']|'')*'|[+-]?[0-9]+(?:\.[0-9]+)?|true|false)", value, re.I):
                    raise ValueError('本用例关联值必须是明确的常量')
                if any(target == parent['table'] and fields.get(parent['key']) == value
                       for (target, _), fields in created_rows.items()):
                    continue
                target = '"' + parent['table'].replace('"', '""') + '"'
                key = '"' + parent['key'].replace('"', '""') + '"'
                valid = self.environment.query("SELECT EXISTS (SELECT 1 FROM data_control.resources r "
                    f"JOIN public.{target} p ON p.id=r.row_id "
                    f"WHERE r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid "
                    "AND r.table_name=" + sql_literal(parent['table']) +
                    f" AND NOT r.retired AND p.{key}={value})::text;")
                if valid != 'true':
                    raise ValueError('关联记录不是本用例创建的数据：' + table + '.' + column)
                continue
            match = re.fullmatch(r"(?:([+]?[0-9]+)|'([0-9]+)')(?:::(?:int|int4|int8|bigint|integer|numeric))?", value)
            if match is None or int(match[1] or match[2]) <= 0:
                raise ValueError('本用例关联 ID 必须是明确的数字常量')
            parent_id = str(int(match[1] or match[2]))
            if parent['table'] == table and row.get('id', '').strip("'") == parent_id:
                continue
            if (parent['table'], parent_id) in created_rows:
                continue
            valid = self.environment.query("SELECT EXISTS (SELECT 1 FROM data_control.resources r "
                f"WHERE r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid "
                "AND r.table_name=" + sql_literal(parent['table']) +
                f" AND r.row_id={parent_id} AND NOT r.retired)::text;")
            if valid != 'true':
                raise ValueError('关联记录不是本用例创建的数据：' + table + '.' + column)

    def reference_rows(self, table, names, *, filters=None, context=None):
        if not names or context is None:
            return []
        quoted_columns = ','.join('"' + name.replace('"', '""') + '"::text AS "'
                                  + name.replace('"', '""') + '"' for name in sorted(names))
        return self._owned_rows(table, quoted_columns, filters=filters, context=context, limit=5)

    def sample_rows(self, table, columns, *, filters=None, context=None, sample_filter=None):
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
        return self._owned_rows(table, ','.join(projection), filters=filters, context=context,
                                limit=2, sample_filter=sample_filter, row_bytes=SAMPLE_ROW_BYTES)

    def _owned_rows(self, table, projection, *, filters, context, limit, sample_filter=None, row_bytes=None):
        quoted_table = 'public."' + table.replace('"', '""') + '"'
        predicate = range_predicate(filters, 't')
        owner, creator = str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))
        where = (" WHERE EXISTS (SELECT 1 FROM data_control.resources r "
                 f"WHERE r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid "
                 "AND r.table_name=" + sql_literal(table) + " AND r.row_id=t.id AND NOT r.retired)")
        if predicate:
            where += ' AND (' + predicate + ')' 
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

