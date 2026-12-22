"""Read eligible board contexts for the explicit 4gaBoards adapter."""
import json

from contracts.data_plan import sql_literal
from exceptions import IntegrationNotConfigured


class BoardQueries:
    def __init__(self, environment):
        self.environment = environment

    def list_context(self, board_id=None, *, list_id=None):
        board_filter = ''
        if board_id is not None:
            if not isinstance(board_id, str) or not board_id.isascii() or not board_id.isdecimal():
                raise ValueError('看板 ID 必须是数字字符串')
            board_filter = 'AND b.id = ' + board_id + ' '
        candidates = self._candidates_sql(board_filter, list_id=list_id)
        result = self.environment.query("SELECT coalesce((SELECT target FROM (" + candidates +
                            ") candidates ORDER BY id LIMIT 1), '{}'::json);")
        return json.loads(result) or None

    def _candidates_sql(self, board_filter='', *, list_id=None):
        list_filter = ''
        if list_id is not None:
            if not isinstance(list_id, str) or not list_id.isascii() or not list_id.isdecimal():
                raise ValueError('列表 ID 必须是数字字符串')
            list_filter = ' AND l.id = ' + list_id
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
            "JOIN LATERAL (SELECT l.id, l.name FROM public.list l WHERE l.board_id = b.id" + list_filter +
            " ORDER BY l.position, l.id LIMIT 1) l ON true "
            "CROSS JOIN public.user_account u "
            "WHERE u.username = " + username + " AND u.deleted_at IS NULL"
            + ' ' + board_filter
            + "AND EXISTS (SELECT 1 FROM public.board_membership m "
            "WHERE m.board_id = b.id AND m.user_id = u.id)")
