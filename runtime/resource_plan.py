"""Compile already validated equality filters for case-owned reference queries."""
from contracts.data_plan import sql_literal


def equality_predicate(where, alias=''):
    prefix = alias + '.' if alias else ''
    return ' AND '.join('%s"%s" = %s' % (prefix, column.replace('"', '""'), sql_literal(value))
                        for column, value in where.items())


def range_predicate(filters, alias=''):
    if not filters or not all(filters):
        return ''
    return ' OR '.join('(' + equality_predicate(where, alias) + ')' for where in filters)
