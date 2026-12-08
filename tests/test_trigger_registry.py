import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.install_data_control import install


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
            with patch('tools.install_data_control.DirectEnvironment', return_value=env):
                install()
            self.assertFalse(env.resources.lock.exists())
            self.assertTrue(any('triggers_ready' in call.args[0] for call in env.query.call_args_list))

    def test_missing_trigger_capability_cannot_execute_setup(self):
        with TemporaryDirectory() as directory:
            env = DirectEnvironment()
            env.query = Mock(return_value='false')
            with self.assertRaises(Exception):
                env.resources.execute_setup("INSERT INTO public.label (name) VALUES ('test');",
                    RunContext(RUN, 'case', Path(directory)))
            self.assertEqual(env.query.call_count, 1)
