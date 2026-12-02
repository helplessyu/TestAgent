"""SQL candidate wire format, statement signatures and frozen-plan identity."""
import hashlib
import json
import re

from exceptions import IntegrationError


def sql_literal(value):
    return "E'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def sql_signatures(sql):
    """按语句比较 SQL，忽略注释、空白和非引号部分的大小写。"""
    pattern = r"[eE]'(?:\\.|''|[^'\\])*'|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|--[^\n]*|/\*[\s\S]*?\*/|\w+|[^\s]"
    statements, tokens = [], []
    for token in re.findall(pattern, sql):
        if token.startswith(("--", "/*")):
            continue
        if token == ";":
            if tokens:
                statements.append(tuple(tokens))
                tokens = []
        else:
            tokens.append(token if token.startswith(("'", '"')) or token[:2].lower() == "e'" else token.lower())
    if tokens:
        statements.append(tuple(tokens))
    return statements


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('JSON 对象字段重复')
        value[key] = item
    return value


def parse_data_plan(answer):
    try:
        raw = json.loads(answer)
        if raw["status"] not in {"READY", "FAIL"}:
            raise ValueError("未知状态")
        if not isinstance(raw["reason"], str) or not raw["reason"].strip():
            raise ValueError("缺少说明")
        plan = {"status": "FAIL" if raw["status"] == "FAIL" else "GENERATED",
                "reason": raw["reason"], "validation_status": "NOT_RUN"}
        if raw["status"] == "READY":
            for key in ("setupSql", "teardownSql"):
                if not isinstance(raw[key], str) or not raw[key].strip():
                    raise ValueError("SQL 必须成对")
                plan[key] = raw[key]
            count = raw.get("expectedSetupRows")
            if count is not None and (type(count) is not int or count <= 0):
                raise ValueError("非法预期行数")
            plan["expectedSetupRows"] = count
            summary, data = raw.get('dataSummary', raw['reason']), raw.get('testData', {})
            if not isinstance(summary, str) or not isinstance(data, dict) or len(json.dumps(data)) > 16000:
                raise ValueError('浏览器数据摘要格式不合法')
            plan['dataSummary'], plan['testData'] = summary, data
        return plan
    except (ValueError, KeyError, TypeError):
        raise IntegrationError("Chat2DB", "INVALID_DATA_PLAN") from None


def plan_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()


def sql_pair(plan):
    return {'setup_sql': plan.get('setupSql'), 'teardown_sql': plan.get('teardownSql'),
            'expected_rows': plan.get('expectedSetupRows')}
