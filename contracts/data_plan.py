"""SQL candidate wire format, statement signatures and frozen-plan identity."""
import hashlib
import json
import re

from exceptions import IntegrationError


def sql_literal(value):
    return "E'" + value.replace('\\', '\\\\').replace("'", "''") + "'"


def sql_signatures(sql):
    """按语句比较 SQL，忽略注释、空白和非引号部分的大小写。"""
    return [tokens for tokens, _ in sql_statements(sql)]


def sql_statements(sql):
    # Preserve the original text for merging cleanup without splitting quoted semicolons.
    pattern = r"[eE]'(?:\\.|''|[^'\\])*'|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|--[^\n]*|/\*[\s\S]*?\*/|\w+|[^\s]"
    start, tokens = 0, []
    for match in re.finditer(pattern, sql):
        token = match.group()
        if token.startswith(("--", "/*")):
            continue
        if token == ";":
            if tokens:
                yield tuple(tokens), sql[start:match.end()].strip()
                tokens = []
            start = match.end()
        else:
            tokens.append(token if token.startswith(("'", '"')) or token[:2].lower() == "e'" else token.lower())
    if tokens:
        yield tuple(tokens), sql[start:].strip() + '\n;'


def unique_object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError('JSON 对象字段重复')
        value[key] = item
    return value


def parse_data_plan(answer, *, group_members=()):
    try:
        raw = json.loads(answer)
        if raw["status"] not in {"READY", "FAIL"}:
            raise ValueError("未知状态")
        if not isinstance(raw["reason"], str) or not raw["reason"].strip():
            raise ValueError("缺少说明")
        plan = {"status": "FAIL" if raw["status"] == "FAIL" else "GENERATED",
                "reason": raw["reason"], "validation_status": "NOT_RUN"}
        if raw['status'] == 'FAIL' and raw.get('failed_document_id') in group_members:
            plan['failed_document_id'] = raw['failed_document_id']
        if raw["status"] == "READY":
            count = raw.get("expectedSetupRows")
            empty = type(count) is int and count == 0 and isinstance(raw.get('uiAccess'), dict)
            if not isinstance(raw.get("setupSql"), str) or (not raw["setupSql"].strip() and not empty):
                raise ValueError("SQL 必须成对")
            plan["setupSql"] = raw["setupSql"]
            if "teardownSql" in raw:
                if not isinstance(raw["teardownSql"], str):
                    raise ValueError("teardownSql 须为字符串")
                plan["teardownSql"] = raw["teardownSql"]
            else:
                plan["teardownSql"] = ""
            if empty and any(plan[k].strip() for k in ('setupSql', 'teardownSql')):
                raise ValueError('零行方案必须使用空 SQL 配对')
            if count is not None and (type(count) is not int or count < (0 if empty else 1)):
                raise ValueError("非法预期行数")
            plan["expectedSetupRows"] = count
            summary, data = raw.get('dataSummary', raw['reason']), raw.get('testData', {})
            if not isinstance(summary, str) or not isinstance(data, dict):
                raise ValueError('浏览器数据摘要格式不合法')
            if group_members and data.keys() != set(group_members):
                raise ValueError('组级摘要须覆盖已分配文档')
            summaries = data.values() if group_members else (data,)
            if any(not isinstance(part, dict) or len(json.dumps(part)) > 16000 for part in summaries):
                raise ValueError('浏览器数据摘要格式不合法')
            plan['dataSummary'], plan['testData'] = summary, data
            if 'corrections' in raw:
                if not isinstance(raw['corrections'], list):
                    raise ValueError('corrections 须为数组')
                plan['corrections'] = raw['corrections']
            if 'uiAccess' in raw:
                plan['uiAccess'] = raw['uiAccess']
        return plan
    except (ValueError, KeyError, TypeError):
        raise IntegrationError("Chat2DB", "INVALID_DATA_PLAN") from None


def plan_hash(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(',', ':'), allow_nan=False).encode('utf-8')).hexdigest()
