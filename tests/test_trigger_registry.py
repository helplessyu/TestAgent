import unittest
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.install_data_control import install
from exceptions import IntegrationError


ROOT = Path(__file__).resolve().parents[1]
RUN = '11111111-1111-4111-8111-111111111111'


class TriggerRegistryTests(unittest.TestCase):
    def test_setup_uses_data_control_namespace(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.query = Mock(side_effect=['true',
                '{"run_id":"' + RUN + '","creator_run_id":"' + RUN + '","executed":true}'])
            env.resources.execute_setup("INSERT INTO public.label (name) VALUES ('owned');",
                                        RunContext(RUN, 'case', Path(directory)))
            self.assertIn('SELECT data_control.apply_setup(', env.query.call_args.args[0])

    def test_business_inserts_are_captured_by_database_triggers(self):
        sql = (ROOT / 'tools/data_control.sql').read_text(encoding='utf-8')
        self.assertIn('RETURNS trigger', sql)
        self.assertIn('CREATE OR REPLACE TRIGGER data_control_capture', sql)
        self.assertIn('DATA_CONTROL_TABLE_NOT_INSTRUMENTED', sql)
        self.assertNotIn('CREATE OR REPLACE FUNCTION data_control.register_row', sql)
        self.assertNotRegex(sql.lower(), r'alter\s+table\s+public\.')

    def test_setup_preserves_sql_without_explicit_registration(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.query = Mock(side_effect=['true',
                '{"run_id":"' + RUN + '","creator_run_id":"' + RUN + '","executed":true}'])
            sql = "INSERT INTO public.label (name,position) VALUES ('A; B : : C . D',1.25);"
            env.resources.execute_setup(sql, RunContext(RUN, 'case', Path(directory)))
            command = env.query.call_args.args[0]
            self.assertNotIn('RETURNING *', command)
            self.assertNotIn('register_row', command)
            self.assertIn('1.25', command)
            self.assertIn('A; B : : C . D', command)

    def test_fresh_install_verifies_trigger_coverage(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.resources.lock = Path(directory) / 'install.lock'
            env.query = Mock(side_effect=['false', '4', 'true'])
            env.connect = Mock()
            env.connect.return_value.http.json.return_value = {'success': True, 'data': [{'success': True}]}
            read_text = Path.read_text
            with patch.dict(os.environ, {'E2E_PLATFORM': ''}), patch('tools.install_data_control.DirectEnvironment', return_value=env), patch(
                    'tools.install_data_control.Path.read_text', autospec=True, side_effect=read_text) as reads:
                install()
            self.assertEqual([call.args[0].name for call in reads.call_args_list
                              if call.args[0].suffix == '.sql'], ['data_control.sql'])
            migration = env.connect.return_value.http.json.call_args.args[1]['sql']
            self.assertIn('CREATE OR REPLACE FUNCTION data_control.configure_relations', migration)
            self.assertNotIn('4gaBoards registration assigns the new user ID after INSERT', migration)
            policy = (ROOT / 'tools/4gaboards_data_control_policy.sql').read_text(encoding='utf-8')
            self.assertIn("'INSERT','0'", policy)
            self.assertNotIn("'UPDATE'", policy)
            self.assertFalse(env.resources.lock.exists())
            self.assertTrue(any('triggers_ready' in call.args[0] for call in env.query.call_args_list))

    def test_explicit_platform_policy_is_installed_in_same_statement(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.resources.lock = Path(directory) / 'install.lock'
            env.query = Mock(side_effect=['false', '4', 'true'])
            env.connect = Mock()
            env.connect.return_value.http.json.return_value = {'success': True, 'data': [{'success': True}]}
            with patch.dict(os.environ, {'E2E_PLATFORM': '4gaboards'}), patch('tools.install_data_control.DirectEnvironment', return_value=env):
                install()
            self.assertEqual(env.connect.return_value.http.json.call_count, 1)
            migration = env.connect.return_value.http.json.call_args.args[1]['sql']
            self.assertIn('4gaBoards registration assigns the new user ID after INSERT', migration)
            self.assertIn('DATA_CONTROL_POLICY_ACTIVE', migration)

    def test_installer_reads_platform_from_shared_project_settings(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.resources.lock = Path(directory) / 'install.lock'
            env.query = Mock(side_effect=['false', '4', 'true'])
            env.connect = Mock()
            env.connect.return_value.http.json.return_value = {'success': True, 'data': [{'success': True}]}
            with patch('tools.install_data_control._settings', return_value={'E2E_PLATFORM': '4gaboards'}), \
                 patch('tools.install_data_control.DirectEnvironment', return_value=env):
                install()
            migration = env.connect.return_value.http.json.call_args.args[1]['sql']
            self.assertIn('4gaBoards registration assigns the new user ID after INSERT', migration)

    def test_generic_sql_has_no_named_business_tables(self):
        sql = (ROOT / 'tools/data_control.sql').read_text(encoding='utf-8')
        for name in ('user_account', 'project', "'attachment'", 'avatar', 'background_image', 'migration_lock', 'public.core'):
            self.assertNotIn(name, sql)
        self.assertIn('DATA_CONTROL_OTHER_OWNER_ROW', sql)
        self.assertIn('DATA_CONTROL_UNOWNED_ROW', sql)
        self.assertIn('DATA_CONTROL_POLICY_RESIDUE', sql)

    def test_media_kind_constraint_is_generic_and_upgrades_existing_registry(self):
        sql = (ROOT / 'tools/data_control.sql').read_text(encoding='utf-8')
        self.assertIn('ALTER TABLE data_control.media_files DROP CONSTRAINT IF EXISTS media_files_kind_check;', sql)
        self.assertIn('ADD CONSTRAINT media_files_kind_check CHECK (length(btrim(kind)) > 0)', sql)
        self.assertNotIn('DELETE FROM data_control.media_files', sql)

    def test_unknown_platform_is_rejected_before_environment_access(self):
        with patch.dict(os.environ, {'E2E_PLATFORM': 'unknown'}), patch('tools.install_data_control.DirectEnvironment') as environment:
            with self.assertRaisesRegex(ValueError, 'Unsupported E2E_PLATFORM'):
                install()
        environment.assert_not_called()

    def test_failed_policy_install_never_reports_installed(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.resources.lock = Path(directory) / 'install.lock'
            env.query = Mock(return_value='false')
            env.connect = Mock()
            env.connect.return_value.http.json.return_value = {'success': False}
            with patch.dict(os.environ, {'E2E_PLATFORM': '4gaboards'}), patch('tools.install_data_control.DirectEnvironment', return_value=env):
                with self.assertRaises(IntegrationError):
                    install()
            self.assertEqual(env.query.call_count, 1)
            self.assertFalse(env.resources.lock.exists())
            record = next(Path(directory).glob('data-control-install-*/installation.json'))
            self.assertIn('FAILED', record.read_text(encoding='utf-8'))

    def test_failed_install_keeps_short_database_error_without_sql_echo(self):
        import json
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.resources.lock = Path(directory) / 'install.lock'
            env.query = Mock(return_value='false')
            env.connect = Mock()
            env.connect.return_value.http.json.return_value = {'success': True, 'data': [
                {'success': False, 'message': 'ERROR: record "t" is not assigned yet\nWhere: SQL statement HUGE_SQL'}]}
            with patch('tools.install_data_control.DirectEnvironment', return_value=env):
                with self.assertRaises(IntegrationError):
                    install()
            record = json.loads(next(Path(directory).glob('data-control-install-*/installation.json')).read_text(encoding='utf-8'))
            self.assertEqual(record['database_error'], 'ERROR: record "t" is not assigned yet')
            self.assertNotIn('HUGE_SQL', json.dumps(record))

    def test_policy_replacement_checks_all_retained_file_records(self):
        sql = (ROOT / 'tools/data_control.sql').read_text(encoding='utf-8')
        policy = sql.split('CREATE OR REPLACE FUNCTION data_control.configure_platform', 1)[1].split('END $$;', 1)[0]
        self.assertIn('pg_advisory_xact_lock(514326901)', policy)
        self.assertIn('closed_at IS NULL', policy)
        self.assertIn('data_control.parallel_batch', policy)
        self.assertIn("details ? 'dirname'", policy)
        self.assertIn('FROM data_control.media_files WHERE NOT cleaned', policy)
        self.assertNotIn('run_id=', policy)
        self.assertIn('DELETE FROM data_control.relation_exceptions', policy)

    def test_missing_trigger_capability_cannot_execute_setup(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.query = Mock(return_value='false')
            with self.assertRaises(Exception):
                env.resources.execute_setup("INSERT INTO public.label (name) VALUES ('test');",
                    RunContext(RUN, 'case', Path(directory)))
            self.assertEqual(env.query.call_count, 1)
