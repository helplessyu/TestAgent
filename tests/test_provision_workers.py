import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from runtime.run_resources import RunResources
from tools.provision_workers import provision_workers


class FakeApplication:
    def __init__(self):
        self.users = [{'id': '1', 'username': 'admin', 'password': 'bootstrap', 'isAdmin': True}]
        self.projects, self.boards, self.lists, self.cards = [], [], [], []
        self.sessions = {}
        self.requests = []
        self.next_id = 10
        self.fail_board = False

    def client(self, service, base_url, headers=None, timeout=120):
        client = Mock()
        token = (headers or {}).get('Authorization', '').removeprefix('Bearer ')
        client.request.side_effect = lambda method, path, payload=None: self.request(token, method, path, payload)
        return client

    def add(self, items, payload):
        self.next_id += 1
        item = {**payload, 'id': str(self.next_id)}
        items.append(item)
        return {'item': item}

    def request(self, token, method, path, payload):
        self.requests.append((method, path, payload))
        if path == '/api/access-tokens' and method == 'POST':
            user = next(u for u in self.users if u['username'] == payload['emailOrUsername']
                        and u['password'] == payload['password'])
            session = 'session-' + str(len(self.requests))
            self.sessions[session] = user
            return {'item': session}
        if path == '/api/access-tokens/me' and method == 'DELETE':
            del self.sessions[token]
            return {}
        user = self.sessions[token]
        if path == '/api/users':
            if method == 'GET':
                return {'items': self.users}
            return self.add(self.users, {**payload, 'isAdmin': False})
        if path.startswith('/api/users/') and method == 'PATCH':
            target = next(u for u in self.users if u['id'] == path.rsplit('/', 1)[1])
            target.update(payload)
            return {'item': target}
        if path == '/api/projects':
            if method == 'GET':
                projects = [p for p in self.projects if p['owner'] == user['id']]
                return {'items': projects, 'included': {'boards': [b for b in self.boards
                        if b['projectId'] in {p['id'] for p in projects}]}}
            self.assert_admin(user)
            return self.add(self.projects, {**payload, 'owner': user['id']})
        if path.startswith('/api/projects/') and path.endswith('/boards'):
            if self.fail_board:
                raise RuntimeError('board failed')
            return self.add(self.boards, {**payload, 'projectId': path.split('/')[3]})
        if path.startswith('/api/boards/'):
            board_id = path.split('/')[3]
            if method == 'GET':
                return {'item': next(b for b in self.boards if b['id'] == board_id), 'included': {
                    'lists': [x for x in self.lists if x['boardId'] == board_id],
                    'cards': [x for x in self.cards if x['boardId'] == board_id]}}
            return self.add(self.lists, {**payload, 'boardId': board_id})
        if path.startswith('/api/lists/'):
            list_id = path.split('/')[3]
            board_id = next(x['boardId'] for x in self.lists if x['id'] == list_id)
            return self.add(self.cards, {**payload, 'listId': list_id, 'boardId': board_id})
        raise AssertionError((method, path))

    @staticmethod
    def assert_admin(user):
        if not user['isAdmin']:
            raise RuntimeError('project creation requires admin')


