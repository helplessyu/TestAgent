from pathlib import Path
import unittest
from unittest.mock import Mock
import json

from schemas import RunContext
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import validate_data_plan
from tests.support import cleanup_sql


OWNER = '11111111-1111-4111-8111-111111111111'
CREATOR = '22222222-2222-4222-8222-222222222222'


class PairedSQLPolicyTests(unittest.TestCase):
    def test_cleanup_prompt_and_validator_share_the_table_placeholder(self):
        from tools.teardown_policy import OWNERSHIP_FILTER, ownership_filter
        self.assertIn("table_name='<表名>'", OWNERSHIP_FILTER)
        self.assertEqual(OWNERSHIP_FILTER.replace('<表名>', 'orders'), ownership_filter('orders'))
        with self.assertRaises(ValueError):
            ownership_filter('<表名>')

    def test_teardown_only_accepts_setup_origin(self):
        from tools.teardown_policy import ownership_filter
        predicate = ownership_filter('card')
        self.assertIn("details->>'origin'='setup'", predicate)
        plan = self.plan()
        with self.assertRaises(ValueError):
            validate_data_plan({**plan, 'teardownSql': plan['teardownSql'].replace(
                "AND details->>'origin'='setup' ", '')}, CREATOR, {'card'})

    def plan(self):
        return {'setupSql': "INSERT INTO public.card (name) VALUES ('auto id');",
                'teardownSql': cleanup_sql(), 'expectedSetupRows': 1}

    def test_auto_ids_use_current_transaction_identity_across_different_leases(self):
        plan = self.plan()
        self.assertEqual(validate_data_plan(plan, CREATOR, {'card'})['tables'], ['card'])
        self.assertEqual(validate_data_plan(plan, OWNER, {'card'})['tables'], ['card'])
        for teardown in (cleanup_sql().replace("current_setting('data_control.cleaning_run')", "'%s'" % OWNER),
                         cleanup_sql().replace('cleaning_creator', 'write_creator'),
                         "SELECT data_control.cleanup_creator('%s'::uuid);" % CREATOR,
                         'DELETE FROM public.card;', 'DELETE FROM public.card WHERE id=1;',
                         cleanup_sql().replace('AND NOT retired', 'OR true')):
            with self.subTest(teardown=teardown), self.assertRaises(ValueError):
                validate_data_plan({**plan, 'teardownSql': teardown}, CREATOR, {'card'})

    def test_every_insert_table_needs_a_delete_and_extra_tables_require_inspection(self):
        plan = self.plan()
        plan['setupSql'] += "INSERT INTO public.list (name) VALUES ('new');"
        plan['expectedSetupRows'] = 2
        with self.assertRaisesRegex(ValueError, 'DELETE'):
            validate_data_plan(plan, CREATOR, {'card', 'list'})
        plan['teardownSql'] = cleanup_sql(['card', 'list'])
        self.assertEqual(validate_data_plan(plan, CREATOR, {'card', 'list'})['expected_rows'], 2)
        with self.assertRaises(ValueError):
            validate_data_plan(plan, CREATOR, {'card'})

    def test_cycle_breaking_only_allows_null_on_verified_nullable_foreign_keys(self):
        from tools.teardown_policy import validate_teardown_sql
        predicate = cleanup_sql().split(' WHERE ', 1)[1]
        sql = 'UPDATE public.card SET cover_attachment_id=NULL WHERE ' + predicate + cleanup_sql()
        columns = lambda table, column: column == 'cover_attachment_id'
        self.assertEqual(validate_teardown_sql(sql, {'card'}, column_validator=columns)['tables'], ['card'])
        for bad in (sql.replace('cover_attachment_id', 'name'), sql.replace('=NULL', '=42')):
            with self.subTest(sql=bad), self.assertRaises(ValueError):
                validate_teardown_sql(bad, {'card'}, column_validator=columns)

    def test_build_teardown_sql_orders_fk_reverse_and_breaks_nullable_cycles(self):
        from tools.teardown_policy import build_teardown_sql, validate_teardown_sql
        catalog = {
            'tenant': {'foreign_keys': []},
            'department': {'foreign_keys': [{'schema': 'public', 'table': 'tenant', 'columns': ['tenant_id'], 'keys': ['id']}]},
            'order_doc': {'foreign_keys': [
                {'schema': 'public', 'table': 'department', 'columns': ['department_id'], 'keys': ['id']},
                {'schema': 'public', 'table': 'invoice_file', 'columns': ['primary_file_id'], 'keys': ['id']},
            ]},
            'invoice_file': {'foreign_keys': [{'schema': 'public', 'table': 'order_doc', 'columns': ['order_doc_id'], 'keys': ['id']}]},
        }
        nullable = lambda table, col: (table, col) == ('order_doc', 'primary_file_id')
        # Without setting primary_file_id, no redundant UPDATE is emitted.
        setup = (
            "INSERT INTO public.tenant (id) VALUES (1);"
            "INSERT INTO public.department (id, tenant_id) VALUES (2, 1);"
            "INSERT INTO public.order_doc (id, department_id) VALUES (3, 2);"
            "INSERT INTO public.invoice_file (id, order_doc_id) VALUES (4, 3);"
        )
        teardown = build_teardown_sql(setup, catalog=catalog, column_validator=nullable)
        self.assertNotIn('UPDATE', teardown)
        tables = [line.split('DELETE FROM public.', 1)[1].split(' ', 1)[0] for line in teardown.splitlines()]
        self.assertEqual(tables, ['invoice_file', 'order_doc', 'department', 'tenant'])
        validate_teardown_sql(teardown, set(catalog), column_validator=nullable)

        # With primary_file_id populated via backfill UPDATE, cycle break UPDATE is emitted first.
        setup_cycle = setup + "UPDATE public.order_doc SET primary_file_id = 4 WHERE id = 3;"
        teardown_cycle = build_teardown_sql(setup_cycle, catalog=catalog, column_validator=nullable)
        lines = teardown_cycle.splitlines()
        self.assertTrue(lines[0].startswith('UPDATE public.order_doc SET primary_file_id = NULL WHERE '))
        delete_tables = [line.split('DELETE FROM public.', 1)[1].split(' ', 1)[0] for line in lines[1:]]
        self.assertEqual(delete_tables, ['invoice_file', 'order_doc', 'department', 'tenant'])
        validate_teardown_sql(teardown_cycle, set(catalog), column_validator=nullable)

        # Unbreakable non-nullable cycle raises a clear error asking for explicit teardownSql.
        with self.assertRaisesRegex(ValueError, '不可空循环外键'):
            build_teardown_sql(setup_cycle, catalog=catalog, column_validator=lambda *_: False)

    def test_direct_data_agent_auto_generates_omitted_teardown_sql(self):
        from tempfile import TemporaryDirectory
        from schemas import PreparedData
        from tools.direct_data import DirectDataAgent
        env = Mock()
        env.platform = 'generic'
        env.state = {'id': 'env-1'}
        env.connect.return_value.config.data_source_id = 'ds-1'
        env.relation_snapshot = None
        env.registered_tables.return_value = []
        env.nullable_foreign_key.return_value = False
        env.foreign_keys.return_value = []
        env.resources.dry_run_pair.return_value = {'ok': True, 'registered_rows': 2, 'rolled_back': True}
        generator = Mock()
        generator.prepare.return_value = PreparedData(CREATOR)
        generator.describe.return_value = {
            'status': 'GENERATED', 'reason': 'ok', 'dataSummary': 'ok', 'expectedSetupRows': 2,
            'inspectedTables': ['tenant', 'department'], 'testData': {},
            'uiAccess': {'reads': ['department'], 'writes': [], 'unknown': [], 'targets': {}},
            'setupSql': 'INSERT INTO public.tenant (id) VALUES (1); INSERT INTO public.department (id, tenant_id) VALUES (2, 1);',
            'teardownSql': '',
        }
        catalog = {
            'tenant': {'foreign_keys': []},
            'department': {'foreign_keys': [{'schema': 'public', 'table': 'tenant', 'columns': ['tenant_id'], 'keys': ['id']}]},
        }
        agent = DirectDataAgent(env, generator)
        with TemporaryDirectory() as directory:
            context = RunContext(CREATOR, 'case', Path(directory))
            prepared = agent.prepare('req', context, ui_catalog=catalog)
        plan = agent.describe(prepared)
        self.assertEqual(plan['validation_status'], 'PAIR_PREFLIGHT_PASSED')
        delete_tables = [line.split('DELETE FROM public.', 1)[1].split(' ', 1)[0]
                         for line in plan['teardownSql'].splitlines()]
        self.assertEqual(delete_tables, ['department', 'tenant'])


