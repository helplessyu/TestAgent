import json
from functools import partial
import os
from pathlib import Path
from tempfile import TemporaryDirectory, gettempdir
from unittest import TestCase, skipUnless
from unittest.mock import Mock

from config import Chat2DBConfig
from schemas import RunContext
from tools.chat2db_cli import Chat2DBCLI
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import validate_data_plan
from tests.support import cleanup_sql, logical_snapshot


OWNER = '11111111-1111-4111-8111-111111111111'
CASE = '22222222-2222-4222-8222-222222222222'


class CaseOwnedReferenceTests(TestCase):
    def setUp(self):
        self.context = RunContext(CASE, 'case#1', Path('.'), lease_id=OWNER)
        self.env = DirectEnvironment()
        self.env.relation_snapshot = logical_snapshot()
        self.env.state = {'app': {'username': 'case-user'},
                          'worker': {'user_id': '11', 'project_id': '21', 'board_id': '31', 'sandbox': True}}
        self.env._reference_keys = Mock(return_value={'card': {'id', 'board_id'}})
        self.env.query = Mock(return_value='[]')
        self.env.named_parents = Mock(return_value={})

    def test_only_same_card_image_can_be_backfilled_once(self):
        from adapters import load_platform
        tables = ['attachment', 'card']
        base = """INSERT INTO public.card (id,cover_attachment_id) VALUES (261,NULL);
                  INSERT INTO public.attachment (id,card_id,dirname,filename,image) VALUES
                  (346,261,gen_random_uuid()::text,'fixture.png',
                   '{"width":256,"height":160,"thumbnailsExtension":"png"}'::jsonb);"""
        update = 'UPDATE ONLY public.card SET cover_attachment_id=346 WHERE id=261;'

        def check(sql, platform='4gaboards'):
            plan = dict(setupSql=sql, teardownSql=cleanup_sql(tables), expectedSetupRows=2)
            return validate_data_plan(plan, CASE, set(tables), platform=load_platform(platform))

        writes = check(base + update)['sql_footprint']['writes']
        self.assertEqual(writes[0]['values']['cover_attachment_id'], '346')
        with self.assertRaises(ValueError):
            check(base + update, 'generic')
        for sql in (update + base, base + update * 2, base + update.replace('261', '999'),
                    base + update.replace('346', '999'), base + update.replace('id=261', 'id=261 OR true'),
                    base + update.replace('cover_attachment_id', 'board_id'),
                    base.replace('346,261', '346,999') + update,
                    base.replace('261,NULL', '261,98') + update, base.replace('256', '512') + update,
                    base.replace('gen_random_uuid()::text', "'existing'") + update,
                    base.split("'fixture.png'")[0] + "'fixture.txt',NULL);" + update):
            with self.subTest(sql=sql), self.assertRaises(ValueError):
                check(sql)

    def test_candidate_cycle_requires_an_executable_insert_order(self):
        self.env.relation_snapshot = logical_snapshot(('card', 'cover_attachment_id', 'attachment', 'id'))
        fk = dict(column='card_id', table='card', schema='public', key='id', keys=1)
        self.env.foreign_keys = lambda table: [fk] if table == 'attachment' else []
        check = partial(self.env.validate_worker_row, context=self.context)
        tables = ['attachment', 'card']
        plan = {'setupSql': 'INSERT INTO public.card (id,cover_attachment_id) VALUES (261,346);'
                            'INSERT INTO public.attachment (id,card_id) VALUES (346,261);',
                'teardownSql': cleanup_sql(tables), 'expectedSetupRows': 2}
        with self.assertRaisesRegex(ValueError, r'第 1 条.*card\.cover_attachment_id.*第 2 条.*attachment'):
            validate_data_plan(plan, CASE, set(tables), row_validator=check)
        plan['setupSql'] = plan['setupSql'].replace('261,346', '261,NULL')
        validate_data_plan(plan, CASE, set(tables), row_validator=check)
        self.env.query.assert_not_called()
        for pair, column in [('261,NULL', 'card.cover_attachment_id'), ('346,261', 'attachment.card_id')]:
            bad = dict(plan, setupSql=plan['setupSql'].replace(pair, pair.split(',')[0] + ',999'))
            with self.subTest(column=column), self.assertRaisesRegex(ValueError, column):
                validate_data_plan(bad, CASE, set(tables), row_validator=check)

    def test_pending_unique_keys_are_scoped_to_the_target_column_and_candidate(self):
        self.env.relation_snapshot = logical_snapshot(('address', 'country_code', 'country', 'code'),
                                                      ('address', 'country_name', 'country', 'name'))
        self.env.foreign_keys = Mock(return_value=[])
        check = partial(self.env.validate_worker_row, context=self.context)
        plan = {'setupSql': "INSERT INTO public.address (id,country_code,country_name) "
                            "VALUES (1,'US','US'),(2,'US','US');",
                'teardownSql': cleanup_sql('address'), 'expectedSetupRows': 2}
        self.env.query.return_value = 'true'
        validate_data_plan(plan, CASE, {'address'}, row_validator=check)
        self.assertEqual(self.env.query.call_count, 2)
        self.env.query.return_value = 'false'
        with self.assertRaises(ValueError) as error:
            validate_data_plan(plan, CASE, {'address'}, row_validator=check)
        self.assertEqual(self.env.query.call_count, 4)
        for column in ('country_code', 'country_name'):
            self.assertEqual(str(error.exception).count('address.' + column), 2)

    def test_named_parent_uses_same_case_ownership_guard(self):
        self.env.relation_snapshot = logical_snapshot(('action', 'board_id', 'board', 'id'))
        self.env.foreign_keys = Mock(return_value=[])
        self.env.named_parents.return_value = {'board_id': [{'column': 'board_id', 'table': 'board',
            'schema': 'public', 'key': 'id', 'keys': 1}]}
        self.env.query.return_value = 'true'
        self.env.validate_worker_row('action', {'board_id': '31'}, context=self.context)
        self.assertIn("r.table_name=E'board'", self.env.query.call_args.args[0])
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '不是本用例'):
            self.env.validate_worker_row('action', {'board_id': '31'}, context=self.context)
        self.env.query.reset_mock()
        self.env.validate_worker_row('action', {'board_id': '31'}, {('board', '31'): {}}, context=self.context)
        self.env.query.assert_not_called()

    def test_ambiguous_named_parent_is_rejected_and_physical_fk_takes_priority(self):
        self.env.relation_snapshot = logical_snapshot(('action', 'board_id', 'board', 'id'),
                                                     ('action', 'board_id', 'other', 'id'))
        parent = {'column': 'board_id', 'table': 'board', 'schema': 'public', 'key': 'id', 'keys': 1}
        self.env.named_parents.return_value = {'board_id': [parent, dict(parent, table='other')]}
        self.env.foreign_keys = Mock(return_value=[])
        with self.assertRaisesRegex(ValueError, '多个'):
            self.env.validate_worker_row('action', {'board_id': '31'}, context=self.context)
        self.env.foreign_keys.return_value = [parent]
        self.env.validate_worker_row('action', {'board_id': '31'}, {('board', '31'): {}}, context=self.context)

    def test_non_id_named_parent_uses_unique_value_and_registered_row(self):
        self.env.relation_snapshot = logical_snapshot(('address', 'country_code', 'country', 'code'))
        self.env.foreign_keys = Mock(return_value=[])
        self.env.named_parents.return_value = {'country_code': [{'column': 'country_code', 'table': 'country',
            'schema': 'public', 'key': 'code', 'keys': 1}]}
        self.env.query.return_value = 'true'
        self.env.validate_worker_row('address', {'country_code': "'US'"}, context=self.context)
        sql = self.env.query.call_args.args[0]
        self.assertIn('JOIN public."country" p ON p.id=r.row_id', sql)
        self.assertIn('p."code"=\'US\'', sql)
        self.assertIn(CASE, sql)
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '不是本用例'):
            self.env.validate_worker_row('address', {'country_code': "'US'"}, context=self.context)
        self.env.query.reset_mock()
        self.env.validate_worker_row('address', {'country_code': "'US'"},
            {('country', '71'): {'id': '71', 'code': "'US'"}}, context=self.context)
        self.env.query.assert_not_called()

    def test_named_parent_metadata_requires_compatible_unique_key_and_is_cached(self):
        env = DirectEnvironment()
        parent = {'column': 'board_id', 'table': 'board', 'schema': 'public', 'key': 'id', 'keys': 1}
        env.query = Mock(return_value=json.dumps([parent]))
        self.assertEqual(env.named_parents('action'), {'board_id': [parent]})
        self.assertEqual(env.named_parents('action'), {'board_id': [parent]})
        env.query.assert_called_once()
        sql = env.query.call_args.args[0]
        for clause in ("a.attname=p.relname||'_'||pa.attname", 'a.atttypid=pa.atttypid',
                       'i.indisunique', 'i.indisvalid', 'i.indnkeyatts=1', 'i.indpred IS NULL',
                       'i.indexprs IS NULL', "n.nspname='public'"):
            self.assertIn(clause, sql)

    def test_unknown_non_numeric_id_is_not_inferred_from_its_name(self):
        self.env.foreign_keys = Mock(return_value=[])
        with self.assertRaisesRegex(ValueError, '无法核验'):
            self.env.validate_worker_row('system_notification',
                {'system_notification_id': "'11111111-1111-4111-8111-111111111111'"}, context=self.context)
        self.env.query.assert_not_called()

    def test_reference_samples_require_both_document_and_case_ownership(self):
        self.assertEqual(self.env.reference_ids('card', context=self.context), [])
        sql = self.env.query.call_args.args[0]
        self.assertIn(OWNER, sql)
        self.assertIn(CASE, sql)
        self.assertIn('creator_run_id', sql)
        self.assertIn('NOT r.retired', sql)

    def test_reference_samples_without_case_context_do_not_expose_existing_rows(self):
        self.assertEqual(self.env.reference_ids('card'), [])
        self.env.query.assert_not_called()

    def test_cli_passes_case_context_to_reference_probe(self):
        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        self.env.connect = Mock(return_value=Mock(config=config))
        self.env.reference_ids = Mock(return_value=[])
        cli = Chat2DBCLI(config, environment=self.env, context=self.context)
        self.assertTrue(cli.run(['reference-ids', 'card', '--json'])['ok'])
        self.env.reference_ids.assert_called_once_with('card', context=self.context)

    def test_table_probe_explains_parent_dependencies_before_sql_is_generated(self):
        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        self.env.connect = Mock(return_value=Mock(config=config))
        self.env.table_structure = Mock(return_value={'columns': [
            {'name': 'customer_ref', 'nullable': 'NO', 'default': None}], 'constraints': []})
        foreign_keys = [{'column': 'customer_ref', 'table': 'customer',
                         'schema': 'public', 'key': 'id', 'keys': 1}]
        self.env.foreign_keys = Mock(return_value=foreign_keys)
        cli = Chat2DBCLI(config, environment=self.env, context=self.context, schema_mode='basic')
        result = cli.run(['db', 'table', '--data-source-id', '7', '--database', 'boards',
                          '--schema', 'public', '--table', 'purchase', '--json'])
        self.assertTrue(result['ok'])
        self.assertEqual(result['data']['foreign_keys'], foreign_keys)
        self.assertIn('Create missing parents', result['data']['creation_rule'])
        self.assertEqual(result['data']['readonly_reference_tables'], [])
        self.env.query.assert_not_called()

    def test_generic_fk_to_an_owned_parent_is_accepted_without_project_mapping(self):
        self.env.foreign_keys = Mock(return_value=[{'column': 'customer_ref', 'table': 'customer',
            'schema': 'public', 'key': 'id', 'keys': 1}])
        self.env.query.return_value = 'true'
        self.env.validate_worker_row('purchase', {'customer_ref': '71'}, context=self.context)
        sql = self.env.query.call_args.args[0]
        self.assertIn('customer', sql)
        self.assertIn('71', sql)
        self.assertIn(CASE, sql)

    def test_existing_or_other_case_fk_is_rejected(self):
        self.env.foreign_keys = Mock(return_value=[{'column': 'user_id', 'table': 'user_account',
            'schema': 'public', 'key': 'id', 'keys': 1}])
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '本用例'):
            self.env.validate_worker_row('membership', {'user_id': '11'}, context=self.context)

    def test_parent_created_earlier_in_same_insert_plan_is_accepted(self):
        self.env.foreign_keys = Mock(return_value=[{'column': 'customer_ref', 'table': 'customer',
            'schema': 'public', 'key': 'id', 'keys': 1}])
        self.env.validate_worker_row('purchase', {'customer_ref': '71'},
                                     {('customer', '71'): {}}, context=self.context)
        self.env.query.assert_not_called()

    def test_unknown_relationship_and_unsupported_fk_are_rejected(self):
        self.env.foreign_keys = Mock(return_value=[])
        with self.assertRaisesRegex(ValueError, '无法核验'):
            self.env.validate_worker_row('purchase', {'unknown_id': '71'}, context=self.context)
        self.env.foreign_keys.return_value = [{'column': 'customer_ref', 'table': 'customer',
            'schema': 'public', 'key': 'code', 'keys': 2}]
        with self.assertRaisesRegex(ValueError, '不支持'):
            self.env.validate_worker_row('purchase', {'customer_ref': '71'}, context=self.context)
        self.env.query.assert_not_called()

