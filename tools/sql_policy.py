"""受控 VALUES / generate_series INSERT；归属和清理由 Data Control 管理。"""
import re
from uuid import UUID
from contracts.data_plan import sql_signatures
from runtime.file_storage import DIRECTORY_NAME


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


def data_control_teardown_sql(run_id):
    return "SELECT data_control.cleanup_creator('%s'::uuid);" % UUID(run_id)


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


def _series_row(tokens, columns, table):
    if table in {'user_account', 'user_prefs', 'attachment'}:
        raise ValueError('该表的专用宿主校验不支持 generate_series')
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


def uses_data_control_teardown(plan, run_id):
    teardown = plan.get('teardownSql')
    return bool(teardown) and sql_signatures(teardown) == sql_signatures(data_control_teardown_sql(run_id))


def _scope_matches(row, where):
    for column, expected in where.items():
        value = row.get(column, '').strip("'")
        if re.fullmatch(r'-?[0-9]+', expected):
            if not re.fullmatch(r'[+-]?[0-9]+', value):
                return False
            value = str(int(value))
        else:
            try:
                value = str(UUID(value))
            except ValueError:
                return False
        if value != expected:
            return False
    return True


def validate_data_plan(plan, run_id, available_tables, *, write_scopes=None,
                       row_validator=None):
    UUID(run_id)
    expected = plan.get('expectedSetupRows')
    if type(expected) is not int or not 1 <= expected <= 5000:
        raise ValueError('expectedSetupRows 必须是全部新增行数，且为 1 至 5000 的整数')
    if not uses_data_control_teardown(plan, run_id):
        raise ValueError('清理必须使用宿主提供的本用例 Data Control 调用')
    tables, created_rows, total = set(), {}, 0
    target_users = []
    inserts = sql_signatures(plan['setupSql'])
    if not inserts:
        raise ValueError('创建 SQL 不能为空')
    for statement in inserts:
        tokens = Tokens(statement)
        tokens.take('insert')
        tokens.take('into')
        table = tokens.table()
        if table not in available_tables:
            raise ValueError('造数目标不是隔离库现有 public 表')
        predicates = ([scope['where'] for scope in write_scopes if scope['table'] == 'public.' + table]
                      if write_scopes is not None else None)
        tokens.take('(')
        columns = [tokens.identifier()]
        while tokens.peek() == ',':
            tokens.take(',')
            columns.append(tokens.identifier())
        tokens.take(')')
        if len(set(columns)) != len(columns):
            raise ValueError('INSERT 列重复')
        series = tokens.peek() == 'select'
        if series:
            series_row, count = _series_row(tokens, columns, table)
        else:
            tokens.take('values')
        while True:
            if series:
                row = series_row
            else:
                tokens.take('(')
                values = [_value(tokens)]
                while tokens.peek() == ',':
                    tokens.take(',')
                    values.append(_value(tokens))
                tokens.take(')')
                if len(values) != len(columns):
                    raise ValueError('INSERT 列和值数量不同')
                row = dict(zip(columns, values))
            if table == 'user_account':
                identity = {}
                for field in ('username', 'email'):
                    value = row.get(field, '')
                    if not value.startswith("'") or not value.endswith("'"):
                        raise ValueError('临时用户（待测目标对象）必须使用明确的用户名和邮箱')
                    identity[field] = value[1:-1].replace("''", "'")
                user_id = re.fullmatch(r"[1-9][0-9]*|'[1-9][0-9]*'", row.get('id', ''))
                if user_id is None:
                    raise ValueError('临时用户（待测目标对象）必须显式指定新 ID，供偏好和成员关系使用')
                identity['user_id'] = row['id'].strip("'")
                target_users.append(identity)
            if table == 'attachment':
                dirname = row.get('dirname', '')
                if dirname != 'gen_random_uuid':
                    if (not dirname.startswith("'") or not dirname.endswith("'")
                            or not DIRECTORY_NAME.fullmatch(dirname[1:-1].replace("''", "'"))):
                        raise ValueError('attachment.dirname 仅允许字母、数字、下划线或连字符（或 gen_random_uuid()），不得包含空格或路径符号')
            if row_validator is not None:
                row_validator(table, row, created_rows)
            if predicates is not None and not any(_scope_matches(row, where) for where in predicates):
                raise ValueError('新增记录超出该用例声明的写入范围：public.' + table)
            tables.add(table)
            total += count if series else 1
            if total > 5000:
                raise ValueError('全部 INSERT 累计最多新增 5000 行')
            if series:
                break
            explicit_id = re.fullmatch(r"(?:[+]?([0-9]+)|'([0-9]+)')", row.get('id', ''))
            if explicit_id and int(explicit_id[1] or explicit_id[2]) > 0:
                created_rows[table, str(int(explicit_id[1] or explicit_id[2]))] = row
            if tokens.peek() != ',':
                break
            tokens.take(',')
        tokens.done()
    if total != expected:
        raise ValueError('创建行数与 expectedSetupRows 不符')
    result = {'tables': sorted(tables), 'expected_rows': total}
    if target_users:
        result['target_users'] = target_users
    return result