class PairedSQLExecutionTests(unittest.TestCase):
    def test_service_setup_checks_count_inside_rollback_boundary(self):
        from runtime.sql_lifecycle import setup_query
        context = RunContext(CREATOR, 'case', Path('.'))
        sql = setup_query("INSERT INTO public.card(name) VALUES ('new');", 1, context)
        self.assertIn('EXCEPTION WHEN OTHERS', sql)
        self.assertIn('SETUP_ROW_COUNT_MISMATCH', sql)
        self.assertIn("rolled_back'''',true", sql)
        self.assertIn('data_control.apply_setup', sql)

    def test_service_teardown_seals_run_without_ledger_cleanup_function(self):
        from runtime.sql_lifecycle import lifecycle_query
        context = RunContext(CREATOR, 'case', Path('.'))
        sql = lifecycle_query(None, cleanup_sql(), context, seal=True)
        self.assertIn('UPDATE data_control.runs', sql)
        self.assertIn('closed_at=clock_timestamp()', sql)
        self.assertNotIn('cleanup_resources(', sql)
        self.assertNotIn('finish_run(', sql)

    def test_adapter_sends_both_sqls_in_one_request_and_checks_teardown_phase(self):
        env = DirectEnvironment()
        context = RunContext(CREATOR, 'case', Path('.'), lease_id=OWNER)
        result = {'run_id': OWNER, 'creator_run_id': CREATOR, 'ok': False, 'rolled_back': True,
                  'sqlstate': '23514', 'phase': 'teardown', 'table': 'card', 'constraint': 'teardown_residue'}
        env.query = Mock(side_effect=['true', json.dumps({'execution': {
            'run_id': OWNER, 'creator_run_id': CREATOR, 'executed': True}, 'lifecycle': result})])
        checked = env.resources.dry_run_pair('INSERT input', 'DELETE input', context)
        self.assertEqual(checked['phase'], 'teardown')
        sql = env.query.call_args.args[0]
        self.assertIn('data_control.apply_setup(', sql)
        self.assertIn('SQL_PAIR_ROLLBACK', sql)
        self.assertIn('INSERT input', sql)
        self.assertIn('DELETE input', sql)


    def test_cycle_column_requires_both_real_nullability_and_a_physical_fk(self):
        env = DirectEnvironment()
        env.table_structure = Mock(return_value={'columns': [{'name': 'cover_attachment_id', 'nullable': 'YES'}]})
        env.foreign_keys = Mock(return_value=[{'column': 'cover_attachment_id'}])
        self.assertTrue(env.nullable_foreign_key('card', 'cover_attachment_id'))
        env.foreign_keys.return_value = []
        self.assertFalse(env.nullable_foreign_key('card', 'cover_attachment_id'))
        env.foreign_keys.return_value = [{'column': 'cover_attachment_id'}]
        env.table_structure.return_value['columns'][0]['nullable'] = 'NO'
        self.assertFalse(env.nullable_foreign_key('card', 'cover_attachment_id'))

    def test_ui_cleanup_deletes_leaves_before_on_demand_nullable_unlink(self):
        from runtime.ui_cleanup import ui_cleanup_sql
        sql = ui_cleanup_sql(OWNER, CREATOR)
        loop_pos = sql.index('LOOP\n            remaining := 0;')
        stall_pos = sql.index('IF previous_count IS NOT NULL AND remaining>=previous_count THEN')
        unlink_pos = sql.index('FOR unlink_phase IN 1..2 LOOP')
        blocked_pos = sql.index("RAISE EXCEPTION 'UI_CLEANUP_DEPENDENCY_BLOCKED'")
        delete_pos = sql.index('EXECUTE format(')
        # No eager unlink before entering the leaf-first DELETE loop.
        self.assertLess(loop_pos, stall_pos)
        self.assertLess(stall_pos, unlink_pos)
        self.assertLess(unlink_pos, blocked_pos)
        self.assertNotIn('UPDATE public.%I', sql[:stall_pos])
        self.assertIn('EXIT WHEN unlink_phase=2 AND unlinked_total>0;', sql)
        self.assertIn('EXCEPTION WHEN check_violation THEN', sql)
        self.assertIn('GET DIAGNOSTICS unlinked = ROW_COUNT;', sql)
        self.assertIn('UI_CLEANUP_CHANGED_SETUP_ROWS', sql)
        self.assertGreater(delete_pos, 0)
