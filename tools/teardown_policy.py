"""Restricted DELETE and nullable-FK cycle breaking within a registered creator."""
import re

from contracts.data_plan import sql_signatures
from tools.sql_policy import Tokens


OWNERSHIP_FILTER = ("id IN (SELECT row_id FROM data_control.resources "
                    "WHERE run_id=current_setting('data_control.cleaning_run')::uuid "
                    "AND creator_run_id=current_setting('data_control.cleaning_creator')::uuid "
                    "AND table_name='<表名>' AND details->>'origin'='setup' AND NOT retired)")


def ownership_filter(table):
    if not re.fullmatch(r'[a-z_][a-z_0-9]*', table):
        raise ValueError('清理表名不受支持')
    return OWNERSHIP_FILTER.replace('<表名>', table)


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
