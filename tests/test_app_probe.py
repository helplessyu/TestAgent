import json
import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from uuid import uuid4

from schemas import RunContext
from exceptions import IntegrationError


OWNER = '042c1699-6cd4-4e5d-a811-9417706eb649'
CASE = 'b31ae4e1-0ede-4577-84e1-18e57ac0643c'


class AppProbeTests(unittest.TestCase):
    def setUp(self):
        from tools.app_probe import ApplicationProbe
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = RunContext(CASE, 'case#1', Path(self.tmp.name), lease_id=OWNER)
        self.env = Mock()
        self.env.ensure.return_value = {'app': {'baseUrl': 'http://localhost:1337',
            'username': 'case-actor', 'password': 'private-password'},
            'worker': {'sandbox': True, 'user_id': '10'}}
        self.env.case_account = {'user_id': '10', 'password': 'private-password'}
        self.env.resources.browser_owner_token.return_value = 'private-owner-token'
        self.probe = ApplicationProbe(self.env, self.context)

    def test_catalog_is_read_only_and_documents_distinct_operations(self):
        result = self.probe.run({'action': 'catalog'})
        self.assertTrue(result['ok'])
        self.assertIn('card', result['data'])
        self.assertIn('update', result['data']['card'])
        self.env.query.assert_not_called()
        self.env.resources.verify_parallel_target.assert_not_called()

    def test_catalog_optional_resource_filters_directory_and_history_without_io(self):
        self.probe.record['requests'] = [
            {'arguments': {'action': 'create', 'resource': resource, 'id': '42'}, 'status': 'PASS'}
            for resource in ('card', 'list')]
        for resource, other in [('card', 'list'), ('list', 'card')]:
            result = self.probe.run({'action': 'catalog', 'resource': resource})
            self.assertTrue(result['ok'], result)
            self.assertIn(resource, result['data'])
            self.assertNotIn(other, result['data'])
            self.assertEqual([r['arguments']['resource'] for r in result['data']['previous_requests']], [resource])
        self.assertIn('list', self.probe.run({'action': 'catalog'})['data'])
        self.env.query.assert_not_called()
        self.env.resources.verify_parallel_target.assert_not_called()

    def test_parameter_rejections_include_valid_operation_examples(self):
        invalid = [None, {'action': []}, {'action': 'catalog', 'resource': {}}, {'action': 'catalog', 'resource': None},
            {'action': 'catalog', 'resource': 'unknown'}, {'action': 'catalog', 'id': '42'},
            {'action': 'create', 'resource': 'list', 'id': '42', 'values': {'name': 'missing fields'}},
            {'action': 'update', 'resource': 'card', 'id': '42', 'values': {'listId': '43'}},
            {'action': 'delete', 'resource': 'card', 'id': '../42'},
            {'action': 'observe', 'table': 'card;DROP', 'id': '42'}]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError) as rejected:
                self.probe.validate(args)
            message = str(rejected.exception)
            self.assertIn('正确调用示例', message)
            examples = json.loads(message.split('正确调用示例：', 1)[1])
            for example in examples:
                self.probe.validate(example)
        self.env.query.assert_not_called()

    def test_runtime_parameter_rejection_includes_example_but_uncertain_keeps_stop_instruction(self):
        self.env.query.return_value = 'false'
        rejected = self.probe.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertEqual(rejected['error']['code'], 'PROBE_REJECTED')
        self.assertIn('正确调用示例', rejected['error']['message'])
        self.probe.record['requests'].append({'arguments': {'action': 'delete', 'resource': 'card', 'id': '42'},
                                             'status': 'UNCERTAIN'})
        result = self.probe.run({'action': 'catalog', 'resource': 'list'})
        self.assertTrue(result['ok'])
        self.assertIn('立即返回', result['data']['instruction'])

    def test_rejects_arbitrary_routes_fields_and_invalid_ids(self):
        for args in [
            {'action': 'create', 'resource': 'user_account', 'id': '1', 'values': {'name': 'x'}},
            {'action': 'update', 'resource': 'card', 'id': '../1', 'values': {'name': 'x'}},
            {'action': 'update', 'resource': 'card', 'id': '1', 'values': {'createdById': '2'}},
            {'action': 'delete', 'resource': 'card', 'id': '1', 'url': 'https://evil.test'},
            {'action': 'create', 'resource': 'card', 'id': '1', 'values': {'name': 'x', 'listId': '9'}},
        ]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.probe.validate(args)

    def test_ownership_sql_is_scoped_and_rejects_old_or_deleted_rows(self):
        self.env.query.return_value = 'false'
        with self.assertRaises(ValueError):
            self.probe._owned('card', '42')
        sql = self.env.query.call_args.args[0]
        for fragment in (OWNER, CASE, 'NOT r.retired', 'public."card"', '42'):
            self.assertIn(fragment, sql)

    def test_target_and_move_destination_are_checked_before_authentication(self):
        with patch.object(self.probe, '_owned', side_effect=[None, ValueError('not owned')]) as owned, \
                patch('tools.app_probe.ApplicationAPI') as api:
            result = self.probe.run({'action': 'update', 'resource': 'card', 'id': '42',
                                     'values': {'listId': '999', 'position': 1}})
        self.assertFalse(result['ok'])
        api.assert_not_called()
        self.assertEqual(owned.call_args.args, ('card', '42'))

    def test_create_update_delete_return_actual_observations_and_private_auth(self):
        for action, values, expected_method, expected_path in [
            ('create', {'name': 'probe', 'position': 1}, 'POST', '/api/lists/42/cards'),
            ('update', {'name': 'changed'}, 'PATCH', '/api/cards/42'),
            ('delete', None, 'DELETE', '/api/cards/42'),
        ]:
            with self.subTest(action=action), TemporaryDirectory() as directory:
                from tools.app_probe import ApplicationProbe
                probe = ApplicationProbe(self.env, RunContext(CASE, 'case#1', Path(directory), lease_id=OWNER))
                public, api = Mock(), Mock()
                public.request.return_value = {'item': 'private-access-token'}
                api.request.return_value = {'item': {'id': '42', 'name': 'probe'}}
                args = {'action': action, 'resource': 'card', 'id': '42'}
                if values is not None:
                    args['values'] = values
                with patch('tools.app_probe.ApplicationAPI', side_effect=[public, api]) as factory, \
                        patch.object(probe, '_owned'), \
                        patch.object(probe, '_registry', side_effect=[set(), {('action', '55')}]), \
                        patch.object(probe, '_row', return_value={'type': 'realEvent', 'data': {'actual': True}}):
                    result = probe.run(args)
                self.assertTrue(result['ok'], result)
                self.assertNotIn('response', result['data'])
                self.assertNotIn('target_before', result['data'])
                self.assertIn('response', json.loads((Path(directory) / 'app-probe.json').read_text())['requests'][0]['result'])
                self.assertEqual(result['data']['new_records'][0]['row']['type'], 'realEvent')
                api.request.assert_any_call(expected_method, expected_path, values)
                self.assertEqual(factory.call_args_list[0].kwargs['headers']['Cookie'],
                                 'e2eRopeOwner=private-owner-token')
                self.assertEqual(factory.call_args_list[1].kwargs['headers']['Authorization'],
                                 'Bearer private-access-token')
                text = json.dumps(result) + (Path(directory) / 'app-probe.json').read_text()
                for secret in ('private-password', 'private-owner-token', 'private-access-token'):
                    self.assertNotIn(secret, text)

    def test_uncertain_mutation_blocks_retries_across_generator_sessions(self):
        from tools.app_probe import ApplicationProbe
        public, api = Mock(), Mock()
        public.request.return_value = {'item': 'private-access-token'}
        api.request.side_effect = IntegrationError('4gaBoards', 'NETWORK_ERROR')
        with patch('tools.app_probe.ApplicationAPI', side_effect=[public, api]), \
                patch.object(self.probe, '_owned'), patch.object(self.probe, '_registry', return_value=set()), \
                patch.object(self.probe, '_row', return_value={}):
            failed = self.probe.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertFalse(failed['ok'])
        again = ApplicationProbe(self.env, self.context)
        with patch('tools.app_probe.ApplicationAPI') as transport:
            blocked = again.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertFalse(blocked['ok'])
        transport.assert_not_called()
        self.assertEqual(again.run({'action': 'catalog'})['ok'], True)

    def test_session_records_are_never_exposed(self):
        self.assertEqual(self.probe._row('session', '42'), {'omitted': 'authentication data'})
        self.env.query.assert_not_called()

    def test_compact_reply_keeps_activity_format_and_nested_null_without_session_or_snapshots(self):
        business = {'title': None, 'items': [None, {'previous': None}], 'empty': {}}
        evidence = {'response': {'item': {'id': '42', 'description': 'x' * 2000}},
            'target_before': None, 'target_after': {'id': '42', 'name': 'large snapshot'},
            'new_records': [{'table': 'session', 'id': '10', 'row': {'omitted': 'authentication data'}},
                {'table': 'action', 'id': '55', 'row': {'type': 'realEvent', 'scope': 'card',
                    'data': business, 'card_id': '42', 'deleted_at': None, 'created_at': '2026-11-26'}},
                {'table': 'archive', 'id': '56', 'row': {'original_record': {'large': 'x' * 2000}}}],
            'additional_records': []}
        result = self.probe._compact(evidence, {'action': 'create', 'resource': 'card', 'id': '1'})
        self.assertEqual(result['target']['id'], '42')
        self.assertEqual(result['new_records'][0]['row']['data'], business)
        self.assertEqual(result['new_records'][0]['row']['scope'], 'card')
        self.assertFalse(any(row['table'] == 'session' for row in result['new_records']))
        for field in ('response', 'target_before', 'target_after', 'additional_records'):
            self.assertNotIn(field, result)
        self.assertNotIn('created_at', result['new_records'][0]['row'])
        self.assertLess(len(json.dumps(result)), len(json.dumps(evidence)) / 3)

    def test_uncertain_reply_explicitly_requests_final_fail_without_more_tools(self):
        self.probe.record['requests'].append({'arguments': {'action': 'delete', 'resource': 'card', 'id': '42'},
                                            'status': 'UNCERTAIN'})
        result = self.probe.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertEqual(result['error']['code'], 'PROBE_UNCERTAIN')
        self.assertIn('停止调用', result['error']['message'])
        self.assertIn('立即返回', result['error']['message'])
        self.assertIn('"status":"FAIL"', result['error']['message'])

    def test_malformed_success_response_stays_uncertain_and_blocks_the_next_write(self):
        from tools.app_probe import ApplicationProbe
        for response in [None, [], 'unexpected', {'item': None}, {'item': []}, {'item': {}}]:
            with self.subTest(response=response), TemporaryDirectory() as directory:
                probe = ApplicationProbe(self.env, RunContext(CASE, 'case#1', Path(directory), lease_id=OWNER))
                public, api = Mock(), Mock()
                public.request.return_value = {'item': 'private-access-token'}
                api.request.return_value = response
                with patch('tools.app_probe.ApplicationAPI', side_effect=[public, api]), \
                        patch.object(probe, '_owned'), patch.object(probe, '_registry', return_value=set()), \
                        patch.object(probe, '_row', return_value={}):
                    result = probe.run({'action': 'create', 'resource': 'card', 'id': '42',
                                        'values': {'name': 'probe', 'position': 1}})
                self.assertEqual(result['error']['code'], 'PROBE_UNCERTAIN')
                self.assertTrue(probe.unsettled)
                restored = ApplicationProbe(self.env, probe.context)
                with patch('tools.app_probe.ApplicationAPI') as transport:
                    self.assertFalse(restored.run({'action': 'delete', 'resource': 'card', 'id': '42'})['ok'])
                transport.assert_not_called()

    def test_move_destination_is_checked_after_owned_actor_and_target(self):
        with patch.object(self.probe, '_owned', side_effect=[None, None, ValueError('other case')]) as owned, \
                patch('tools.app_probe.ApplicationAPI') as api:
            result = self.probe.run({'action': 'update', 'resource': 'card', 'id': '42',
                                     'values': {'listId': '999', 'position': 1}})
        self.assertFalse(result['ok'])
        self.assertEqual(owned.call_args.args, ('list', '999'))
        api.assert_not_called()

    def test_existing_shared_actor_and_restricted_scopes_cannot_probe(self):
        self.env.ensure.return_value['worker']['sandbox'] = False
        with patch('tools.app_probe.ApplicationAPI') as api:
            result = self.probe.run({'action': 'delete', 'resource': 'list', 'id': '42'})
        self.assertFalse(result['ok'])
        api.assert_not_called()

    def test_started_request_survives_restart_and_blocks_mutations(self):
        from tools.app_probe import ApplicationProbe
        self.probe.record['requests'].append({'arguments': {'action': 'delete', 'resource': 'card', 'id': '42'},
                                               'status': 'STARTED'})
        self.probe.path.write_text(json.dumps(self.probe.record), encoding='utf-8')
        restored = ApplicationProbe(self.env, self.context)
        self.assertTrue(restored.unsettled)
        with patch('tools.app_probe.ApplicationAPI') as api:
            self.assertFalse(restored.run({'action': 'delete', 'resource': 'card', 'id': '42'})['ok'])
        api.assert_not_called()
        self.assertEqual(restored.run({'action': 'catalog'})['data']['previous_requests'][0]['status'], 'STARTED')

    def test_catalog_exposes_failure_evidence_to_a_fresh_planning_session(self):
        from tools.app_probe import ApplicationProbe
        self.probe.record['requests'].append({'arguments': {'action': 'delete', 'resource': 'card', 'id': '42'},
            'status': 'UNCERTAIN', 'phase': 'operation', 'error_code': 'HTTP_500',
            'observed_after_failure': {'target_after': None,
                'new_records': [{'table': 'archive', 'id': '43', 'row': {'original_record': {'id': '42'}}}]}})
        self.probe.path.write_text(json.dumps(self.probe.record), encoding='utf-8')
        history = ApplicationProbe(self.env, self.context).run({'action': 'catalog'})['data']['previous_requests']
        self.assertEqual(history[0]['cause'], 'HTTP_500')
        self.assertEqual(history[0]['records'], [{'table': 'archive', 'id': '43'}])
        self.assertNotIn('target_after', history[0])

    def test_journal_failure_after_success_blocks_further_writes_in_same_session(self):
        public, api = Mock(), Mock()
        public.request.return_value = {'item': 'private-access-token'}
        api.request.return_value = {'item': {'id': '42'}}
        with patch('tools.app_probe.ApplicationAPI', side_effect=[public, api]), \
                patch.object(self.probe, '_owned'), patch.object(self.probe, '_registry', return_value=set()), \
                patch.object(self.probe, '_row', return_value={}), \
                patch('tools.app_probe.write_json', side_effect=[None, OSError('disk full')]):
            with self.assertRaises(OSError):
                self.probe.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertTrue(self.probe.unsettled)
        with patch('tools.app_probe.ApplicationAPI') as transport:
            result = self.probe.run({'action': 'delete', 'resource': 'card', 'id': '42'})
        self.assertFalse(result['ok'])
        transport.assert_not_called()

    def test_restricted_write_scope_rejects_probes_before_transport(self):
        from dataclasses import replace
        from tools.app_probe import ApplicationProbe
        scoped = ApplicationProbe(self.env, replace(self.context, resource_plan={'writes': []}))
        with patch('tools.app_probe.ApplicationAPI') as api:
            self.assertFalse(scoped.run({'action': 'delete', 'resource': 'card', 'id': '42'})['ok'])
        api.assert_not_called()

    def test_observe_deleted_registered_row_is_empty_and_never_replays_a_write(self):
        self.env.query.return_value = 'true'
        self.env.table_structure.return_value = {'columns': [{'name': 'id', 'type': 'int8'}]}
        self.env.case_data.sample_rows.return_value = []
        with patch('tools.app_probe.ApplicationAPI') as api:
            result = self.probe.run({'action': 'observe', 'table': 'card', 'id': '42'})
        self.assertEqual(result, {'ok': True, 'data': None})
        api.assert_not_called()


