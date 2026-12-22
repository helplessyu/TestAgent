import os
from pathlib import Path
import subprocess
from unittest import TestCase, skipUnless
from unittest.mock import Mock

from adapters import GenericPlatform, load_platform
from schemas import RunContext
from tests.support import logical_snapshot
from tools.direct_environment import DirectEnvironment
from workflow.resource_analysis import compile_resources


RUN = '11111111-1111-4111-8111-111111111111'
ROOT = Path(__file__).resolve().parents[1]


class ReadonlyReferenceTests(TestCase):
    def setUp(self):
        self.env = DirectEnvironment(runtime_state={'mode': 'direct', 'platform': '4gaboards',
            'app': {'baseUrl': 'http://localhost', 'username': 'actor', 'password': 'secret'}})
        self.env.relation_snapshot = logical_snapshot(('action', 'core_id', 'core', 'id'))
        self.env.foreign_keys = Mock(return_value=[])
        self.env.query = Mock(return_value='true')
        self.context = RunContext(RUN, 'readonly', Path('.'))

    def test_core_reference_accepts_zero_and_nonzero_only_after_database_check(self):
        for value in ('0', "'0'", '17'):
            with self.subTest(value=value):
                self.env.query.reset_mock()
                self.env.validate_worker_row('action', {'core_id': value}, context=self.context)
                sql = self.env.query.call_args.args[0]
                self.assertIn('data_control.readonly_reference_exists(', sql)
                self.assertNotIn('data_control.resources', sql)

    def test_missing_shared_parent_is_rejected(self):
        self.env.query.return_value = 'false'
        with self.assertRaisesRegex(ValueError, '只读引用'):
            self.env.validate_worker_row('action', {'core_id': '0'}, context=self.context)

    def test_shared_reference_does_not_execute_expressions(self):
        with self.assertRaisesRegex(ValueError, '常量'):
            self.env.validate_worker_row('action', {'core_id': 'next_id()'}, context=self.context)
        self.env.query.assert_not_called()

    def test_shared_reference_supports_other_adapters_and_unique_keys(self):
        platform = GenericPlatform()
        platform.protected_tables = frozenset({'dictionary'})
        platform.readonly_reference_tables = frozenset({'dictionary'})
        self.env.state = {'mode': 'direct', 'platform': 'generic',
                          'app': {'baseUrl': 'http://localhost'}}
        self.env.relation_snapshot = logical_snapshot(('entry', 'dictionary_code', 'dictionary', 'code'))
        from unittest.mock import patch, PropertyMock
        with patch.object(DirectEnvironment, 'platform', new_callable=PropertyMock, return_value=platform):
            self.env.validate_worker_row('entry', {'dictionary_code': "'en'"}, context=self.context)
        self.assertIn("E'dictionary',E'code',E'en'", self.env.query.call_args.args[0])
        self.env.relation_snapshot = logical_snapshot(('entry', 'dictionary_id', 'dictionary', 'id'))
        with patch.object(DirectEnvironment, 'platform', new_callable=PropertyMock, return_value=platform):
            self.env.validate_worker_row('entry', {'dictionary_id': "'001'"}, context=self.context)
        self.assertIn("E'dictionary',E'id',E'001'", self.env.query.call_args.args[0])

    def test_other_protected_and_mutable_parents_retain_ownership_checks(self):
        for parent in ('migration', 'user_account'):
            self.env.relation_snapshot = logical_snapshot(('entry', 'parent_id', parent, 'id'))
            with self.subTest(parent=parent):
                self.env.query.reset_mock()
                with self.assertRaisesRegex(ValueError, '数字常量'):
                    self.env.validate_worker_row('entry', {'parent_id': '0'}, context=self.context)
                self.env.query.assert_not_called()
                self.env.query.return_value = 'false'
                with self.assertRaisesRegex(ValueError, '不是本用例'):
                    self.env.validate_worker_row('entry', {'parent_id': '17'}, context=self.context)

    def test_only_core_is_explicitly_approved_and_startup_checks_policy(self):
        self.assertEqual(load_platform('generic').readonly_reference_tables, frozenset())
        platform = load_platform('4gaboards')
        self.assertEqual(platform.readonly_reference_tables, frozenset({'core'}))
        self.assertLessEqual(platform.readonly_reference_tables, platform.protected_tables)
        self.env.query.side_effect = ['true', '4gaboards']
        self.env.require_relation_policy()
        sql = self.env.query.call_args_list[0].args[0]
        self.assertIn('readonly_reference_exists(text,text,text)', sql)
        self.assertIn('readonly_reference_tables', sql)

    def test_shared_parent_keeps_read_lock_and_is_not_a_cleanup_target(self):
        footprint = {'writes': [{'table': 'action', 'values': {'id': '11', 'core_id': '0'}, 'count': 1}],
                     'cleanup_tables': ['action']}
        metadata = {'action': {'parents': {'core_id': 'core'}, 'unique': [['id']]},
                    'core': {'parents': {}, 'unique': [['id']]}}
        target = {'key': 'child', 'kind': 'action', 'scope': 'ROW', 'binding': False, 'row_id': '11', 'mode': 'WRITE'}
        locks, notes = compile_resources({'resource_intent': [target], 'access': {'unknown': []}},
                                         [target], footprint, metadata)
        self.assertFalse(locks['exclusive'], notes)
        self.assertEqual(locks['observed_tags'], ['core'])
        self.assertEqual(locks['setup_tags'], ['action'])


