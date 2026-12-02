"""Read eligible 4gaBoards board contexts."""
import json

from contracts.data_plan import sql_literal
from exceptions import IntegrationNotConfigured
from runtime.resource_plan import range_predicate


class BoardQueries:
    def __init__(self, environment):
        self.environment = environment

    def list_context(self, board_id=None, *, resource_plan=None, list_id=None):
        board_filter = ''
        if board_id is not None:
            if not isinstance(board_id, str) or not board_id.isascii() or not board_id.isdecimal():
                raise ValueError('看板 ID 必须是数字字符串')
            board_filter = 'AND b.id = ' + board_id + ' '
        candidates = self._candidates_sql(board_filter, resource_plan=resource_plan, list_id=list_id)
        result = self.environment.query("SELECT coalesce((SELECT target FROM (" + candidates +
                            ") candidates ORDER BY id LIMIT 1), '{}'::json);")
        return json.loads(result) or None

    def _candidates_sql(self, board_filter='', *, resource_plan=None, list_id=None):
        restrictions = dict.fromkeys(('b', 'l', 'u', 'm'), '')
        if list_id is not None:
            if not isinstance(list_id, str) or not list_id.isascii() or not list_id.isdecimal():
                raise ValueError('列表 ID 必须是数字字符串')
            restrictions['l'] = ' AND l.id = ' + list_id
        if resource_plan is not None:
            for table, alias in (('board', 'b'), ('list', 'l'), ('user_account', 'u'), ('board_membership', 'm')):
                filters = [scope['where'] for scope in resource_plan['reads'] + resource_plan['writes']
                           if scope['table'] == 'public.' + table]
                if not filters:
                    raise IntegrationNotConfigured('看板参考记录未声明读取范围：public.' + table)
                predicate = range_predicate(filters, alias)
                if predicate:
                    restrictions[alias] += ' AND (' + predicate + ')'
        state = self.environment.ensure()
        username = sql_literal(state['app']['username'])
        worker = state.get('worker')
        if worker:
            project_id = worker['project_id']
            if not isinstance(project_id, str) or not project_id.isascii() or not project_id.isdecimal():
                raise IntegrationNotConfigured('测试项目 ID 无效')
            board_filter += ' AND b.project_id = ' + project_id + ' '
        return (
            "SELECT b.id, json_build_object('user_id', u.id::text, 'project_id', b.project_id::text, "
            "'board_id', b.id::text, 'list_id', l.id::text, 'list_name', l.name) AS target FROM public.board b "
            "JOIN LATERAL (SELECT l.id, l.name FROM public.list l WHERE l.board_id = b.id" + restrictions['l'] +
            " ORDER BY l.position, l.id LIMIT 1) l ON true "
            "CROSS JOIN public.user_account u "
            "WHERE u.username = " + username + " AND u.deleted_at IS NULL"
            + restrictions['u'] + restrictions['b'] + ' ' + board_filter
            + "AND EXISTS (SELECT 1 FROM public.board_membership m "
            "WHERE m.board_id = b.id AND m.user_id = u.id" + restrictions['m'] + ")")