class CaseActorSandboxTests(TestCase):
    def test_default_actor_and_business_relations_are_created_together(self):
        from adapters.fourgaboards.sandbox import DocumentSandbox
        with TemporaryDirectory() as tmp:
            env = DirectEnvironment()
            app = {'username': 'stable-worker', 'password': 'stable-password'}
            worker = {'user_id': '11', 'project_id': '12', 'board_id': '13'}
            env.state = {'app': app, 'worker': worker}
            env.resources = Mock(lease_run=OWNER)
            from uuid import UUID
            target = {'user_id': str(UUID(CASE).int & ((1 << 63) - 1)), 'project_id': '21', 'board_id': '31',
                      'list_id': '41', 'list_name': 'fixture'}
            env.query = Mock(side_effect=['true', json.dumps(target)])
            sandbox = DocumentSandbox(env, RunContext(OWNER, 'doc', Path(tmp)))
            sandbox.open()
            child = RunContext(CASE, 'case#1', Path(tmp), lease_id=OWNER)
            result = sandbox.open_case(child)
            sql = env.resources.execute_setup.call_args.args[0]
            self.assertIn('INSERT INTO public.user_account', sql)
            self.assertIn('INSERT INTO public.user_prefs', sql)
            self.assertTrue('actor-' + CASE + '@e2e.invalid' in sql,
                            '默认账号邮箱必须与同用例其他造数模板区分')
            self.assertNotEqual(result['user_id'], worker['user_id'])
            self.assertNotEqual(env.state['app']['username'], app['username'])
            self.assertNotEqual(env.state['app']['password'], app['password'])
            self.assertNotIn(env.state['app']['password'], json.dumps(result))
            sandbox.finish_case()
            self.assertIs(env.state['app'], app)
            self.assertIs(env.state['worker'], worker)


