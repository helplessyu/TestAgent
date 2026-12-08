"""Create reusable worker accounts and fixtures through the application's API.

Initialize ordinary worker accounts before browser tests so first-login tutorial
imports do not become case-owned data. Login scenarios run through their own cases.
"""

import argparse
import json
import secrets
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.direct_environment import DirectEnvironment
from tools.application_api import ApplicationAPI


@contextmanager
def authenticated(app, account):
    public = ApplicationAPI('4gaBoards', app['baseUrl'])
    token = public.request('POST', '/api/access-tokens', {
        'emailOrUsername': account['username'], 'password': account['password']})['item']
    client = ApplicationAPI('4gaBoards', app['baseUrl'], {'Authorization': 'Bearer ' + token})
    try:
        yield client
    finally:
        client.request('DELETE', '/api/access-tokens/me')


def prepare_board(client, account):
    board_id = account['board_id']
    existing = client.request('GET', '/api/boards/' + board_id)['included']
    for index, collapsed in enumerate((False, True), start=1):
        name = 'E2E ' + ('Collapsed' if collapsed else 'Expanded')
        target = next((item for item in existing['lists'] if item['name'] == name), None)
        if target is None:
            target = client.request('POST', '/api/boards/' + board_id + '/lists', {
                'name': name, 'position': index * 65535, 'isCollapsed': collapsed, 'isCompleted': False})['item']
        for card_index in (1, 2):
            card_name = 'E2E fixture ' + str(card_index)
            if not any(card['listId'] == target['id'] and card['name'] == card_name
                       for card in existing['cards']):
                client.request('POST', '/api/lists/' + target['id'] + '/cards', {
                    'name': card_name, 'position': card_index * 65535,
                    'description': 'Reusable E2E worker fixture'})


def provision_workers(environment, output, size=2):
    if size < 1:
        raise ValueError('账号数量必须大于零')
    app = environment.ensure()['app']
    output = Path(output)
    manifest = json.loads(output.read_text(encoding='utf-8-sig')) if output.exists() else {
        'base_url': app['baseUrl'].rstrip('/'), 'accounts': []}
    if manifest.get('base_url') != app['baseUrl'].rstrip('/'):
        raise IntegrationNotConfigured('账号文件的应用地址与当前测试环境不同')
    active = environment.query('SELECT ((SELECT count(*) FROM data_control.runs WHERE closed_at IS NULL) '
                               '+ (SELECT count(*) FROM data_control.parallel_batch))::text;')
    if active != '0':
        raise IntegrationNotConfigured('存在尚未结束的测试运行，请先核对清理状态')
    output.parent.mkdir(parents=True, exist_ok=True)
    resources = environment.resources
    resources._create_lock({'operation': 'provision-workers'}, '测试应用正在使用，请先核对运行状态。')
    unconfirmed_user = None
    try:
        with authenticated(app, app) as admin:
            for index in range(size):
                if index == len(manifest['accounts']):
                    manifest['accounts'].append({'username': 'e2ew' + secrets.token_hex(5),
                                                 'password': secrets.token_urlsafe(32)})
                    write_json(manifest, output)
                account = manifest['accounts'][index]
                users = admin.request('GET', '/api/users')['items']
                user = next((item for item in users if item.get('username') == account['username']), None)
                if user is None:
                    user = admin.request('POST', '/api/users', {
                        'username': account['username'], 'password': account['password'],
                        'email': account['username'] + '@e2e.invalid',
                        'name': 'E2E Worker ' + str(index + 1)})['item']
                if account.get('user_id', user['id']) != user['id']:
                    raise IntegrationNotConfigured('已保存的测试账号身份与当前应用不同')
                account['user_id'] = user['id']
                write_json(manifest, output)
                if user.get('lastLogin') is None:
                    initialized = admin.request('PATCH', '/api/users/' + user['id'], {
                        'lastLogin': datetime.now(timezone.utc).isoformat()}).get('item', {})
                    if initialized.get('id') != user['id'] or not initialized.get('lastLogin'):
                        raise IntegrationNotConfigured('测试账号首次登录状态初始化未确认')
                with authenticated(app, account) as worker:
                    try:
                        unconfirmed_user = user['id']
                        admin.request('PATCH', '/api/users/' + user['id'], {'isAdmin': True})
                        projects = worker.request('GET', '/api/projects')
                        project_name = 'E2E ' + account['username']
                        project = next((item for item in projects['items']
                                        if item['name'] == project_name), None)
                        if project is None:
                            project = worker.request('POST', '/api/projects', {'name': project_name})['item']
                        account['project_id'] = project['id']
                        write_json(manifest, output)
                        board = next((item for item in projects['included']['boards']
                                      if item['projectId'] == project['id'] and item['name'] == 'E2E Board'), None)
                        if board is None:
                            board = worker.request('POST', '/api/projects/' + project['id'] + '/boards', {
                                'name': 'E2E Board', 'position': 65535, 'isGithubConnected': False})['item']
                        account['board_id'] = board['id']
                        write_json(manifest, output)
                        prepare_board(worker, account)
                    finally:
                        restored = admin.request('PATCH', '/api/users/' + user['id'], {'isAdmin': index == 0})
                        item = restored.get('item')
                        if (not isinstance(item, dict) or item.get('id') != user['id']
                                or item.get('isAdmin') is not (index == 0)):
                            raise IntegrationNotConfigured('测试账号权限恢复未确认，请核对应用锁记录')
                        unconfirmed_user = None
        return manifest
    finally:
        resources.check_lock('operation', 'provision-workers')
        if unconfirmed_user is None:
            resources.lock.unlink()
        else:
            write_json({'operation': 'provision-workers', 'status': 'DIRTY', 'user_id': unconfirmed_user,
                        'reason': '测试账号权限恢复未确认'}, resources.lock)


def main():
    parser = argparse.ArgumentParser(description='为并行执行预置独立测试账号、项目和看板')
    parser.add_argument('--runtime', type=Path)
    parser.add_argument('--workers', type=int, default=2)
    parser.add_argument('--output', type=Path, default=Path('.runs/worker-accounts.json'))
    args = parser.parse_args()
    try:
        manifest = provision_workers(DirectEnvironment(args.runtime), args.output, args.workers)
    except (IntegrationError, IntegrationNotConfigured, OSError, ValueError) as error:
        print('测试账号准备失败。' + str(error))
        return 1
    print('测试账号文件：' + str(args.output.resolve()))
    for account in manifest['accounts'][:args.workers]:
        print('账号 %s；项目 %s；看板 %s' % (account['username'], account['project_id'], account['board_id']))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