@skipUnless(os.environ.get('E2E_TEST_ISOLATED_POSTGRES') == '1', 'requires disposable Docker PostgreSQL')
class ReadonlyReferenceDatabaseTests(TestCase):
    def test_shared_references_and_write_guards_in_disposable_postgres(self):
        sql = """
CREATE TABLE public.shared_catalog (id bigint PRIMARY KEY, code text UNIQUE);
CREATE TABLE public.lock_catalog (id bigint PRIMARY KEY);
CREATE TABLE public.business_parent (id bigint PRIMARY KEY);
CREATE TABLE public.owned_child (id bigint PRIMARY KEY, shared_id bigint, business_id bigint);
INSERT INTO public.shared_catalog VALUES (0,'zero'), (17,'existing');
INSERT INTO public.lock_catalog VALUES (0);
INSERT INTO public.business_parent VALUES (0), (17);
""" + (ROOT / 'tools/data_control.sql').read_text(encoding='utf-8') + """
DO $$ BEGIN
    BEGIN
        PERFORM data_control.configure_platform('{"readonly_reference_tables":["shared_catalog"]}');
        RAISE EXCEPTION 'TEST: unprotected reference table accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_INVALID_READONLY_REFERENCES%' THEN RAISE; END IF;
    END;
END $$;
SELECT data_control.configure_platform('{"platform":"generic","protected_tables":["shared_catalog","lock_catalog"],"readonly_reference_tables":["shared_catalog"]}');
SELECT data_control.instrument_tables();
SELECT data_control.configure_relations('test','{"relations":[
 {"table":"owned_child","column":"shared_id","target_table":"shared_catalog","target_column":"id","enabled":true,"reason":"shared catalog"},
 {"table":"owned_child","column":"business_id","target_table":"business_parent","target_column":"id","enabled":true,"reason":"ordinary owned parent"}],"unresolved":[]}');
SELECT data_control.start_tagged_run('11111111-1111-4111-8111-111111111111');
SELECT set_config('data_control.write_run','11111111-1111-4111-8111-111111111111',false);
SELECT set_config('data_control.write_creator','11111111-1111-4111-8111-111111111111',false);
DO $$ BEGIN
    INSERT INTO public.owned_child VALUES (1,0,NULL), (2,17,NULL);
    IF NOT data_control.readonly_reference_exists('shared_catalog','code','zero') THEN
        RAISE EXCEPTION 'TEST: unique-key reference failed';
    END IF;
    IF data_control.readonly_reference_exists('lock_catalog','id','0') THEN
        RAISE EXCEPTION 'TEST: protected but unapproved parent accepted';
    END IF;
    BEGIN
        INSERT INTO public.owned_child VALUES (3,99,NULL);
        RAISE EXCEPTION 'TEST: missing shared parent accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_FOREIGN_PARENT:%' THEN RAISE; END IF;
    END;
    BEGIN
        INSERT INTO public.owned_child VALUES (4,NULL,0);
        RAISE EXCEPTION 'TEST: historical ordinary parent accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_FOREIGN_PARENT:%' THEN RAISE; END IF;
    END;
    INSERT INTO public.business_parent VALUES (18);
    INSERT INTO public.owned_child VALUES (5,NULL,18);
    BEGIN
        INSERT INTO public.shared_catalog VALUES (99,'new');
        RAISE EXCEPTION 'TEST: protected INSERT accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_GLOBAL_WRITE_UNSUPPORTED:%' THEN RAISE; END IF;
    END;
    BEGIN
        UPDATE public.shared_catalog SET code='changed' WHERE id=0;
        RAISE EXCEPTION 'TEST: protected UPDATE accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_GLOBAL_WRITE_UNSUPPORTED:%' THEN RAISE; END IF;
    END;
    BEGIN
        DELETE FROM public.shared_catalog WHERE id=0;
        RAISE EXCEPTION 'TEST: protected DELETE accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_GLOBAL_WRITE_UNSUPPORTED:%' THEN RAISE; END IF;
    END;
END $$;
ALTER TABLE public.shared_catalog DISABLE TRIGGER data_control_singleton_guard;
DO $$ BEGIN
    BEGIN
        INSERT INTO public.owned_child VALUES (6,0,NULL);
        RAISE EXCEPTION 'TEST: disabled write guard accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_READONLY_GUARD_REQUIRED:%' THEN RAISE; END IF;
    END;
END $$;
ALTER TABLE public.shared_catalog ENABLE TRIGGER data_control_singleton_guard;
CREATE OR REPLACE TRIGGER data_control_singleton_guard
    BEFORE INSERT OR UPDATE OR DELETE ON public.shared_catalog
    FOR EACH STATEMENT WHEN (false) EXECUTE FUNCTION data_control.guard_singleton_write();
DO $$ BEGIN
    BEGIN
        PERFORM data_control.readonly_reference_exists('shared_catalog','id','0');
        RAISE EXCEPTION 'TEST: conditional write guard accepted';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_READONLY_GUARD_REQUIRED:%' THEN RAISE; END IF;
    END;
END $$;
CREATE OR REPLACE TRIGGER data_control_singleton_guard
    BEFORE INSERT OR UPDATE OR DELETE ON public.shared_catalog
    FOR EACH STATEMENT EXECUTE FUNCTION data_control.guard_singleton_write();
SET session_replication_role=replica;
DO $$ BEGIN
    BEGIN
        PERFORM data_control.readonly_reference_exists('shared_catalog','id','0');
        RAISE EXCEPTION 'TEST: ineffective origin-only guard accepted in replica mode';
    EXCEPTION WHEN OTHERS THEN
        IF SQLERRM NOT LIKE 'DATA_CONTROL_READONLY_GUARD_REQUIRED:%' THEN RAISE; END IF;
    END;
END $$;
SET session_replication_role=origin;
SELECT data_control.finish_run('11111111-1111-4111-8111-111111111111');
DO $$ BEGIN
    IF EXISTS(SELECT 1 FROM public.owned_child) OR EXISTS(SELECT 1 FROM public.business_parent WHERE id=18)
       OR (SELECT count(*) FROM public.shared_catalog)<>2 THEN
        RAISE EXCEPTION 'TEST: cleanup modified wrong data';
    END IF;
END $$;
"""
        command = ['docker', 'run', '--rm', '-i', '--network', 'none', '--user', 'postgres',
                   '--entrypoint', 'sh', 'postgres:17-alpine', '-c',
                   'initdb -D /tmp/readonly-db -A trust >/tmp/init.log 2>&1 && '
                   'pg_ctl -D /tmp/readonly-db -o "-k /tmp -c listen_addresses=\'\'" -l /tmp/postgres.log -w start >/dev/null && '
                   'psql -h /tmp -U postgres -v ON_ERROR_STOP=1 -q']
        result = subprocess.run(command, input=sql, text=True, encoding='utf-8', capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stdout[-3000:] + result.stderr[-6000:])
