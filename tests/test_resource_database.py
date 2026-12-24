import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch
from types import SimpleNamespace
from uuid import uuid4

from runtime.resource_database import ResourceDatabase
from schemas import RunContext
from tests.support import cleanup_sql
from exceptions import CleanupStoppedError, IntegrationError


class ResourceDatabaseTests(TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.context = RunContext(str(uuid4()), 'doc', Path(self.temp.name))
        self.env = Mock()
        self.env.fresh.return_value = self.env
        self.backend = ResourceDatabase(self.env)
        (self.context.evidence_dir / 'setup.json').write_text(json.dumps({'origin_protocol': 1}), encoding='utf-8')

    def envelope(self, lifecycle):
        return json.dumps({'execution': {'run_id': self.context.run_id, 'creator_run_id': self.context.run_id,
                                        'executed': True}, 'lifecycle': lifecycle})

    def test_validate_rejects_changed_required_state_even_when_false_compares_equal_to_zero(self):
        from runtime.resource_locks import tag_resources
        self.env.query.return_value = 'true'
        state = {'mode': 'require', 'key': 'registration_enabled', 'value': False, 'reason': '禁止注册'}
        analysis = {'resource_intent': [], 'scope_phase': 'SQL_AGENT_FINAL', 'scene': {'shared_states': [state]},
                    'access': {'reads': [], 'writes': [], 'unknown': []}}
        doc = {'document_id': 'doc', 'platform': 'generic', 'sql_plan': None, 'relation_snapshot': {},
               'analysis': analysis, 'target_conditions': [], 'resources': tag_resources([state])}
        self.backend.validate([doc])
        doc['resources']['required_states']['registration_enabled'] = 0
        with self.assertRaisesRegex(ValueError, '业务 Tag'):
            self.backend.validate([doc])
        state['value'] = doc['resources']['required_states']['registration_enabled'] = []
        with self.assertRaisesRegex(ValueError, '共享状态'):
            self.backend.validate([doc])

    def test_validate_rechecks_metadata_for_risk_tables_without_targets_or_setup(self):
        from workflow.resource_analysis import compile_resources
        target = {'key': 'view', 'kind': 'orders', 'scope': 'TABLE', 'mode': 'READ',
                  'binding': False, 'row_id': None}
        analysis = {'resource_intent': [target], 'access': {'writes': [], 'unknown': [
            {'description': '查看可能写入审计', 'impact': 'WRITE', 'tables': ['audit_event'],
             'reason': '接口副作用未核验'}]}}
        metadata = {'orders': {'unique': [['id']]}, 'audit_event': {'unique': [['id']]}}
        item = {'document_id': 'doc', 'platform': 'generic', 'sql_plan': None,
                'relation_snapshot': {}, 'analysis': analysis, 'target_conditions': [target],
                'resources': compile_resources(analysis, [target], None, metadata)[0]}
        self.env.query.return_value = 'true'
        self.env.scope_metadata.side_effect = lambda tables: {t: metadata[t] for t in tables}
        with patch('runtime.resource_database.get_platform', return_value=SimpleNamespace(name='generic')):
            self.backend.validate([item])
        self.env.scope_metadata.assert_called_once_with({'orders', 'audit_event'})

    def test_validate_rechecks_metadata_for_risk_tables_in_sql_plans(self):
        from workflow.resource_analysis import compile_resources
        target = {'key': 'view', 'kind': 'orders', 'scope': 'TABLE', 'mode': 'READ',
                  'binding': False, 'row_id': None}
        analysis = {'resource_intent': [target], 'access': {'writes': ['audit_event'], 'unknown': []}}
        metadata = {'orders': {'unique': [['id']]}, 'audit_event': {'unique': [['id']]}}
        footprint = {'writes': [], 'cleanup_tables': []}
        plan = {'validation_status': 'PAIR_PREFLIGHT_PASSED', 'preflight': {'setup_tables': []},
                'inspectedTables': ['orders'], 'sql_footprint': footprint, 'scope_metadata': metadata}
        item = {'document_id': 'doc', 'platform': 'generic', 'sql_plan': plan,
                'relation_snapshot': {}, 'analysis': analysis, 'target_conditions': [target],
                'resources': compile_resources(analysis, [target], footprint, metadata, setup_tables=[])[0]}
        self.env.query.return_value = 'true'
        self.env.scope_metadata.side_effect = lambda tables: {t: metadata[t] for t in tables}
        with patch('runtime.resource_database.get_platform', return_value=SimpleNamespace(name='generic')), \
                patch('runtime.resource_database.validate_data_plan', return_value={'sql_footprint': footprint}):
            self.backend.validate([item])
        self.env.scope_metadata.assert_called_once_with({'orders', 'audit_event'})

    def test_validate_group_recompiles_with_member_refs_and_shared_primary_keys(self):
        from workflow.resource_analysis import compile_resources
        from workflow.handoff import ownership_metadata
        rows = [dict(table=t, values=dict(id=i)) for i in ('1', '2') for t in ('actor', 'prefs')]
        footprint = dict(writes=rows, cleanup_tables=['actor', 'prefs'])
        metadata = dict(actor={}, prefs={})
        ownership = ownership_metadata(metadata, {'prefs': 'actor'})
        refs = {i: {f'{t}_{i}': dict(table=t, id=i) for t in metadata} for i in ('1', '2')}
        plan = dict(validation_status='PAIR_PREFLIGHT_PASSED', preflight=dict(setup_tables=list(metadata)),
                    inspectedTables=list(metadata), sql_footprint=footprint, scope_metadata=metadata, testData=refs)
        analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[], scene=dict(login_tables=[]),
                        access=dict(reads=['prefs'], writes=[], unknown=[]))
        docs = []
        for identity, member in refs.items():
            locks, _ = compile_resources(analysis, [], footprint, ownership, refs=member)
            self.assertEqual(locks['scopes']['read']['prefs'], [f'actor:{identity}/prefs:{identity}'])
            self.assertEqual(len(locks['scopes']['cleanup']['prefs']), 2)
            docs.append(dict(document_id=identity, platform='generic', sql_plan=dict(group_id='g'),
                             group_plan=plan, group_layers=[], relation_snapshot={}, analysis=analysis,
                             target_conditions=[], resources=locks))
        self.env.query.return_value = 'true'
        self.env.scope_metadata.return_value = metadata
        self.env.planning_catalog.return_value = {
            'actor': dict(primary_key=['id'], id_type='int8'),
            'prefs': dict(primary_key=['id'], id_type='int8', foreign_keys=[
                dict(columns=['id'], keys=['id'], schema='public', table='actor')])}
        with patch('runtime.resource_database.validate_data_plan', return_value=plan):
            self.backend.validate(docs)
        self.env.planning_catalog.assert_called_once()

    def test_start_rechecks_relations_after_database_reservation_and_releases_on_change(self):
        self.backend.relation_snapshots = [{'catalog_hash': 'expected'}]
        events = []
        self.env.resources.parallel_batch.side_effect = lambda *a, **k: events.append('reserved')
        def changed(snapshot):
            events.append('checked')
            raise ValueError('关联已变化，请重新预处理')
        self.env.validate_relations.side_effect = changed
        with self.assertRaisesRegex(ValueError, '重新预处理'):
            self.backend.start()
        self.assertEqual(events, ['reserved', 'checked'])
        self.env.resources.release_batch.assert_called_once_with(self.backend.batch_id)

    def test_confirmed_rollback_is_returned_without_retry(self):
        self.env.query.side_effect = [json.dumps({'run_id': self.context.run_id, 'status': 'ACTIVE', 'tagged': True}),
            self.envelope({'ok': False, 'rolled_back': True, 'sqlstate': '23505'})]
        result = self.backend.setup({'sql_plan': None}, self.context)
        self.assertFalse(result['ok'])
        self.assertTrue(result['rolled_back'])
        self.assertEqual(self.env.query.call_count, 2)

    def test_setup_rejects_mismatched_outer_identity_or_row_count(self):
        self.env.query.side_effect = [json.dumps({'run_id': self.context.run_id, 'status': 'ACTIVE', 'tagged': True}),
            self.envelope({'ok': True, 'registered_rows': 1})]
        with self.assertRaises(RuntimeError):
            self.backend.setup({'sql_plan': None}, self.context)
        value = json.loads(self.envelope({'ok': True, 'registered_rows': 0}))
        value['execution']['run_id'] = str(uuid4())
        self.env.query.side_effect = [json.dumps({'run_id': self.context.run_id, 'status': 'ACTIVE', 'tagged': True}),
                                      json.dumps(value)]
        with self.assertRaises(RuntimeError):
            self.backend.setup({'sql_plan': None}, self.context)

    def test_cleanup_uses_paired_sql_and_seals_without_fallback(self):
        clean = {'run_id': self.context.run_id, 'creator_run_id': self.context.run_id, 'status': 'CLEAN', 'remaining': 0}
        self.env.query.side_effect = [json.dumps({'closed': False, 'result': None}), self.envelope(clean)]
        with patch('runtime.resource_database.DataControl') as control:
            self.backend.teardown({'sql_plan': {'teardownSql': cleanup_sql()}}, self.context)
            control.return_value._cleanup_files.assert_called_once_with(self.context.run_id)
        query = self.env.query.call_args.args[0]
        self.assertIn('DELETE FROM public.card', query)
        self.assertIn('closed_at=clock_timestamp()', query)
        self.assertNotIn('finish_run(', query)

    def test_absent_run_cannot_prove_inflight_setup_stopped(self):
        self.env.query.return_value = '{}'
        with self.assertRaisesRegex(RuntimeError, 'RUN_NOT_CONFIRMED'):
            self.backend.teardown({'sql_plan': None}, self.context)
        self.env.resources.release.assert_not_called()

    def test_closed_clean_run_makes_cleanup_retry_safe(self):
        result = {'run_id': self.context.run_id, 'creator_run_id': self.context.run_id, 'status': 'CLEAN', 'remaining': 0}
        self.env.query.return_value = json.dumps({'closed': True, 'result': result})
        self.backend.teardown({'sql_plan': None}, self.context)
        self.assertEqual(self.env.query.call_count, 1)

    def test_confirmed_cleanup_rollback_reports_stopped_failure(self):
        failed = {'run_id': self.context.run_id, 'creator_run_id': self.context.run_id,
                  'status': 'DIRTY', 'cleanup_stopped': True, 'rolled_back': True,
                  'sqlstate': '23514', 'table': 'session', 'column': '', 'constraint': 'teardown_residue'}
        self.env.query.side_effect = [json.dumps({'closed': False}), self.envelope(failed)]
        with patch('runtime.resource_database.DataControl'), self.assertRaises(CleanupStoppedError) as error:
            self.backend.teardown({'sql_plan': None}, self.context)
        self.assertEqual(error.exception.details['sqlstate'], '23514')
        self.assertEqual(error.exception.details['table'], 'session')

    def test_cleanup_timeout_cannot_be_reported_as_stopped(self):
        self.env.query.side_effect = [json.dumps({'closed': False}), IntegrationError('Chat2DB', 'NETWORK_ERROR')]
        with patch('runtime.resource_database.DataControl'), self.assertRaises(IntegrationError):
            self.backend.teardown({'sql_plan': None}, self.context)

    def test_rejected_file_path_is_stopped_before_cleanup_sql_starts(self):
        self.env.query.return_value = json.dumps({'closed': False})
        with patch('runtime.resource_database.DataControl') as control:
            control.return_value._cleanup_files.side_effect = ValueError('unsafe path')
            with self.assertRaises(CleanupStoppedError) as error:
                self.backend.teardown({'sql_plan': None}, self.context)
        self.assertEqual(error.exception.details['reason'], 'FILE_CLEANUP_REJECTED')
        saved = json.loads((self.context.evidence_dir / 'teardown.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['error'], 'ValueError')
        self.assertEqual(self.env.query.call_count, 1)

    def test_dirty_response_without_rollback_proof_is_not_a_verified_cleanup_failure(self):
        self.env.query.side_effect = [json.dumps({'closed': False}), self.envelope({
            'run_id': self.context.run_id, 'creator_run_id': self.context.run_id, 'status': 'DIRTY'})]
        with patch('runtime.resource_database.DataControl'), self.assertRaises(RuntimeError) as error:
            self.backend.teardown({'sql_plan': None}, self.context)
        self.assertNotIsInstance(error.exception, CleanupStoppedError)

    def test_legacy_unmarked_lease_cannot_use_ui_auto_cleanup(self):
        (self.context.evidence_dir / 'setup.json').unlink()
        clean = {'run_id': self.context.run_id, 'creator_run_id': self.context.run_id,
                 'status': 'CLEAN', 'remaining': 0}
        self.env.query.side_effect = [json.dumps({'closed': False}), self.envelope(clean)]
        with patch('runtime.resource_database.DataControl') as control, \
                self.assertRaisesRegex(RuntimeError, 'ORIGIN_PROTOCOL_UNVERIFIED'):
            self.backend.teardown({'sql_plan': None}, self.context)
        control.assert_not_called()
