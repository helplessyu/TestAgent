import copy
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

from contracts.data_plan import plan_hash
from contracts.document_scope import DOCUMENT_PLAN_FIELDS
from runtime.resource_locks import conflicts, tag_resources
from runtime.resource_service import ResourceService, ServiceError, load_plan
from exceptions import CleanupStoppedError


def document(root, zone='10'):
    source = root / (str(uuid4()) + '.md')
    source.write_text('# Demo\n功能点编码：case\n## 前置条件\n已登录\n## 用例列表\n'
                      '### 验证列表\n步骤：\n打开列表\n预期：\n可见\n', encoding='utf-8')
    item = {'document_id': str(uuid4()), 'status': 'PLANNED', 'source_path': str(source),
            'source_hash': sha256(source.read_bytes()).hexdigest(), 'case_ids': ['case#1'],
            'analysis': {'resource_intent': [{'key': 'board', 'case_ids': ['case#1'], 'kind': 'board', 'binding': True, 'scope': 'ROW',
                         'row_id': zone, 'mode': 'READ', 'requirements': [], 'evidence': 'board ' + zone}],
                         'access': {'unknown': []}, 'scope_phase': 'SQL_AGENT_FINAL'},
            'target_conditions': [{'key': 'board', 'case_ids': ['case#1'], 'kind': 'board', 'binding': True, 'scope': 'ROW',
                         'row_id': zone, 'mode': 'READ', 'requirements': [], 'evidence': 'board ' + zone}],
            'sql_plan': None, 'relation_snapshot': {}, 'platform': 'generic',
            'resources': tag_resources(observed=['board'])}
    item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
    return item


class Database:
    def __init__(self):
        self.setups, self.cleanups = [], []
        self.error = None

    def setup(self, item, context):
        self.setups.append(context.run_id)
        if self.error:
            raise self.error
        return {'ok': True, 'registered_rows': 0}

    def teardown(self, item, context):
        self.cleanups.append(context.run_id)
        if self.error:
            raise self.error