@skipUnless(os.environ.get('E2E_CASE_OWNERSHIP_INTEGRATION') == '1', 'Opt-in local database; no models')
class LiveRegistrationOwnershipTests(TestCase):
    def check_parents(self, table, values):
        from contracts.data_plan import sql_literal
        return DirectEnvironment().query(
            "SELECT data_control.check_parents('public.%s'::regclass::oid,%s,%s::jsonb,'%s'::uuid,'%s'::uuid)::text;"
            % (table, sql_literal(table), sql_literal(json.dumps(values)), OWNER, CASE))

    def test_registration_creator_placeholder_is_allowed(self):
        self.assertEqual(self.check_parents('user_account', {'id': -1, 'created_by_id': 0}), '')

    def test_registration_self_creator_is_allowed(self):
        self.assertEqual(self.check_parents('user_account', {'id': -1, 'created_by_id': -1}), '')

    def test_registration_placeholder_does_not_skip_other_parent_checks(self):
        from exceptions import IntegrationError
        with self.assertRaises(IntegrationError):
            self.check_parents('user_account', {'id': -1, 'created_by_id': 0, 'updated_by_id': -2})

    def test_nonzero_foreign_creator_is_rejected(self):
        from exceptions import IntegrationError
        with self.assertRaises(IntegrationError):
            self.check_parents('user_account', {'id': -1, 'created_by_id': -2})

    def test_other_tables_cannot_use_zero_creator(self):
        from exceptions import IntegrationError
        with self.assertRaises(IntegrationError):
            self.check_parents('project', {'id': -1, 'created_by_id': 0})