class ProvisionWorkerTests(TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.output = Path(temporary.name) / 'accounts.json'
        self.environment = Mock()
        self.environment.ensure.return_value = {'app': {
            'baseUrl': 'http://localhost:1337', 'username': 'admin', 'password': 'bootstrap'}}
        self.environment.query.return_value = '0'
        self.environment.resources = RunResources(self.environment)
        self.environment.resources.lock = self.output.parent / 'direct-app.lock.json'
        self.app = FakeApplication()
        patcher = patch('tools.provision_workers.ApplicationAPI', side_effect=self.app.client)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_provisions_two_distinct_workers_and_reuses_fixtures(self):
        first = provision_workers(self.environment, self.output, 2)
        self.assertEqual(len(first['accounts']), 2)
        self.assertEqual(len({a['username'] for a in first['accounts']}), 2)
        self.assertEqual(len({a['project_id'] for a in first['accounts']}), 2)
        self.assertEqual(len({a['board_id'] for a in first['accounts']}), 2)
        self.assertEqual([u['isAdmin'] for u in self.app.users[1:]], [True, False])
        self.assertEqual((len(self.app.lists), len(self.app.cards)), (4, 8))
        self.assertEqual(self.app.sessions, {})
        second = provision_workers(self.environment, self.output, 2)
        self.assertEqual(first, second)
        self.assertEqual((len(self.app.users), len(self.app.projects), len(self.app.boards)), (3, 2, 2))
        self.assertEqual((len(self.app.lists), len(self.app.cards)), (4, 8))

    def test_partial_failure_preserves_credentials_and_retry_uses_same_account(self):
        self.app.fail_board = True
        with self.assertRaisesRegex(RuntimeError, 'board failed'):
            provision_workers(self.environment, self.output, 2)
        partial = json.loads(self.output.read_text(encoding='utf-8'))
        self.assertTrue(partial['accounts'][0]['password'])
        self.assertTrue(partial['accounts'][0]['project_id'])
        self.assertEqual(self.app.sessions, {})
        self.app.fail_board = False
        result = provision_workers(self.environment, self.output, 2)
        self.assertEqual(result['accounts'][0]['username'], partial['accounts'][0]['username'])
        self.assertEqual(len(self.app.users), 3)
        self.assertEqual(len(self.app.projects), 2)

    def test_new_accounts_are_initialized_before_first_browser_login(self):
        result = provision_workers(self.environment, self.output, 2)
        for account in result['accounts']:
            user = next(item for item in self.app.users if item['id'] == account['user_id'])
            self.assertTrue(user.get('lastLogin'))
            initialized = next(index for index, (method, path, payload) in enumerate(self.app.requests)
                               if method == 'PATCH' and path == '/api/users/' + account['user_id']
                               and 'lastLogin' in payload)
            authenticated = next(index for index, (method, path, payload) in enumerate(self.app.requests)
                                 if method == 'POST' and path == '/api/access-tokens'
                                 and payload['emailOrUsername'] == account['username'])
            self.assertLess(initialized, authenticated)
        initialized_calls = sum(method == 'PATCH' and 'lastLogin' in payload
                                for method, path, payload in self.app.requests)
        provision_workers(self.environment, self.output, 2)
        self.assertEqual(sum(method == 'PATCH' and 'lastLogin' in payload
                             for method, path, payload in self.app.requests), initialized_calls)

    def test_regular_account_loses_temporary_admin_rights_even_when_board_setup_fails(self):
        request = self.app.request

        def fail_second_board(token, method, path, payload):
            if method == 'POST' and path.endswith('/boards') and len(self.app.boards) == 1:
                raise RuntimeError('second board failed')
            return request(token, method, path, payload)

        self.app.request = fail_second_board
        with self.assertRaisesRegex(RuntimeError, 'second board failed'):
            provision_workers(self.environment, self.output, 2)
        self.assertEqual([u['isAdmin'] for u in self.app.users[1:]], [True, False])
        self.assertEqual(self.app.sessions, {})
        self.assertFalse(self.environment.resources.lock.exists())

    def test_existing_application_lock_stops_provisioning(self):
        self.environment.resources.lock.write_text('{"batch_id":"other"}', encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError, '正在使用'):
            provision_workers(self.environment, self.output, 2)
        self.assertEqual(self.app.requests, [])
        self.assertEqual(json.loads(self.environment.resources.lock.read_text()), {'batch_id': 'other'})

    def test_lost_elevation_response_still_restores_regular_account(self):
        request = self.app.request

        def lose_elevation_response(token, method, path, payload):
            result = request(token, method, path, payload)
            if method == 'PATCH' and payload == {'isAdmin': True} and len(self.app.users) == 3:
                raise RuntimeError('elevation response lost')
            return result

        self.app.request = lose_elevation_response
        with self.assertRaisesRegex(RuntimeError, 'elevation response lost'):
            provision_workers(self.environment, self.output, 2)
        self.assertEqual([u['isAdmin'] for u in self.app.users[1:]], [True, False])
        self.assertFalse(self.environment.resources.lock.exists())
        self.assertEqual(self.app.sessions, {})

    def test_failed_demotion_retains_dirty_application_lock(self):
        request = self.app.request

        def fail_demotion(token, method, path, payload):
            if method == 'PATCH' and payload == {'isAdmin': False}:
                raise RuntimeError('demotion failed')
            return request(token, method, path, payload)

        self.app.request = fail_demotion
        with self.assertRaisesRegex(RuntimeError, 'demotion failed'):
            provision_workers(self.environment, self.output, 2)
        record = json.loads(self.environment.resources.lock.read_text(encoding='utf-8'))
        self.assertEqual(record['operation'], 'provision-workers')
        self.assertEqual(record['status'], 'DIRTY')
        self.assertEqual(self.app.sessions, {})

    def test_active_test_batch_stops_before_any_login_or_mutation(self):
        self.environment.query.return_value = '1'
        with self.assertRaisesRegex(RuntimeError, '运行'):
            provision_workers(self.environment, self.output, 2)
        self.assertEqual(self.app.requests, [])
        self.assertFalse(self.output.exists())

    def test_different_target_rejects_saved_credentials_before_login(self):
        self.output.write_text(json.dumps({'base_url': 'http://elsewhere', 'accounts': []}))
        with self.assertRaisesRegex(RuntimeError, '地址'):
            provision_workers(self.environment, self.output, 2)
        self.assertEqual(self.app.requests, [])

