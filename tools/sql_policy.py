"""保守的 INSERT VALUES 子集；归属和清理由 Data Rope 管理。"""
import re
from uuid import UUID
from contracts.data_plan import sql_signatures
from runtime.attachment_cleanup import ATTACHMENT_DIRNAME_PATTERN


class Tokens:
    def __init__(self, values):
        self.values, self.pos = list(values), 0

    def peek(self):
        return self.values[self.pos] if self.pos < len(self.values) else None

    def take(self, expected=None):
        value = self.peek()
        if value is None or (expected is not None and value != expected):
            raise ValueError('SQL 不符合受支持的 INSERT VALUES 语法')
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


def rope_teardown_sql(run_id):
    return "SELECT e2e_rope.cleanup_creator('%s'::uuid);" % UUID(run_id)


def uses_rope_teardown(plan, run_id):
    teardown = plan.get('teardownSql')
    return bool(teardown) and sql_signatures(teardown) == sql_signatures(rope_teardown_sql(run_id))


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
    if type(expected) is not int or expected < 1:
        raise ValueError('expectedSetupRows 必须是全部新增行数，且为大于等于 1 的整数')
    if not uses_rope_teardown(plan, run_id):
        raise ValueError('清理必须使用宿主提供的本用例 Data Rope 调用')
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
        tokens.take('values')
        while True:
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
                        raise ValueError('临时靶子用户必须使用明确的用户名和邮箱')
                    identity[field] = value[1:-1].replace("''", "'")
                user_id = re.fullmatch(r"[1-9][0-9]*|'[1-9][0-9]*'", row.get('id', ''))
                if user_id is None:
                    raise ValueError('临时靶子用户必须显式指定新 ID，供偏好和成员关系使用')
                identity['user_id'] = row['id'].strip("'")
                target_users.append(identity)
            if table == 'attachment':
                dirname = row.get('dirname', '')
                if dirname != 'gen_random_uuid':
                    if (not dirname.startswith("'") or not dirname.endswith("'")
                            or not ATTACHMENT_DIRNAME_PATTERN.fullmatch(dirname[1:-1].replace("''", "'"))):
                        raise ValueError('attachment.dirname 仅允许字母、数字、下划线或连字符（或 gen_random_uuid()），不得包含空格或路径符号')
            if row_validator is not None:
                row_validator(table, row, created_rows)
            if predicates is not None and not any(_scope_matches(row, where) for where in predicates):
                raise ValueError('新增记录超出该用例声明的写入范围：public.' + table)
            tables.add(table)
            total += 1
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
