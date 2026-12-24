"""受控 INSERT 与配套 teardown 校验；归属由 Data Control 保护。"""
import re
from uuid import UUID
from contracts.data_plan import sql_signatures
from adapters import load_platform
from tools.case_data_queries import ReferenceScan


class Tokens:
    def __init__(self, values):
        self.values, self.pos = list(values), 0

    def peek(self):
        return self.values[self.pos] if self.pos < len(self.values) else None

    def take(self, expected=None):
        value = self.peek()
        if value is None or (expected is not None and value != expected):
            raise ValueError('SQL 不符合受支持的 INSERT 语法')
        self.pos += 1
        return value

    def identifier(self):
        value = self.take()
        if re.fullmatch(r'[a-z_][a-z_0-9]*', value):
            return value
        if re.fullmatch(r'"(?:""|[^"\x00])+"', value):
            return value[1:-1].replace('""', '"')
        raise ValueError('非法 SQL 标识符')

    def table(self):
        self.take('public')
        self.take('.')
        return self.identifier()

    def done(self):
        if self.peek() is not None:
            raise ValueError('SQL 含未支持的后缀、子查询或表达式')


def _value(tokens):
    parts = []
    if tokens.peek() in {'-', '+'}:
        parts.append(tokens.take())
    value = tokens.take()
    parts.append(value)
    if re.fullmatch(r'\d+', value) and tokens.peek() == '.':
        parts += [tokens.take(), tokens.take()]
        if not re.fullmatch(r'\d+', parts[-1]):
            raise ValueError('数字常量无效')
    elif value in {'now', 'gen_random_uuid'}:
        tokens.take('(')
        tokens.take(')')
    elif value not in {'null', 'true', 'false', 'default', 'current_timestamp', 'current_date'} and not (
            re.fullmatch(r'\d+', value) or (value.startswith("'") and value.endswith("'") and '\\' not in value)
            or re.fullmatch(r"[eE]'(?:\\.|''|[^'\\])*'", value)):
        raise ValueError('VALUES 仅接受常量、now()、gen_random_uuid() 和安全类型转换')
    if tokens.peek() == ':':
        tokens.take(':')
        tokens.take(':')
        if tokens.identifier() not in {'text', 'varchar', 'uuid', 'json', 'jsonb', 'timestamp', 'timestamptz',
                                       'date', 'int', 'int4', 'int8', 'bigint', 'integer', 'numeric', 'boolean'}:
            raise ValueError('未支持的类型转换')
    return ''.join(parts)


def _integer(value, bits=None):
    value = int(value)
    bits = bits or (32 if -(2**31) <= value < 2**31 else 64)
    if not -(2**(bits - 1)) <= value < 2**(bits - 1):
        raise ValueError('序列表达式的整数常量、中间结果或最终结果溢出')
    return value, bits


def _series_value(values, count):
    expression = ''.join(values)
    arithmetic = re.fullmatch(r'(?:(?P<base>[+-]?[0-9]+)\+)?i(?P<cast>::bigint)?(?:\*(?P<step>[+-]?[0-9]+))?', expression)
    if arithmetic:
        endpoints = []
        for index in (1, count):
            value, bits = index, 64 if arithmetic['cast'] else 32
            if arithmetic['step'] is not None:
                step, step_bits = _integer(arithmetic['step'])
                value, bits = _integer(value * step, max(bits, step_bits))
            if arithmetic['base'] is not None:
                base, base_bits = _integer(arithmetic['base'])
                value, bits = _integer(base + value, max(bits, base_bits))
            endpoints.append(value)
        return '__series_value__', endpoints
    string = r"'(?:''|[^'\\])*'"
    if expression == 'i::text' or re.fullmatch(string + r'\|\|i(?:::text)?(?:\|\|' + string + r')?', expression):
        return '__series_value__', None
    literal = Tokens(values)
    value = _value(literal)
    literal.done()
    if values and values[0] == 'default':
        raise ValueError('SELECT 中不能使用 DEFAULT；可省略对应列')
    return value, None


def _series_row(tokens, columns, table, platform):
    platform.validate_series(table)
    tokens.take('select')
    expressions = []
    while True:
        values = []
        while tokens.peek() not in {',', 'from', None}:
            values.append(tokens.take())
        expressions.append(values)
        if tokens.peek() != ',':
            break
        tokens.take(',')
    for expected in ('from', 'generate_series', '(', '1', ','):
        tokens.take(expected)
    raw_count = tokens.take()
    if not re.fullmatch(r'[0-9]+', raw_count) or not 50 <= int(raw_count) <= 2000:
        raise ValueError('generate_series 仅允许 generate_series(1,N)，50 <= N <= 2000')
    count = int(raw_count)
    for expected in (')', 'as', 'g', '(', 'i', ')'):
        tokens.take(expected)
    tokens.done()
    if len(expressions) != len(columns):
        raise ValueError('INSERT 列和值数量不同')
    row = {}
    for column, expression in zip(columns, expressions):
        value, endpoints = _series_value(expression, count)
        if column == 'id' and (endpoints is None or min(endpoints) <= 0 or endpoints[0] == endpoints[1]):
            raise ValueError('序列 ID 必须为正且不重复；优先省略 id 使用表默认值')
        row[column] = value
    return row, count