@unittest.skipUnless(os.environ.get('E2E_APP_PROBE_INTEGRATION') == '1', 'Opt-in real application probe')
class LiveAppProbeTests(unittest.TestCase):
    def test_api_formats_and_case_cleanup_without_a_model(self):
        from config import _settings
        from runtime.document_sandbox import DocumentSandbox
        from tools.app_probe import ApplicationProbe
        from tools.direct_environment import DirectEnvironment
        key = _settings()['E2E_ROPE_SIGNING_KEY']
        env = DirectEnvironment(signing_key=key)
        with TemporaryDirectory() as directory:
            root = Path(directory)
            owner = str(uuid4())
            sandbox = DocumentSandbox(env, RunContext(owner, 'probe-live', root))
            sandbox.open()
            context = RunContext(str(uuid4()), 'probe-live#1', root, lease_id=owner)
            try:
                target = sandbox.open_case(context)
                probe = ApplicationProbe(env, context)
                def invoke(action, resource, row_id, values=None):
                    args = {'action': action, 'resource': resource, 'id': row_id}
                    if values is not None:
                        args['values'] = values
                    result = probe.run(args)
                    self.assertTrue(result['ok'], result)
                    return result['data']
                created_list = invoke('create', 'list', target['board_id'], {
                    'name': 'Probe list', 'position': 500000, 'isCollapsed': False})
                list_id = created_list['target']['id']
                created = invoke('create', 'card', list_id, {'name': 'Probe card', 'position': 65535})
                card_id = created['target']['id']
                changed = invoke('update', 'card', card_id, {'name': 'Changed probe card'})
                invoke('update', 'list', list_id, {'name': 'Changed probe list'})
                # These formats come from the live application, never a generator template.
                types = {row['row']['type'] for result in (created, changed)
                         for row in result['new_records'] if row['table'] == 'action' and row['row']}
                self.assertTrue({'cardCreate', 'cardUpdate'} <= types, types)
                deleted = probe.run({'action': 'delete', 'resource': 'card', 'id': card_id})
                if deleted['ok']:
                    self.assertTrue(any(row['table'] == 'action' and row['row'].get('type') == 'cardDelete'
                                        for row in deleted['data']['new_records']))
                    deleted_list = probe.run({'action': 'delete', 'resource': 'list', 'id': list_id})
                    if not deleted_list['ok']:
                        self.assertEqual(deleted_list['error']['cause'], 'HTTP_500')
                        self.assertTrue(probe.unsettled)
                else:
                    # This installed app deletes the card, then violates fk_action_card while creating its activity.
                    self.assertEqual(deleted['error']['cause'], 'HTTP_500')
                    self.assertEqual(deleted['error']['phase'], 'operation')
                    self.assertFalse(deleted['observations']['target']['exists'])
                    self.assertTrue(probe.unsettled)
                    self.assertFalse(probe.run({'action': 'delete', 'resource': 'list', 'id': list_id})['ok'])
                registry = probe._registry()
                # A failed card deletion blocks further writes in that case. Probe list deletion in a fresh case.
                sandbox.finish_case()
                list_context = RunContext(str(uuid4()), 'probe-live#2', root / 'list-delete', lease_id=owner)
                target = sandbox.open_case(list_context)
                probe = ApplicationProbe(env, list_context)
                created_list = invoke('create', 'list', target['board_id'], {
                    'name': 'Delete probe list', 'position': 500000, 'isCollapsed': False})
                list_id = created_list['target']['id']
                deleted_list = probe.run({'action': 'delete', 'resource': 'list', 'id': list_id})
                if deleted_list['ok']:
                    self.assertFalse(deleted_list['data']['target']['exists'])
                else:
                    self.assertEqual(deleted_list['error']['cause'], 'HTTP_500')
                    self.assertTrue(probe.unsettled)
                    self.assertIsNotNone(deleted_list['observations'])
                registry |= probe._registry()
            finally:
                sandbox.close()
            self.assertFalse(env.resources.lock.exists())
            self.assertEqual(env.stats(context.run_id, lease_id=owner)['ownedRows'], 0)
            self.assertEqual(env.query("SELECT count(*)::text FROM e2e_rope.resources WHERE run_id='"
                                      + owner + "'::uuid AND NOT retired;"), '0')
            for table, row_id in registry:
                self.assertEqual(env.query(f'SELECT count(*)::text FROM public."{table}" WHERE id={row_id};'), '0')


if __name__ == '__main__':
    unittest.main()
