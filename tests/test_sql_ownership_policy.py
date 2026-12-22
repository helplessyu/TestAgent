from tests.support import cleanup_sql
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from schemas import RunContext, PreparedData
from tools.direct_data import DirectDataAgent
from unittest.mock import Mock
from tools.sql_policy import validate_data_plan
from tools.direct_environment import DirectEnvironment
from adapters import load_platform

RUN = '11111111-1111-4111-8111-111111111111'

class OwnedSQLPolicyTests(unittest.TestCase):
    def test_any_table_can_use_data_control_without_business_uuid(self):
        for table, columns, values in [('card_label', 'id,card_id,label_id', '3,1,2'),
                                        ('label', 'id,name', "2,'normal label'")]:
            with self.subTest(table=table):
                checker = Mock()
                plan = {'setupSql': f'INSERT INTO public.{table} ({columns}) VALUES ({values});',
                        'teardownSql': cleanup_sql(table), 'expectedSetupRows': 1}
                result = validate_data_plan(plan, RUN, {table}, row_validator=checker)
                self.assertEqual(result['tables'], [table])
                self.assertNotIn('ownership', result)
                checker.assert_called_once()

    def test_more_than_100_rows_are_allowed(self):
        values = ','.join(f"('label-{i}')" for i in range(105))
        plan = {'setupSql': f'INSERT INTO public.label (name) VALUES {values};',
                'teardownSql': cleanup_sql('label'), 'expectedSetupRows': 105}
        result = validate_data_plan(plan, RUN, {'label'})
        self.assertEqual(result['expected_rows'], 105)
        with self.assertRaises(ValueError):
            validate_data_plan({**plan, 'expectedSetupRows': 0}, RUN, {'label'})

    def test_uuid_delete_and_other_case_cleanup_are_rejected(self):
        plan = {'setupSql': f"INSERT INTO public.label (name) VALUES ('{RUN}');",
                'expectedSetupRows': 1}
        for teardown in [f"DELETE FROM public.label WHERE name='{RUN}';",
                         cleanup_sql('label').replace("current_setting('data_control.cleaning_run')",
                                                      "'22222222-2222-4222-8222-222222222222'")]:
            with self.subTest(teardown=teardown), self.assertRaises(ValueError):
                validate_data_plan({**plan, 'teardownSql': teardown}, RUN, {'label'})

    def test_stats_use_registry_even_after_business_fields_change(self):
        env = DirectEnvironment()
        env.table_names = Mock(return_value=['label'])
        env.query = Mock(side_effect=['["label"]', '{"ownedRows":1,"digest":"changed"}'])
        self.assertEqual(env.stats(RUN)['ownedRows'], 1)
        sql = env.query.call_args.args[0]
        self.assertIn('data_control.resources', sql)
        self.assertIn('creator_run_id', sql)
        self.assertNotIn('position(', sql)

    def test_case_stats_include_all_registered_tables_and_exclude_other_cases(self):
        env = DirectEnvironment()
        env.table_names = Mock(return_value=['label', 'card_label'])
        env.query = Mock(side_effect=['["label","card_label"]',
                                     '{"ownedRows":1,"digest":"relation"}',
                                     '{"ownedRows":1,"digest":"label"}'])
        owner = '22222222-2222-4222-8222-222222222222'
        self.assertEqual(env.stats(RUN, lease_id=owner)['ownedRows'], 2)
        for call in env.query.call_args_list:
            self.assertIn(owner, call.args[0])
            self.assertIn(RUN, call.args[0])
            self.assertNotIn('position(', call.args[0])

    def test_attachment_dirname_is_validated_before_setup(self):
        for expr in ("'e2e-att_01'", f"'{RUN}'", 'gen_random_uuid()', 'gen_random_uuid()::text'):
            with self.subTest(valid=expr):
                plan = {'setupSql': f"INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, {expr}, 'a.txt', 'a');",
                        'teardownSql': cleanup_sql('attachment'), 'expectedSetupRows': 1}
                self.assertEqual(validate_data_plan(plan, RUN, {'attachment'}, platform=load_platform('4gaboards'))['tables'], ['attachment'])
        for sql in [
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, 'E2E attachments 123', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, '../evil', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, 'dir/sub', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, 'dir.name', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, '', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, NULL, 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, E'e2e-att', 'a.txt', 'a');",
            "INSERT INTO public.attachment (card_id, filename, name) VALUES (1, 'a.txt', 'a');",
        ]:
            with self.subTest(invalid=sql), self.assertRaisesRegex(ValueError, 'attachment.dirname'):
                validate_data_plan({'setupSql': sql, 'teardownSql': cleanup_sql('attachment'),
                                    'expectedSetupRows': 1}, RUN, {'attachment'}, platform=load_platform('4gaboards'))

    def test_direct_data_agent_prompts_and_repairs_invalid_attachment_dirname(self):
        with TemporaryDirectory() as tmp:
            env = Mock()
            env.platform = load_platform('4gaboards')
            env.state = {'id': 'direct'}
            env.connect.return_value.config.data_source_id = 1
            env.registered_tables = Mock(return_value=[])
            env.resources.dry_run_pair.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 1}
            env.validate_worker_row = Mock()
            generator = Mock()
            generator.prepare.side_effect = [PreparedData('p1'), PreparedData('p2')]
            generator.describe.side_effect = [
                {'status': 'GENERATED', 'inspectedTables': ['attachment'], 'expectedSetupRows': 1,
                 'setupSql': "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, 'E2E attachments 1', 'a.txt', 'a');",
                 'teardownSql': cleanup_sql('attachment')},
                {'status': 'GENERATED', 'inspectedTables': ['attachment'], 'expectedSetupRows': 1,
                 'setupSql': "INSERT INTO public.attachment (card_id, dirname, filename, name) VALUES (1, 'e2e_att-1', 'a.txt', 'a');",
                 'teardownSql': cleanup_sql('attachment')},
            ]
            agent = DirectDataAgent(env, generator)
            prepared = agent.prepare('准备附件', RunContext(RUN, 'case#1', Path(tmp)))
            self.assertEqual(generator.prepare.call_count, 2)
            self.assertIn('attachment', generator.prepare.call_args_list[0].args[0])
            self.assertIn('attachment.dirname', generator.prepare.call_args_list[1].args[0])
            self.assertTrue(agent.describe(prepared)['planning']['repaired'])
