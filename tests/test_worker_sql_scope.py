from tests.support import cleanup_sql, logical_snapshot
from adapters import load_platform
import re
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from exceptions import DataPlanRejected
from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from tools.direct_environment import DirectEnvironment
from tools.sql_policy import validate_data_plan


RUN_ID = '11111111-1111-4111-8111-111111111111'


class WorkerSQLScopeTests(TestCase):
    def setUp(self):
        self.env = DirectEnvironment(runtime_state={
            'mode': 'direct', 'app': {'baseUrl': 'http://localhost:1337',
                                     'username': 'worker', 'password': 'secret'},
            'worker': {'user_id': '11', 'project_id': '21', 'board_id': '31'}})
        # These records were created by this case; project membership alone is insufficient.
        self.env.resources.lease_run = self.env.resources.case_run = RUN_ID
        self.env.named_parents = Mock(return_value={})
        self.env.relation_snapshot = {}
        self.parents = {'board': {'31'}, 'card': {'41'}, 'list': {'51'}, 'task': {'61'},
                        'user_account': {'11'}}
        relations = {'list': {'board_id': 'board'},
                     'card': {'board_id': 'board', 'list_id': 'list'},
                     'task': {'card_id': 'card'},
                     'action': {'card_id': 'card', 'user_id': 'user_account'}}
        self.env.foreign_keys = lambda table: [
            {'column': column, 'table': parent, 'schema': 'public', 'key': 'id', 'keys': 1}
            for column, parent in relations.get(table, {}).items()]

        def query(sql):
            self.assertIn('creator_run_id', sql)
            self.assertIn(RUN_ID, sql)
            match = re.search(r"r.table_name=E'([a-z_]+)' AND r.row_id=(\d+)", sql)
            if match:
                return str(match[2] in self.parents[match[1]]).lower()
            self.fail('Unexpected ownership query: ' + sql)

        self.env.query = query

    def validate(self, table, fields):
        fields = {**fields, 'name': "'fixture-" + RUN_ID + "'"}
        plan = {'expectedSetupRows': 1,
                'setupSql': 'INSERT INTO public.%s (%s) VALUES (%s);' % (
                    table, ','.join(fields), ','.join(fields.values())),
                'teardownSql': cleanup_sql(table)}
        return validate_data_plan(plan, RUN_ID, {table}, row_validator=self.env.validate_worker_row,
                                  platform=load_platform('4gaboards'))

    def prepare(self, board_id):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        context = RunContext(RUN_ID, 'case#1', Path(directory.name), 'source')
        self.env.resources = Mock()
        self.env.registered_tables = Mock(return_value=[])
        self.env.resources.dry_run_pair.return_value = {'ok': True, 'rolled_back': True, 'registered_rows': 1}
        self.env.connect = Mock()
        self.env.connect.return_value.config.data_source_id = 1
        generator = Mock()
        generator.prepare.return_value = PreparedData('fixture')
        generator.describe.return_value = {
            'status': 'GENERATED', 'expectedSetupRows': 1, 'inspectedTables': ['list'],
            'setupSql': "INSERT INTO public.list (board_id,name) VALUES (%s,'fixture-%s');" % (board_id, RUN_ID),
            'teardownSql': cleanup_sql('list')}
        agent = DirectDataAgent(self.env, generator)
        return agent, agent.prepare('Create the required fixture', context), context

    def test_list_in_another_workers_board_is_rejected(self):
        with self.assertRaises(ValueError):
            self.validate('list', {'board_id': '32'})

    def test_list_in_own_board_is_allowed_including_casts(self):
        for value in ('31', "'31'::bigint", '+31::integer'):
            with self.subTest(value=value):
                self.assertEqual(self.validate('list', {'board_id': value})['expected_rows'], 1)

    def test_task_in_another_workers_card_is_rejected(self):
        with self.assertRaises(ValueError):
            self.validate('task', {'card_id': '42'})

    def test_every_parent_reference_must_belong_to_own_project(self):
        with self.assertRaises(ValueError):
            self.validate('card', {'board_id': '31', 'list_id': '52'})

    def test_other_worker_user_reference_is_rejected(self):
        with self.assertRaises(ValueError):
            self.validate('action', {'card_id': '41', 'user_id': '12'})
        self.assertEqual(self.validate('action', {'card_id': '41', 'user_id': '11'})['expected_rows'], 1)

    def test_global_rows_and_self_primary_keys_do_not_prove_project_ownership(self):
        for table, row in (('user_account', {}),
                           ('task', {'card_id': 'default'}),
                           ('list', {'board_id': '31', 'unknown_id': '99'})):
            with self.subTest(table=table, row=row), self.assertRaises(ValueError):
                self.validate(table, row)

    def test_data_agent_rejects_foreign_project_before_returning_a_plan(self):
        with self.assertRaises(DataPlanRejected):
            self.prepare('32')
        self.env.resources.execute_setup.assert_not_called()


    def fixture_plan(self, board_id, card_board_id=None):
        name = 'fixture-' + RUN_ID
        return {
            'expectedSetupRows': 3,
            'setupSql': ("INSERT INTO public.list (id,board_id,name) VALUES (71,%s,'%s');"
                         "INSERT INTO public.card (id,board_id,list_id,name) VALUES (81,%s,71,'%s');"
                         "INSERT INTO public.task (id,card_id,name) VALUES (91,81,'%s');")
                        % (board_id, name, card_board_id or board_id, name, name),
            'teardownSql': cleanup_sql(['task','card','list'])}

    def test_earlier_validated_rows_can_anchor_children_in_same_plan(self):
        plan = self.fixture_plan('31')
        self.assertEqual(validate_data_plan(plan, RUN_ID, {'list', 'card', 'task'},
                         row_validator=self.env.validate_worker_row)['expected_rows'], 3)

    def test_explicit_parent_id_casts_work_with_later_children(self):
        plan = self.fixture_plan('31')
        plan['setupSql'] = plan['setupSql'].replace('VALUES (71,', "VALUES ('71'::bigint,")
        self.assertEqual(validate_data_plan(plan, RUN_ID, {'list', 'card', 'task'},
                         row_validator=self.env.validate_worker_row)['expected_rows'], 3)

    def test_audit_user_columns_are_checked_against_project_members(self):
        self.env.relation_snapshot = logical_snapshot(*[
            ('list', column, 'user_account', 'id') for column in ('created_by_id', 'updated_by_id')])
        for column in ('created_by_id', 'updated_by_id'):
            with self.subTest(column=column):
                self.assertEqual(self.validate('list', {'board_id': '31', column: '11'})['expected_rows'], 1)
                with self.assertRaises(ValueError):
                    self.validate('list', {'board_id': '31', column: '12'})

    def test_same_plan_parent_does_not_allow_a_foreign_initial_anchor(self):
        with self.assertRaises(ValueError):
            validate_data_plan(self.fixture_plan('32'), RUN_ID, {'list', 'card', 'task'},
                               row_validator=self.env.validate_worker_row)

    def test_same_plan_parent_does_not_bypass_other_foreign_references(self):
        with self.assertRaises(ValueError):
            validate_data_plan(self.fixture_plan('31', '32'), RUN_ID, {'list', 'card', 'task'},
                               row_validator=self.env.validate_worker_row)
