"""Check case ownership and group read access for 4gaBoards route IDs."""
import re
from urllib.parse import unquote, urlsplit
from uuid import UUID
from tools.origin_proxy import origin


def validate_case_page(environment, context, url, base_url):
    if urlsplit(url).scheme not in {'http', 'https'} or origin(url) != origin(base_url):
        raise ValueError('验收页面必须来自当前测试应用')
    target = re.match(r'/+(boards|cards|projects)/+([+-]?[0-9]+)(?:/|$)',
                      unquote(urlsplit(url).path), re.IGNORECASE)
    if target:
        owner, creator = UUID(context.lease_id or context.run_id), UUID(context.run_id)
        digits = target[2].lstrip('+-').lstrip('0') or '0'
        value = int(('-' if target[2].startswith('-') else '') + digits) if len(digits) <= 19 else None
        if value is None or not -(2**63) <= value <= 2**63 - 1:
            return  # Neither bigint business IDs nor registry row IDs can match.
        table = target[1][:-1].lower()
        same_case = f"r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid"
        if context.group_member and owner == creator:
            same_case = (f"({same_case} OR (NOT r.retired AND r.creator_run_id=r.run_id AND EXISTS ("
                         "SELECT 1 FROM data_control.group_shared_parents s WHERE s.group_id=r.run_id "
                         f"AND s.member_id='{owner}'::uuid AND s.table_name=r.table_name AND s.row_id=r.row_id)))")
        resource = f"r.table_name='{table}' AND r.row_id={value}"
        own = f'EXISTS (SELECT 1 FROM data_control.resources r WHERE {resource} AND {same_case} AND NOT r.retired)'
        foreign = f'SELECT 1 FROM data_control.resources r WHERE {resource} AND NOT ({same_case})'
        present = f'EXISTS (SELECT 1 FROM public."{table}" t WHERE t.id={value})'
        # Deleted IDs of another case remain claimed; retired ownership cannot authorize a reused ID.
        allowed = environment.query(
            f'SELECT (({own} AND NOT EXISTS ({foreign} AND NOT r.retired)) '
            f'OR (NOT {present} AND NOT EXISTS ({foreign})))::text;')
        if allowed != 'true':
            raise ValueError('页面对象不属于本用例，且无法确认是未登记的不存在对象')
