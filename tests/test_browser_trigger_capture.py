import unittest
import json
import os
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4


@unittest.skipUnless(os.environ.get('E2E_BROWSER_REGISTRY_INTEGRATION') == '1', 'Opt-in real app and DB check')
class LiveBrowserTriggerCaptureTests(unittest.TestCase):
    def test_api_creates_are_registered_and_recovered_from_checkpoint(self):
        from cli import RunOptions
        from config import _settings
        from exceptions import IntegrationError
        from runtime.case_checkpoint import CaseCheckpoint, database_identity, recover_checkpoints
        from runtime.document_sandbox import DocumentSandbox
        from runtime.case_identity import CaseIdentity
        from schemas import RunContext
        from tests.support import make_document
        from tools.direct_environment import DirectEnvironment
        from tools.application_api import ApplicationAPI

        with TemporaryDirectory() as directory:
            root = Path(directory)
            document = make_document(root)
            options = RunOptions(Path(document.source_path), root / 'report.json')
            key = _settings()['DATA_CONTROL_SIGNING_KEY']
            env = DirectEnvironment(signing_key=key)
            env.resources.verify_parallel_target(key)
            owner, creator = str(uuid4()), str(uuid4())
            context = RunContext(creator, 'registry#1', root, lease_id=owner)
            sandbox = DocumentSandbox(env, RunContext(owner, 'registry', root))
            sandbox.open()
            try:
                with CaseCheckpoint(document, options) as checkpoint:
                    checkpoint.track_owner(owner, root)
                    checkpoint.data['database'] = database_identity(env)
                    checkpoint.save()
                sandbox.open_case(context)
                actor = env.state['worker']['user_id']
                board = env.state['worker']['board_id']
                env.resources.execute_setup(f'UPDATE public.user_account SET is_admin=true WHERE id={actor};',
                                            context)
                headers = {'Cookie': 'dataControlOwner=' + env.resources.browser_owner_token(context)}
                app = env.ensure()['app']
                public = ApplicationAPI('4gaBoards', app['baseUrl'], headers)
                token = public.request('POST', '/api/access-tokens', {
                    'emailOrUsername': app['username'], 'password': app['password']})['item']
                api = ApplicationAPI('4gaBoards', app['baseUrl'], {**headers, 'Authorization': 'Bearer ' + token})
                name = 'registry-' + creator
                created_list = api.request('POST', f'/api/boards/{board}/lists', {
                    'position': 999999, 'name': name, 'isCollapsed': False})['item']
                user = api.request('POST', '/api/users', {'name': name, 'email': creator + '@e2e.invalid',
                    'username': 'reg' + creator.replace('-', '')[:10],
                    'password': CaseIdentity._password()['password']})['item']
                target = str(int(user['id']))
                counts = json.loads(env.query("SELECT jsonb_object_agg(table_name,n)::text FROM "
                    "(SELECT table_name,count(*) AS n FROM data_control.resources "
                    f"WHERE run_id='{owner}'::uuid AND creator_run_id='{creator}'::uuid "
                    'AND NOT retired GROUP BY table_name) r;'))
                self.assertEqual(counts['user_account'], 2)
                self.assertEqual(counts['user_prefs'], 2)
                self.assertEqual(counts['list'], 3)
                self.assertGreaterEqual(counts['session'], 1)
                self.assertGreaterEqual(counts['action'], 1)
                # Simulate an unregistered parent using only this test's newly created user.
                def retire(value):
                    env.resources.execute_setup(f"UPDATE data_control.resources SET retired={value} "
                        f"WHERE run_id='{owner}' AND table_name='user_account' AND row_id={target};",
                        context)
                retire('true')
                try:
                    with self.assertRaises(IntegrationError) as rejected:
                        api.request('POST', f'/api/boards/{board}/memberships',
                                    {'userId': target, 'role': 'editor', 'canComment': True})
                    self.assertEqual(rejected.exception.code, 'HTTP_500')
                    self.assertEqual(env.query('SELECT count(*)::text FROM public.board_membership '
                        f'WHERE board_id={board} AND user_id={target};'), '0')
                finally:
                    retire('false')
                api.request('POST', f'/api/boards/{board}/memberships',
                            {'userId': target, 'role': 'editor', 'canComment': True})
            finally:
                # Fresh environment reads the durable checkpoint, as after a host crash.
                recover_checkpoints(replace(options, resume=options.output))
            self.assertFalse(env.resources.lock.exists())
            self.assertEqual(env.query('SELECT count(*)::text FROM public.user_account '
                                      f'WHERE id IN ({actor},{target});'), '0')
            self.assertEqual(env.query('SELECT count(*)::text FROM public.list '
                                      f"WHERE id={int(created_list['id'])};"), '0')
            for table in counts:
                self.assertEqual(env.query(f'SELECT count(*)::text FROM public."{table}" t '
                    'JOIN data_control.resources r ON t.id=r.row_id '
                    f"WHERE r.run_id='{owner}' AND r.table_name='{table}';"), '0', table)
            with self.assertRaises(IntegrationError) as stale:
                api.request('POST', f'/api/boards/{board}/lists', {
                    'position': 999999, 'name': name, 'isCollapsed': False})
            self.assertEqual(stale.exception.code, 'HTTP_403')