class ResourceServiceTests(TestCase):
    def test_old_row_plan_requires_regeneration_even_with_a_matching_hash(self):
        item = document(self.root)
        item['resources'] = {'exclusive': False, 'reads': ['row:board:10'], 'writes': []}
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'legacy-plan.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '业务 Tag.*重新预处理'):
            load_plan(path)

    def test_pagination_waits_until_last_account_fixture_is_clean(self):
        docs = [document(self.root) for _ in range(3)]
        for item in docs[:2]:
            item['resources'] = tag_resources(setup=['user_account'], cleanup=['user_account'], runtime=['board'])
        docs[2]['resources'] = tag_resources(stable=['user_account'])
        service = ResourceService(docs, self.db, self.root / 'pagination')
        readers = [service.setup(item['document_id'], str(uuid4())) for item in docs[:2]]
        request = str(uuid4())
        for item, lease in zip(docs, readers):
            with self.assertRaises(ServiceError) as busy:
                service.setup(docs[2]['document_id'], request)
            self.assertEqual(busy.exception.payload['error'], 'RESOURCE_BUSY')
            self.assertEqual(len(self.db.setups), 2)
            service.teardown(item['document_id'], lease['lease_id'], True)
        self.assertEqual(service.setup(docs[2]['document_id'], request)['status'], 'ACTIVE')

    def test_load_rejects_legacy_target_id_with_reprocessing_instruction(self):
        item = document(self.root)
        for target in item['target_conditions'] + item['analysis']['resource_intent']:
            target['id'] = target.pop('row_id')
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'legacy-target-plan.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'row_id.*重新预处理'):
            load_plan(path)

    def test_load_rejects_scope_not_finalized_by_sql_agent(self):
        item = document(self.root)
        item['analysis'].pop('scope_phase')
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'unfinished-scope.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'SQL Agent 最终 UI 范围'):
            load_plan(path)

    def test_load_rejects_readonly_plans_with_unprotected_business_write_risks(self):
        for access in ({'unknown': ['可能修改状态']},
                       {'unknown': [{'description': '可能写入', 'impact': 'WRITE', 'tables': [], 'reason': '待核验'}]},
                       {'unknown': [{'description': '可能写入', 'impact': 'WRITE', 'tables': ['orders'], 'reason': '待核验'}]},
                       {'unknown': [], 'writes': ['orders']}):
            item = document(self.root)
            item['analysis']['access'] = access
            item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
            path = self.root / 'risk-plan.json'
            path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
            with self.subTest(access=access), self.assertRaisesRegex(ValueError, '未知访问未受保护'):
                load_plan(path)
            item['resources']['exclusive'] = True
            item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
            path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
            self.assertEqual(len(load_plan(path)), 1)

    def test_load_accepts_bounded_side_effect_covered_by_runtime_tag(self):
        item = document(self.root)
        item['platform'] = '4gaboards'
        item['analysis']['access']['unknown'] = [
            {'description': '可能更新账号', 'impact': 'WRITE', 'tables': ['user_account'], 'reason': '待核验'}]
        item['resources']['runtime_tags'] = ['user_account']
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'bounded.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        self.assertEqual(load_plan(path), [item])

    def test_loaded_non_table_state_conflicts_without_matching_a_table(self):
        item = document(self.root)
        state = {'key': 'state.enabled', 'mode': 'require', 'value': False, 'reason': '开关状态'}
        item['analysis']['scene'] = {'shared_states': [state]}
        item['resources'] = tag_resources([state], observed=['board'])
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'states.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        locks = load_plan(path)[0]['resources']
        self.assertTrue(conflicts(locks, tag_resources([dict(state, mode='modify')])))
        self.assertFalse(conflicts(locks, tag_resources(setup=['enabled'])))

    def test_load_rejects_invalid_required_values_even_with_matching_hash(self):
        item = document(self.root)
        path = self.root / 'states.json'
        for value in ([], {}, None, 1.5, '', '  ', ' enabled '):
            item['resources']['required_states'] = {'registration_enabled': value}
            item['analysis']['scene'] = {'shared_states': [
                {'key': 'registration_enabled', 'mode': 'require', 'value': value, 'reason': '注册开关'}]}
            item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
            path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, '共享状态'):
                load_plan(path)

    def test_access_analysis_is_bound_by_plan_hash(self):
        item = document(self.root)
        original_hash = item['plan_hash']
        item['analysis']['access']['unknown'] = ['可能修改状态']
        self.assertNotEqual(original_hash, plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS}))
        path = self.root / 'changed-analysis.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '计划哈希不匹配'):
            load_plan(path)

    def test_loading_legacy_binding_requires_regeneration(self):
        item = document(self.root)
        item['target_conditions'][0]['binding'] = 'EXPLICIT'
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
        path = self.root / 'legacy-plan.json'
        path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [item]}), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, '重新预处理'):
            load_plan(path)

    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.items = [document(self.root), document(self.root)]
        self.items[0]['resources'] = tag_resources(protected=['board'])
        self.db = Database()
        self.service = ResourceService(self.items, self.db, self.root / 'service')

    def setup_doc(self, index=0, request=None):
        return self.service.setup(self.items[index]['document_id'], request or str(uuid4()))

    def test_conflicts_and_clean_teardown_release_only_matching_lease(self):
        result = self.setup_doc()
        with self.assertRaises(ServiceError) as busy:
            self.setup_doc(1)
        self.assertEqual(busy.exception.status, 409)
        with self.assertRaises(ServiceError):
            self.service.teardown(self.items[0]['document_id'], str(uuid4()), True)
        with self.assertRaises(ServiceError):
            self.service.teardown(self.items[0]['document_id'], result['lease_id'], False)
        self.service.teardown(self.items[0]['document_id'], result['lease_id'], True)
        self.setup_doc(1)
        self.assertEqual(len(self.db.cleanups), 1)

    def test_idempotent_setup_and_stale_teardown_cannot_affect_next_run(self):
        request = str(uuid4())
        first = self.setup_doc(request=request)
        self.assertEqual(self.setup_doc(request=request), first)
        self.assertEqual(len(self.db.setups), 1)
        self.service.teardown(self.items[0]['document_id'], first['lease_id'], True)
        self.assertEqual(self.setup_doc(request=request)['status'], 'CLEAN')
        second = self.setup_doc()
        self.assertNotEqual(first['lease_id'], second['lease_id'])
        self.assertEqual(self.service.teardown(self.items[0]['document_id'], first['lease_id'], True)['status'], 'CLEAN')
        self.assertIn(self.items[0]['document_id'], self.service.running)
        self.assertEqual(len(self.db.cleanups), 1)

    def test_uncertain_setup_and_failed_cleanup_retain_occupancy(self):
        self.db.error = TimeoutError()
        with self.assertRaises(ServiceError):
            self.setup_doc()
        self.assertTrue(self.service.running)
        with self.assertRaises(ServiceError) as busy:
            self.setup_doc(1)
        self.assertEqual(busy.exception.payload, {'error': 'RESOURCE_DIRTY_LOCKED'})
        lease = next(iter(self.service.running.values()))['lease_id']
        with self.assertRaises(ServiceError):
            self.service.teardown(self.items[0]['document_id'], lease, True)
        self.assertTrue(self.service.running)
        with self.assertRaises(ServiceError):
            self.setup_doc(1)
        self.db.error = None
        self.service.teardown(self.items[0]['document_id'], lease, True)
        self.assertFalse(self.service.running)
        self.setup_doc(1)

    def test_shared_readers_release_only_their_own_occupancy(self):
        items = [document(self.root) for _ in range(3)]
        items[2]['resources'] = tag_resources(protected=['board'])
        service = ResourceService(items, self.db, self.root / 'readers')
        leases = [service.setup(i['document_id'], str(uuid4())) for i in items[:2]]
        for _ in range(2):
            service.teardown(items[0]['document_id'], leases[0]['lease_id'], True)
        with self.assertRaises(ServiceError):
            service.setup(items[2]['document_id'], str(uuid4()))
        with self.assertRaises(ServiceError):
            service.setup(items[1]['document_id'], str(uuid4()))
        service.teardown(items[1]['document_id'], leases[1]['lease_id'], True)
        self.assertEqual(service.setup(items[2]['document_id'], str(uuid4()))['status'], 'ACTIVE')

    def test_initial_journal_failure_reverts_resource_reservation(self):
        with patch.object(self.service, '_save', side_effect=OSError('save failed')):
            with self.assertRaises(OSError):
                self.setup_doc()
        self.assertFalse(self.service.running)
        self.assertEqual(self.setup_doc(1)['status'], 'ACTIVE')

    def test_dirty_cleanup_retains_locks_and_retries_release_only_once(self):
        first = self.setup_doc()
        details = {'sqlstate': '23514', 'table': 'session', 'column': '', 'constraint': 'teardown_residue'}
        self.db.error = CleanupStoppedError({**details, 'sql': 'private SQL must not escape'})
        for _ in range(3):
            with self.assertRaises(ServiceError) as failed:
                self.service.teardown(self.items[0]['document_id'], first['lease_id'], True)
            self.assertEqual(failed.exception.payload['cleanup_details'], details)
            with self.assertRaises(ServiceError) as busy:
                self.setup_doc(1)
            self.assertEqual(busy.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
        self.assertEqual(len(self.service.running), 1)
        self.assertEqual(len(self.service.dirty_leases), 1)
        journal = self.root / 'service' / (first['lease_id'] + '.json')
        saved = json.loads(journal.read_text(encoding='utf-8'))
        self.assertEqual(saved['status'], 'DIRTY')
        self.assertEqual(saved['cleanup_details'], details)
        self.db.error = None
        self.service.teardown(self.items[0]['document_id'], first['lease_id'], True)
        self.service.teardown(self.items[0]['document_id'], first['lease_id'], True)
        self.assertFalse(self.service.running)
        self.assertEqual(len(self.service.running), 0)
        self.assertEqual(len(self.service.dirty_leases), 0)
        self.assertEqual(self.setup_doc(1)['status'], 'ACTIVE')

    def test_dirty_read_only_document_blocks_itself_but_not_other_readers(self):
        items = [document(self.root) for _ in range(2)]
        service = ResourceService(items, self.db, self.root / 'dirty-readers')
        request = str(uuid4())
        service.setup(items[0]['document_id'], request)
        self.db.error = TimeoutError()
        with self.assertRaises(ServiceError):
            service.teardown(items[0]['document_id'], request, True)
        self.db.error = None
        for retry in (request, str(uuid4())):
            with self.assertRaises(ServiceError) as dirty:
                service.setup(items[0]['document_id'], retry)
            self.assertEqual(dirty.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
        self.assertEqual(service.setup(items[1]['document_id'], str(uuid4()))['status'], 'ACTIVE')

    def test_failed_dirty_journal_write_does_not_release_resources(self):
        lease = self.setup_doc()
        self.db.error = CleanupStoppedError({'sqlstate': '23514'})
        original = self.service._save
        def save(entry):
            if entry['status'] == 'DIRTY':
                raise OSError('journal failed')
            original(entry)
        with patch.object(self.service, '_save', side_effect=save):
            with self.assertRaises(OSError):
                self.service.teardown(self.items[0]['document_id'], lease['lease_id'], True)
        with self.assertRaises(ServiceError) as busy:
            self.setup_doc(1)
        self.assertEqual(busy.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
        with self.assertRaises(ServiceError) as same:
            self.setup_doc(request=lease['lease_id'])
        self.assertEqual(same.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')

    def test_unknown_sql_and_following_cleanup_failures_all_retain_dirty_occupancy(self):
        for operation in ('setup', 'teardown'):
            with self.subTest(operation=operation):
                database = Database()
                service = ResourceService(self.items, database, self.root / ('unknown-' + operation))
                identity, lease = self.items[0]['document_id'], str(uuid4())
                if operation == 'teardown':
                    service.setup(identity, lease)
                database.error = TimeoutError('SQL may still be running')
                with self.assertRaises(ServiceError):
                    if operation == 'setup':
                        service.setup(identity, lease)
                    else:
                        service.teardown(identity, lease, True)
                database.error = CleanupStoppedError({'reason': 'FILE_CLEANUP_REJECTED'})
                with self.assertRaises(ServiceError) as failed:
                    service.teardown(identity, lease, True)
                self.assertEqual(failed.exception.payload['cleanup_details']['reason'], 'FILE_CLEANUP_REJECTED')
                database.error = CleanupStoppedError({'sqlstate': '23514', 'table': 'session'})
                with self.assertRaises(ServiceError) as retried:
                    service.teardown(identity, lease, True)
                self.assertEqual(retried.exception.payload['cleanup_details']['table'], 'session')
                with self.assertRaises(ServiceError) as busy:
                    service.setup(self.items[1]['document_id'], str(uuid4()))
                self.assertEqual(busy.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
                self.assertEqual(len(service.dirty_leases), 1)
                database.error = None
                service.teardown(identity, lease, True)
                self.assertFalse(service.running)

    def test_terminal_journal_failure_keeps_occupancy_until_cleanup_is_persisted(self):
        for terminal in ('CLEAN', 'ROLLED_BACK'):
            with self.subTest(terminal=terminal):
                service = ResourceService(self.items, Database(), self.root / terminal)
                identity = self.items[0]['document_id']
                request = str(uuid4())
                if terminal == 'CLEAN':
                    service.setup(identity, request)
                else:
                    service.database.setup = Mock(return_value={'ok': False, 'rolled_back': True})
                original = service._save
                def save(entry):
                    if entry['status'] == terminal:
                        raise OSError('terminal save failed')
                    original(entry)
                with patch.object(service, '_save', side_effect=save):
                    with self.assertRaises(ServiceError):
                        if terminal == 'CLEAN':
                            service.teardown(identity, request, True)
                        else:
                            service.setup(identity, request)
                with self.assertRaises(ServiceError) as busy:
                    service.setup(self.items[1]['document_id'], str(uuid4()))
                self.assertEqual(busy.exception.payload, {'error': 'RESOURCE_DIRTY_LOCKED'})
                service.teardown(identity, request, True)
                self.assertFalse(service.running)

    def test_setup_checks_occupancy_without_enumerating_active_documents(self):
        self.setup_doc()
        class NoScan(dict):
            def items(self):
                raise AssertionError('must not scan running leases')
        self.service.running = NoScan(self.service.running)
        with self.assertRaises(ServiceError) as busy:
            self.setup_doc(1)
        self.assertEqual(busy.exception.payload, {'error': 'RESOURCE_BUSY'})

    def test_cleaning_keeps_reservation_until_database_cleanup_completes(self):
        lease = self.setup_doc()
        entered, release = Event(), Event()
        errors = []
        def cleanup(item, context):
            entered.set()
            release.wait(3)
        self.db.teardown = cleanup
        def run():
            try:
                self.service.teardown(self.items[0]['document_id'], lease['lease_id'], True)
            except Exception as error:
                errors.append(error)
        thread = Thread(target=run)
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            with self.assertRaises(ServiceError) as busy:
                self.setup_doc(1)
            self.assertEqual(busy.exception.payload, {'error': 'RESOURCE_BUSY'})
        finally:
            release.set()
            thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertFalse(errors)
        self.assertEqual(self.setup_doc(1)['status'], 'ACTIVE')

    def test_dirty_retry_keeps_dirty_index_while_cleanup_is_running(self):
        lease = self.setup_doc()
        self.db.error = CleanupStoppedError({'sqlstate': '23514'})
        with self.assertRaises(ServiceError):
            self.service.teardown(self.items[0]['document_id'], lease['lease_id'], True)
        entered, release = Event(), Event()
        errors = []
        def cleanup(item, context):
            entered.set()
            release.wait(3)
        self.db.teardown = cleanup
        def run():
            try:
                self.service.teardown(self.items[0]['document_id'], lease['lease_id'], True)
            except Exception as error:
                errors.append(error)
        thread = Thread(target=run)
        thread.start()
        try:
            self.assertTrue(entered.wait(2))
            with self.assertRaises(ServiceError) as busy:
                self.setup_doc(1)
            self.assertEqual(busy.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
            self.assertEqual(len(self.service.dirty_leases), 1)
        finally:
            release.set()
            thread.join(3)
        self.assertFalse(thread.is_alive())
        self.assertFalse(errors)
        self.assertEqual(len(self.service.dirty_leases), 0)

    def test_one_dirty_lease_cannot_release_another_dirty_reader(self):
        items = [document(self.root) for _ in range(3)]
        items[2]['resources'] = tag_resources(exclusive=True)
        service = ResourceService(items, self.db, self.root / 'two-dirty-readers')
        leases = [service.setup(item['document_id'], str(uuid4())) for item in items[:2]]
        self.db.error = TimeoutError()
        for item, lease in zip(items, leases):
            with self.assertRaises(ServiceError):
                service.teardown(item['document_id'], lease['lease_id'], True)
        self.db.error = None
        service.teardown(items[0]['document_id'], leases[0]['lease_id'], True)
        with self.assertRaises(ServiceError) as busy:
            service.setup(items[2]['document_id'], str(uuid4()))
        self.assertEqual(busy.exception.payload['error'], 'RESOURCE_DIRTY_LOCKED')
        service.teardown(items[1]['document_id'], leases[1]['lease_id'], True)
        self.assertEqual(service.setup(items[2]['document_id'], str(uuid4()))['status'], 'ACTIVE')

    def test_confirmed_setup_rollback_closes_run_and_releases(self):
        self.db.setup = lambda item, context: {'ok': False, 'rolled_back': True}
        with self.assertRaises(ServiceError):
            self.setup_doc()
        self.assertFalse(self.service.running)
        self.assertEqual(len(self.db.cleanups), 1)

    def test_rollback_is_terminal_and_setup_retry_keeps_422_after_restart_and_teardown(self):
        self.db.setup = Mock(return_value={'ok': False, 'rolled_back': True})
        request = str(uuid4())
        identity = self.items[0]['document_id']
        with self.assertRaises(ServiceError) as first:
            self.setup_doc(request=request)
        self.assertEqual(first.exception.status, 422)
        saved = json.loads((self.root / 'service' / (request + '.json')).read_text(encoding='utf-8'))
        self.assertEqual(saved['status'], 'ROLLED_BACK')
        restarted = ResourceService(self.items, self.db, self.root / 'service')
        self.assertEqual(restarted.teardown(identity, request, True)['status'], 'CLEAN')
        for service in (self.service, restarted):
            with self.assertRaises(ServiceError) as retry:
                service.setup(identity, request)
            self.assertEqual(retry.exception.status, 422)
            self.assertEqual(retry.exception.payload, first.exception.payload)
        self.assertEqual(self.db.setup.call_count, 1)
        self.assertEqual(len(self.db.cleanups), 1)
        self.assertFalse(restarted.running)
        self.db.setup.return_value = {'ok': True, 'registered_rows': 0}
        self.assertEqual(restarted.setup(identity, str(uuid4()))['status'], 'ACTIVE')

    def test_reservation_is_visible_while_setup_is_in_flight(self):
        entered, release = Event(), Event()
        def setup(item, context):
            entered.set()
            release.wait(3)
            return {'ok': True, 'registered_rows': 0}
        self.db.setup = setup
        errors = []
        def run():
            try:
                self.setup_doc()
            except Exception as error:
                errors.append(error)
        thread = Thread(target=run)
        thread.start()
        self.assertTrue(entered.wait(2))
        try:
            with self.assertRaises(ServiceError) as busy:
                self.setup_doc(1)
            self.assertEqual(busy.exception.status, 409)
        finally:
            release.set()
            thread.join(3)
        self.assertFalse(errors)

    def test_public_plan_is_an_allowlist_and_readers_can_run_together(self):
        self.items[0]['resources'] = copy.deepcopy(self.items[1]['resources'])
        self.items[0]['sql_plan'] = {'setupSql': 'private SQL', 'teardownSql': 'private DELETE'}
        self.service = ResourceService(self.items, self.db, self.root / 'service')
        public = self.service.public_plan()
        self.assertNotIn('private', json.dumps(public))
        self.assertNotIn('sql_plan', json.dumps(public))
        self.assertNotIn('conflicts_with', json.dumps(public))
        self.assertEqual(set(public), {'version', 'documents'})
        first, second = public['documents']
        self.assertEqual(set(first), {'document_id', 'scenario_id', 'title', 'platform', 'cases',
                                      'auxiliary_api', 'dependency_modules'})
        self.assertEqual(first['cases'], [dict(case_id='case#1', name='验证列表', preconditions='已登录',
                                               steps='打开列表', expected='可见')])
        self.assertEqual(set(first['auxiliary_api']), {'setup', 'teardown'})
        self.assertNotIn('auxiliary_api', second)
        self.assertEqual(first['dependency_modules'], [{'tag': 'board', 'mode': 'read'}])
        self.setup_doc()
        self.setup_doc(1)
        self.assertEqual(len(self.service.running), 2)

    def test_new_service_refuses_unfinished_journal(self):
        self.setup_doc()
        with self.assertRaises(ValueError):
            ResourceService(self.items, self.db, self.root / 'service')

    def test_loader_rejects_hash_tampering_and_changed_source(self):
        item = document(self.root)
        path = self.root / 'plan.json'
        def save():
            path.write_text(json.dumps({'version': 1, 'mode': 'preprocess', 'documents': [item]}), encoding='utf-8')
        save()
        self.assertEqual(len(load_plan(path)), 1)
        item['resources']['exclusive'] = True
        save()
        with self.assertRaises(ValueError):
            load_plan(path)
        item['resources']['exclusive'] = False
        save()
        Path(item['source_path']).write_text('changed', encoding='utf-8')
        with self.assertRaises(ValueError):
            load_plan(path)
