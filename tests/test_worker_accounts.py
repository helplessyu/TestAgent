import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from exceptions import IntegrationNotConfigured
from runtime.worker_accounts import load_worker_accounts
from tools.direct_environment import DirectEnvironment


class WorkerAccountTests(TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'accounts.json'
        self.state = {'mode': 'direct', 'app': {
            'baseUrl': 'http://localhost:1337', 'username': 'bootstrap', 'password': 'bootstrap-secret'}}
        self.config = {'base_url': 'http://localhost:1337', 'accounts': [
            {'username': 'worker1', 'password': 'secret1', 'user_id': '11', 'project_id': '21', 'board_id': '31'},
            {'username': 'worker2', 'password': 'secret2', 'user_id': '12', 'project_id': '22', 'board_id': '32'},
        ]}

    def load(self):
        self.path.write_text(json.dumps(self.config), encoding='utf-8')
        return load_worker_accounts(self.path, self.state, 2)

    def test_each_slot_has_its_own_identity_and_project_without_other_credentials(self):
        accounts = self.load()
        self.assertEqual([a.state['app']['username'] for a in accounts], ['worker1', 'worker2'])
        self.assertEqual([a.state['worker']['project_id'] for a in accounts], ['21', '22'])
        self.assertEqual(self.state['app']['username'], 'bootstrap')
        self.assertNotIn('secret1', repr(accounts))
        self.assertNotIn('secret2', json.dumps(accounts[0].record()))
        env = DirectEnvironment(runtime_state=accounts[1].state)
        env.query = Mock(return_value='{}')
        env.boards.list_context()
        query = env.query.call_args.args[0]
        self.assertIn("u.username = E'worker2'", query)
        self.assertIn('b.project_id = 22', query)

    def test_duplicate_users_projects_and_boards_are_rejected(self):
        for key in ('username', 'user_id', 'project_id', 'board_id'):
            with self.subTest(key=key):
                original = self.config['accounts'][1][key]
                self.config['accounts'][1][key] = self.config['accounts'][0][key]
                with self.assertRaises(IntegrationNotConfigured):
                    self.load()
                self.config['accounts'][1][key] = original

    def test_wrong_target_and_insufficient_accounts_are_rejected(self):
        self.config['base_url'] = 'http://localhost:1338'
        with self.assertRaises(IntegrationNotConfigured):
            self.load()
        self.config['base_url'] = 'http://localhost:1337'
        self.config['accounts'].pop()
        with self.assertRaises(IntegrationNotConfigured):
            self.load()

