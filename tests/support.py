"""In-memory case execution fixtures used by sandbox and cleanup tests."""
from parsers.markdown_parser import read_scenario


def logical_snapshot(*relations):
    return {'relations': [dict(table=table, column=column, target_table=target, target_column=key,
                               enabled=True, review_status='pending', source='model', reason='test fixture')
                          for table, column, target, key in relations]}


def cleanup_sql(tables=('card',)):
    if isinstance(tables, str):
        tables = [tables]
    return '\n'.join(f"DELETE FROM public.{table} WHERE id IN (SELECT row_id FROM data_control.resources "
        "WHERE run_id=current_setting('data_control.cleaning_run')::uuid "
        "AND creator_run_id=current_setting('data_control.cleaning_creator')::uuid "
        f"AND table_name='{table}' AND details->>'origin'='setup' AND NOT retired);" for table in tables)


def make_document(root):
    path=root/'scenario.md'
    path.write_text('# Shared\n功能点编码: shared\n## 前置条件\n存在基础用户\n## 用例列表\n'
                    '### First\n步骤:\n1. 查询额外用户\n预期:\n1. 可见\n'
                    '### Second\n步骤:\n1. 查询基础用户\n预期:\n1. 可见\n',encoding='utf-8')
    return read_scenario(path)