@skipUnless(os.environ.get('E2E_CASE_OWNERSHIP_INTEGRATION') == '1', 'Opt-in local database; no models')
class LiveForeignUserOwnershipTests(TestCase):
    def test_database_rejects_existing_user_as_business_parent(self):
        from uuid import uuid4
        env = DirectEnvironment()
        existing = env.test_user_context()['id']
        root_id = str(uuid4())
        directory = Path(gettempdir()).resolve() / ('case-owned-guard-' + root_id)
        directory.mkdir(parents=True)
        context = RunContext(root_id, 'existing-user-guard', directory)
        try:
            env.resources.acquire(context)
            env.resources.execute_setup(f"""DO $probe$
BEGIN
  BEGIN
    INSERT INTO public.project (name,created_by_id) VALUES ('{root_id}',{int(existing)});
    RAISE EXCEPTION 'OWNERSHIP_GUARD_DID_NOT_FIRE';
  EXCEPTION WHEN OTHERS THEN
    IF SQLSTATE <> '23503' OR SQLERRM NOT LIKE 'DATA_CONTROL_FOREIGN_PARENT:%' THEN RAISE; END IF;
  END;
END $probe$;""", context)
        finally:
            env.resources.release(context)
        self.assertFalse(env.resources.lock.exists())

    def test_owned_users_and_fks_work_but_other_creator_in_same_document_is_rejected(self):
        from uuid import uuid4
        from adapters.fourgaboards.sandbox import DocumentSandbox
        env = DirectEnvironment()
        baseline = env.ensure()['app']
        root_id = str(uuid4())
        directory = Path(gettempdir()).resolve() / ('case-owned-relations-' + root_id)
        directory.mkdir(parents=True)
        root = RunContext(root_id, 'relations', directory)
        sandbox = DocumentSandbox(env, root)
        other_user = str((uuid4().int & ((1 << 63) - 1)) or 1)
        child = RunContext(str(uuid4()), 'relations#1', directory / 'case', lease_id=root_id)
        child.evidence_dir.mkdir()
        try:
            sandbox.open()
            env.resources.execute_setup(
                'INSERT INTO public.user_account (id,email,name,is_admin,created_by_id) '
                f"VALUES ({other_user},'{root_id}@e2e.invalid','{root_id}',false,{other_user});", root)
            target = sandbox.open_case(child)
            password = env.state['app']['password']
            refs = env.reference_ids('user_account', context=child)
            self.assertEqual({row['id'] for row in refs}, {target['user_id']})
            self.assertNotIn(other_user, {row['id'] for row in refs})
            config = env.connect().config
            cli = Chat2DBCLI(config, environment=env, context=child)
            schema = cli.run(['db', 'table', '--data-source-id', str(config.data_source_id),
                '--database', config.database_name, '--schema', 'public', '--table', 'card', '--json'])
            self.assertTrue(schema['ok'])
            self.assertTrue({'board_id', 'list_id', 'created_by_id'} <=
                            {item['column'] for item in schema['data']['foreign_keys']})
            self.assertIn('Create missing parents', schema['data']['creation_rule'])
            with self.assertRaises(Exception):
                env.resources.execute_setup(
                    'INSERT INTO public.board_membership (board_id,user_id,role,created_by_id) '
                    f"VALUES ({target['board_id']},{other_user},'viewer',{target['user_id']});", child)
            # Same-named tables outside public must not match the ownership registry.
            env.resources.execute_setup(f"""DO $schema_probe$
BEGIN
  CREATE TEMP TABLE user_account (id bigint PRIMARY KEY) ON COMMIT DROP;
  CREATE TEMP TABLE e2e_case_fk_probe (id bigint,
      user_id bigint REFERENCES pg_temp.user_account(id)) ON COMMIT DROP;
  BEGIN
    PERFORM data_control.check_parents('pg_temp.e2e_case_fk_probe'::regclass::oid,
        'e2e_case_fk_probe', jsonb_build_object('id',1,'user_id',{target['user_id']}),
        '{root_id}'::uuid,'{child.run_id}'::uuid);
    RAISE EXCEPTION 'SCHEMA_GUARD_DID_NOT_FIRE';
  EXCEPTION WHEN OTHERS THEN
    IF SQLERRM NOT LIKE 'DATA_CONTROL_UNSUPPORTED_PARENT:%' THEN RAISE; END IF;
  END;
END $schema_probe$;""", child)
            env.validate_worker_row('card', {'board_id': target['board_id'],
                'list_id': target['list_id'], 'created_by_id': target['user_id']}, context=child)
            env.resources.execute_setup('INSERT INTO public.card (board_id,list_id,name,created_by_id) '
                f"VALUES ({target['board_id']},{target['list_id']},'{child.run_id}',{target['user_id']});", child)
            for path in directory.rglob('*.json'):
                self.assertNotIn(password, path.read_text(encoding='utf-8'))
        finally:
            sandbox.close()
        self.assertIs(env.state['app'], baseline)
        self.assertIsNone(env.case_account)
        self.assertEqual(env.stats(root_id)['ownedRows'], 0)
        self.assertFalse(env.resources.lock.exists())
