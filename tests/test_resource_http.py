import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest import TestCase
from unittest.mock import Mock, patch
from types import SimpleNamespace
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from uuid import uuid4

from cli import parse_options
from contracts.data_plan import plan_hash
from runtime.resource_http import resource_server
from runtime.stage_four import dispatch_plan
from runtime.resource_service import ResourceService
from tests.test_resource_service import Database, document


class ResourceHTTPTests(TestCase):
    def test_client_uses_published_paths_and_rejects_another_origin(self):
        from runtime.resource_client import ResourceClient, ResourceAPIError
        with TemporaryDirectory() as directory:
            connection = Path(directory) / 'connection.json'
            base = 'http://127.0.0.1:8765'
            connection.write_text(json.dumps({'base_url': base, 'token': 'test', 'plan_url': base + '/manifest'}),
                                  encoding='utf-8')
            client = ResourceClient(connection)
            scenario = {'document_id': 'sample', 'auxiliary_api': {
                'setup': {'method': 'POST', 'url': '/documents/sample/setup'},
                'teardown': {'method': 'POST', 'url': 'http://127.0.0.1:8766/resource/release'},
            }}
            with patch.object(client, '_request', return_value={'version': 2, 'documents': [scenario]}) as request:
                with self.assertRaises(ResourceAPIError) as error:
                    client.plan()
            self.assertEqual(error.exception.payload['error'], 'INVALID_RESOURCE_ENDPOINT')
            request.assert_called_once_with('/manifest')

    def test_group_setup_heartbeat_and_cleanup_share_one_reservation(self):
        from runtime.resource_client import ResourceClient, ResourceAPIError
        with TemporaryDirectory() as directory:
            root = Path(directory)
            first, second, outsider = [document(root) for _ in range(3)]
            group, request = str(uuid4()), str(uuid4())
            group_plan = {'setupSql': 'private SQL', 'testData': {
                item['document_id']: {'own': number} for number, item in enumerate((first, second))}}
            for item in first, second:
                item.update(group_plan=group_plan, sql_plan={'group_id': group, 'group_hash': plan_hash(group_plan),
                            'testData': group_plan['testData'][item['document_id']]})
            second['resources']['setup_tags'] = ['card']
            outsider['resources']['stable_tags'] = ['card']
            database = Database()
            database.activate_group, database.deactivate_group, database.check_application_lock = Mock(), Mock(), Mock()
            service = ResourceService([first, second, outsider], database, root / 'leases')
            server = resource_server(service, 0, 'group-test')
            thread = Thread(target=server.serve_forever)
            thread.start()
            connection = root / 'connection.json'
            connection.write_text(json.dumps({'base_url': 'http://127.0.0.1:' + str(server.server_port),
                                               'token': 'group-test'}), encoding='utf-8')
            try:
                client = ResourceClient(connection)
                public = client.plan()
                self.assertNotIn('private SQL', json.dumps(public))
                self.assertNotIn('testData', json.dumps(public))
                self.assertEqual(public, service.public_plan())
                a, b, independent = public['documents']
                self.assertNotIn('auxiliary_api', independent)
                self.assertEqual(a['auxiliary_api'], b['auxiliary_api'])
                self.assertEqual(set(a['auxiliary_api']), {'setup', 'teardown'})
                self.assertNotIn('groups', public)
                dispatch = dispatch_plan(public)
                self.assertEqual(dispatch['batches'], [{'groups': [group], 'documents': []},
                                                       {'groups': [], 'documents': [outsider['document_id']]}])
                self.assertEqual(dispatch['groups'][group]['members'],
                                 [first['document_id'], second['document_id']])
                with self.assertRaises(ResourceAPIError) as rejected:
                    client.setup(first['document_id'], str(uuid4()))
                self.assertEqual(rejected.exception.status, 404)
                lease = client.setup(group, request, group=True)
                self.assertEqual(lease, client.setup(group, request, group=True))
                self.assertEqual(len({entry['lease_id'] for entry in lease['members'].values()}), 2)
                self.assertEqual([entry['test_data'] for entry in lease['members'].values()], [{'own': 0}, {'own': 1}])
                self.assertEqual(database.setups, [request])
                database.activate_group.assert_called_once()
                self.assertEqual(client.heartbeat(group, request)['status'], 'ACTIVE')
                self.assertIn('last_heartbeat', service.running[group])
                with self.assertRaises(ResourceAPIError) as busy:
                    client.setup(outsider['document_id'], str(uuid4()))
                self.assertEqual(busy.exception.payload['error'], 'RESOURCE_BUSY')
                with self.assertRaises(ResourceAPIError) as stopped:
                    client.teardown(group, request, browser_stopped=False, group=True)
                self.assertEqual(stopped.exception.payload['error'], 'BROWSER_STOP_NOT_CONFIRMED')
                database.deactivate_group.assert_not_called()
                with self.assertRaises(ResourceAPIError) as dirty:
                    client.setup(outsider['document_id'], str(uuid4()))
                self.assertEqual(dirty.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
                for _ in range(2):
                    self.assertEqual(client.teardown(group, request, browser_stopped=True, group=True)['status'], 'CLEAN')
                database.deactivate_group.assert_called_once()
                self.assertEqual(database.cleanups, [request])
                self.assertEqual(client.setup(outsider['document_id'], str(uuid4()))['status'], 'ACTIVE')
            finally:
                server.shutdown()
                thread.join(3)
                server.server_close()

    def test_dirty_cleanup_blocks_conflicting_document_over_http_until_clean(self):
        from runtime.resource_client import ResourceClient, ResourceAPIError
        from exceptions import CleanupStoppedError
        with TemporaryDirectory() as directory:
            root = Path(directory)
            first, second = document(root), document(root)
            first['resources']['exclusive_tags'] = ['board']
            database = Database()
            database.teardown = Mock(side_effect=CleanupStoppedError({'sqlstate': '23514'}))
            service = ResourceService([first, second], database, root / 'leases')
            server = resource_server(service, 0, 'dirty-test')
            thread = Thread(target=server.serve_forever)
            thread.start()
            connection = root / 'connection.json'
            connection.write_text(json.dumps({'base_url': 'http://127.0.0.1:' + str(server.server_port),
                                               'token': 'dirty-test'}), encoding='utf-8')
            try:
                client = ResourceClient(connection)
                lease = client.setup(first['document_id'], str(uuid4()))
                with self.assertRaises(ResourceAPIError) as failed:
                    client.teardown(first['document_id'], lease['lease_id'], browser_stopped=True)
                self.assertEqual(failed.exception.status, 503)
                self.assertEqual(failed.exception.payload['cleanup_details'], {'sqlstate': '23514'})
                with self.assertRaises(ResourceAPIError) as blocked:
                    client.setup(second['document_id'], str(uuid4()))
                self.assertEqual(blocked.exception.status, 409)
                self.assertEqual(blocked.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
                database.teardown.side_effect = None
                client.teardown(first['document_id'], lease['lease_id'], browser_stopped=True)
                self.assertEqual(client.setup(second['document_id'], str(uuid4()))['status'], 'ACTIVE')
            finally:
                server.shutdown()
                thread.join(3)
                server.server_close()

    def test_rolled_back_setup_keeps_422_over_http_without_reexecuting(self):
        from runtime.resource_client import ResourceClient, ResourceAPIError
        with TemporaryDirectory() as directory:
            root = Path(directory)
            item, database = document(root), Database()
            database.setup = Mock(return_value={'ok': False, 'rolled_back': True})
            service = ResourceService([item], database, root / 'leases')
            server = resource_server(service, 0, 'rollback-test')
            thread = Thread(target=server.serve_forever)
            thread.start()
            connection = root / 'connection.json'
            connection.write_text(json.dumps({'base_url': 'http://127.0.0.1:' + str(server.server_port),
                                               'token': 'rollback-test'}), encoding='utf-8')
            try:
                client = ResourceClient(connection)
                request = str(uuid4())
                for _ in range(2):
                    with self.assertRaises(ResourceAPIError) as error:
                        client.setup(item['document_id'], request)
                    self.assertEqual(error.exception.status, 422)
                    self.assertEqual(error.exception.payload['error'], 'SETUP_ROLLED_BACK')
                self.assertEqual(database.setup.call_count, 1)
                self.assertFalse(service.running)
                self.assertEqual(client.teardown(item['document_id'], request, browser_stopped=True)['status'], 'CLEAN')
            finally:
                server.shutdown()
                thread.join(3)
                server.server_close()

    def test_stage_four_client_uses_authenticated_resource_apis(self):
        from runtime.resource_client import ResourceClient
        with TemporaryDirectory() as directory:
            root = Path(directory)
            item = document(root)
            service = ResourceService([item], Database(), root / 'leases')
            server = resource_server(service, 0, 'client-secret')
            thread = Thread(target=server.serve_forever)
            thread.start()
            path = root / 'connection.json'
            path.write_text(json.dumps({'base_url': 'http://127.0.0.1:' + str(server.server_port),
                                        'token': 'client-secret'}), encoding='utf-8')
            try:
                client = ResourceClient(path)
                self.assertEqual(len(client.plan()['documents']), 1)
                lease = client.setup(item['document_id'], str(uuid4()))
                self.assertEqual(lease['status'], 'ACTIVE')
                self.assertEqual(client.teardown(item['document_id'], lease['lease_id'],
                                                browser_stopped=True)['status'], 'CLEAN')
            finally:
                server.shutdown()
                thread.join(3)
                server.server_close()

    def test_uncertain_start_retains_reservation_and_does_not_remove_another_connection(self):
        from runtime.resource_http import serve
        with TemporaryDirectory() as directory:
            root = Path(directory)
            connection = root / 'connection.json'
            connection.write_text(json.dumps({'token': 'other-service-token'}), encoding='utf-8')
            database = Mock(reserved=True)
            database.batch_id = str(uuid4())
            database.start.side_effect = TimeoutError('unknown batch commit')
            with patch('runtime.resource_http.ResourceDatabase', return_value=database), \
                    patch('runtime.resource_http.load_plan', return_value=[]), \
                    patch('runtime.resource_http.ResourceService') as service, \
                    patch('runtime.resource_http.resource_server'):
                service.return_value.running = {}
                self.assertEqual(serve(SimpleNamespace(source=root / 'plan.json', runtime=None,
                                                       state_dir=root, port=0)), 1)
            database.close.assert_not_called()
            self.assertTrue(connection.exists())

    def test_cli_serve_has_separate_options(self):
        with TemporaryDirectory() as directory:
            plan = Path(directory) / 'plan.json'
            plan.write_text('{}', encoding='utf-8')
            options = parse_options(['serve', str(plan), '--port', '0'])
            self.assertEqual(options.command, 'serve')
            self.assertEqual(options.port, 0)

    def test_authenticated_http_plan_setup_conflict_teardown_and_stale_lease(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            item = document(root)
            service = ResourceService([item], Database(), root / 'leases')
            server = resource_server(service, 0, 'secret')
            thread = Thread(target=server.serve_forever)
            thread.start()
            base = 'http://127.0.0.1:' + str(server.server_port)
            def call(path, body=None, token='secret'):
                request = Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                                  headers={'Authorization': 'Bearer ' + token, 'Content-Type': 'application/json'})
                try:
                    with urlopen(request, timeout=3) as response:
                        return response.status, json.load(response)
                except HTTPError as error:
                    return error.code, json.load(error)
            try:
                self.assertEqual(call('/plan', token='wrong')[0], 403)
                status, plan = call('/plan')
                self.assertEqual(status, 200)
                self.assertNotIn('sql_plan', json.dumps(plan))
                self.assertNotIn('conflicts_with', json.dumps(plan))
                setup = '/documents/' + item['document_id'] + '/setup'
                teardown = setup.replace('/setup', '/teardown')
                self.assertEqual(call(setup, {'setupSql': 'DELETE everything'})[0], 400)
                request_id = str(uuid4())
                status, lease = call(setup, {'request_id': request_id})
                self.assertEqual(status, 200)
                self.assertEqual(call(setup, {'request_id': request_id})[1], lease)
                busy_status, busy_body = call(setup, {'request_id': str(uuid4())})
                self.assertEqual(busy_status, 409)
                self.assertEqual(busy_body, {'error': 'RESOURCE_BUSY'})
                self.assertEqual(call(teardown, {'lease_id': lease['lease_id'], 'browser_stopped': False})[0], 409)
                self.assertEqual(call(teardown, {'lease_id': lease['lease_id'], 'browser_stopped': True})[0], 200)
            finally:
                server.shutdown()
                thread.join(3)
                server.server_close()
