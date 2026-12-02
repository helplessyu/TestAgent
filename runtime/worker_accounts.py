"""Assign dedicated accounts and projects to execution slots."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from contracts.data_plan import sql_literal
from exceptions import IntegrationNotConfigured


@dataclass(frozen=True)
class WorkerAccount:
    state: dict = field(repr=False)

    def record(self):
        return {'username': self.state['app']['username'], **self.state['worker']}


def load_worker_accounts(path, state, size):
    config = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    if config.get('base_url', '').rstrip('/') != state['app']['baseUrl'].rstrip('/'):
        raise IntegrationNotConfigured('测试账号池与当前应用地址不一致')
    rows = config.get('accounts')
    if not isinstance(rows, list) or len(rows) < size:
        raise IntegrationNotConfigured('测试账号数量不足，请先运行 tools.provision_workers')
    accounts, used = [], {key: set() for key in ('username', 'user_id', 'project_id', 'board_id')}
    for row in rows[:size]:
        if not isinstance(row, dict) or not all(isinstance(row.get(key), str) and row[key].strip()
                                                for key in ('username', 'password', *used.keys())):
            raise IntegrationNotConfigured('每个执行名额需要账号、密码及用户、项目、看板 ID')
        for key in ('user_id', 'project_id', 'board_id'):
            if not row[key].isascii() or not row[key].isdecimal():
                raise IntegrationNotConfigured('测试账号池的资源 ID 必须为数字字符串')
        for key, values in used.items():
            value = row[key].casefold() if key == 'username' else str(int(row[key]))
            if value in values:
                raise IntegrationNotConfigured('测试账号及专属项目、看板不能重复')
            values.add(value)
        identity = {key: str(int(row[key])) for key in ('user_id', 'project_id', 'board_id')}
        account_state = {key: value for key, value in state.items() if key not in {'app', 'worker_accounts'}}
        account_state.update(app={**state['app'], 'username': row['username'], 'password': row['password']},
                             worker=identity)
        accounts.append(WorkerAccount(account_state))
    return accounts


def verify_worker_accounts(accounts, environment):
    user_ids = ','.join(account.state['worker']['user_id'] for account in accounts)
    for account in accounts:
        state, worker = account.state, account.state['worker']
        verified = environment.query(
            "SELECT EXISTS (SELECT 1 FROM public.user_account u "
            "JOIN public.project_manager pm ON pm.user_id=u.id "
            "JOIN public.project p ON p.id=pm.project_id "
            "JOIN public.board b ON b.project_id=p.id "
            "JOIN public.board_membership m ON m.board_id=b.id AND m.user_id=u.id "
            "WHERE u.username=" + sql_literal(state['app']['username'])
            + ' AND u.id=' + worker['user_id'] + ' AND u.deleted_at IS NULL'
            + ' AND p.id=' + worker['project_id'] + ' AND b.id=' + worker['board_id']
            + " AND m.role='editor' AND NOT EXISTS (SELECT 1 FROM public.board other "
            "JOIN public.board_membership member ON member.board_id=other.id "
            'WHERE other.project_id=p.id AND member.user_id IN (' + user_ids + ')'
            ' AND member.user_id<>u.id))::text;')
        if verified != 'true':
            raise IntegrationNotConfigured('测试账号、专属项目或看板归属未通过核验：' + state['app']['username'])
