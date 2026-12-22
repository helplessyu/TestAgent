from tempfile import gettempdir
"""Real CRUD lifecycle probes. Never delegate test actions or SQL to a model."""
import os
from pathlib import Path
from unittest import TestCase, skipUnless
from unittest.mock import patch
from uuid import uuid4

from adapters.fourgaboards.sandbox import DocumentSandbox
from runtime.state_store import write_json
from exceptions import IntegrationError
from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.application_api import ApplicationAPI


@skipUnless(os.environ.get('E2E_CASE_DATA_INTEGRATION') == '1', 'Opt-in real application and DB; models blocked')
class LiveCaseDataTests(TestCase):
    def login(self, env):
        app = env.ensure()['app']
        public = ApplicationAPI('4gaBoards', app['baseUrl'])
        token = public.request('POST', '/api/access-tokens', {
            'emailOrUsername': app['username'], 'password': app['password']})['item']
        return ApplicationAPI('4gaBoards', app['baseUrl'], {'Authorization': 'Bearer ' + token})

    def test_create_delete_update_use_fresh_targets_and_reclaim_every_case(self):
        with patch('tools.model_client.ModelClient.__init__', side_effect=AssertionError('Models forbidden')):
            env = DirectEnvironment()
            run_id = str(uuid4())
            directory = Path(gettempdir()).resolve() / ('case-data-smoke-' + run_id)
            directory.mkdir(parents=True)
            root = RunContext(run_id, 'case-data-smoke', directory)
            sandbox = DocumentSandbox(env, root)
            projects, cards, outcomes = [], [], []
            try:
                sandbox.open()
                for operation in ('create', 'delete', 'update'):
                    case_dir = directory / operation
                    case_dir.mkdir()
                    context = RunContext(str(uuid4()), operation, case_dir, lease_id=run_id)
                    target = sandbox.open_case(context)
                    projects.append(target['project_id'])
                    try:
                        api = self.login(env)
                        outcome = {'operation': operation, 'run_id': context.run_id, 'status': 'PASS'}
                        card = env.query('SELECT min(id)::text FROM public.card WHERE list_id=' + target['list_id'])
                        self.assertIsNotNone(card)
                        if operation == 'delete':
                            try:
                                api.request('DELETE', '/api/cards/' + card)
                            except IntegrationError as error:
                                outcome.update(status='FAIL', error=error.code)
                            outcome['remaining_after_api'] = int(env.query(
                                'SELECT count(*)::text FROM public.card WHERE id=' + card))
                            if outcome['status'] == 'PASS':
                                self.assertEqual(outcome['remaining_after_api'], 0)
                        elif operation == 'update':
                            api.request('PATCH', '/api/cards/' + card, {'name': 'Edited without UUID'})
                            self.assertEqual(env.query('SELECT name FROM public.card WHERE id=' + card), 'Edited without UUID')
                        cards.append(str(card))
                        outcomes.append(outcome)
                        write_json(outcome, case_dir / 'business-outcome.json')
                    finally:
                        sandbox.finish_case()
                    self.assertEqual(env.query('SELECT count(*)::text FROM public.project WHERE id=' + target['project_id']), '0')
                    self.assertEqual(env.query('SELECT count(*)::text FROM public.card WHERE id=' + str(card)), '0')
                    self.assertEqual(env.stats(context.run_id)['ownedRows'], 0)
                    self.assertEqual(env.resources.lease_run, run_id)
            finally:
                sandbox.close()
            self.assertEqual(len(set(projects)), 3)
            self.assertEqual(len(set(cards)), 3)
            self.assertFalse(env.resources.lock.exists())
            self.assertEqual(env.stats(run_id)['ownedRows'], 0)
            write_json({'lifecycle_status': 'PASS', 'business_outcomes': outcomes}, directory / 'summary.json')
            print('CRUD lifecycle evidence: ' + str(directory), flush=True)