def parse_insert_header(tokens):
    tokens.take('insert')
    tokens.take('into')
    table = tokens.table()
    raw_table = tokens.values[tokens.pos - 1]
    tokens.take('(')
    columns, raw_columns = [], []
    while True:
        columns.append(tokens.identifier())
        raw_columns.append(tokens.values[tokens.pos - 1])
        if tokens.peek() != ',':
            break
        tokens.take(',')
    tokens.take(')')
    return table, raw_table, columns, raw_columns


def parse_values_tuples(tokens, expected_len=None, *, raw=False):
    tokens.take('values')
    rows = []
    while True:
        tokens.take('(')
        values = []
        while True:
            start = tokens.pos
            val = _value(tokens)
            values.append(''.join(tokens.values[start:tokens.pos]) if raw else val)
            if tokens.peek() != ',':
                break
            tokens.take(',')
        tokens.take(')')
        if expected_len is not None and len(values) != expected_len:
            raise ValueError('INSERT 列和值数量不同')
        rows.append(values)
        if tokens.peek() != ',':
            break
        tokens.take(',')
    tokens.done()
    return rows


def validate_data_plan(plan, run_id, available_tables, *, row_validator=None, column_validator=None, platform=None,
                       allow_series=True):
    platform = platform if platform is not None else load_platform()
    UUID(run_id)
    expected = plan.get('expectedSetupRows')
    if type(expected) is not int or not 1 <= expected <= 5000:
        raise ValueError('expectedSetupRows 必须是全部新增行数，且为 1 至 5000 的整数')
    tables, total, footprint = set(), 0, []
    scan = ReferenceScan()
    target_users = []
    statements = sql_signatures(plan['setupSql'])
    if not statements:
        raise ValueError('创建 SQL 不能为空')
    for number, statement in enumerate(statements, 1):
        if statement[0] == 'update':
            platform.validate_backfill(statement, scan)
            continue
        tokens = Tokens(statement)
        table, _, columns, _ = parse_insert_header(tokens)
        if table not in available_tables:
            raise ValueError('造数目标不是隔离库现有 public 表')
        if len(set(columns)) != len(columns):
            raise ValueError('INSERT 列重复')
        series = tokens.peek() == 'select'
        if series:
            if not allow_series:
                raise ValueError(f'组级造数禁止 INSERT SELECT 和 generate_series：{table}。请领号并使用多行 VALUES。')
            series_row, count = _series_row(tokens, columns, table, platform)
            rows = [series_row]
        else:
            count, rows = 1, [dict(zip(columns, vals)) for vals in parse_values_tuples(tokens, len(columns))]
        scan.statement = number
        for scan.line, row in enumerate(rows, 1):
            identity = platform.validate_insert(table, row)
            if identity is not None:
                target_users.append(identity)
            tables.add(table)
            footprint.append({'table': table, 'values': row, 'count': count})
            total += count
            if total > 5000:
                raise ValueError('全部 INSERT 累计最多新增 5000 行')
            if not series:
                explicit_id = re.fullmatch(r"(?:[+]?([0-9]+)|'([0-9]+)')", row.get('id', ''))
                if explicit_id and int(explicit_id[1] or explicit_id[2]) > 0:
                    scan.register(table, str(int(explicit_id[1] or explicit_id[2])), row)
            if row_validator is not None:
                row_validator(table, row, scan)
    if total != expected:
        raise ValueError('创建行数与 expectedSetupRows 不符')
    scan.finish()
    from tools.teardown_policy import validate_teardown_sql
    cleanup = validate_teardown_sql(plan['teardownSql'], available_tables, column_validator=column_validator,
                                    protected_tables=platform.protected_tables)
    if not tables <= set(cleanup['delete_tables']):
        raise ValueError('每个 setupSql 写入表必须有配套 DELETE')
    result = {'tables': sorted(tables), 'expected_rows': total,
              'sql_footprint': {'writes': footprint, 'cleanup_tables': cleanup['tables']}}
    if target_users:
        result['target_users'] = target_users
    return result
