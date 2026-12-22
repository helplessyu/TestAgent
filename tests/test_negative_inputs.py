import re
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock

from runtime.case_pages import validate_case_page
from schemas import RunContext
from adapters.fourgaboards.api_probe import APIProbe


OWNER = '11111111-1111-4111-8111-111111111111'
CASE = '22222222-2222-4222-8222-222222222222'
OTHER = '33333333-3333-4333-8333-333333333333'
BASE = 'http://localhost:1337'


class NegativeInputTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.context = RunContext(CASE, 'case#1', Path(self.tmp.name), lease_id=OWNER)
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.executescript("""
            ATTACH DATABASE ':memory:' AS public;
            ATTACH DATABASE ':memory:' AS data_control;
            CREATE TABLE data_control.resources
                (run_id TEXT, creator_run_id TEXT, table_name TEXT, row_id INTEGER, retired BOOLEAN);
        """)
        for table in ('card', 'board', 'project', 'label'):
            self.db.execute(f'CREATE TABLE public."{table}" (id INTEGER PRIMARY KEY)')
        self.environment = SimpleNamespace(query=self.query,
            table_structure=lambda table: {'columns': [{'name': 'id', 'type': 'int8'}]},
            case_data=SimpleNamespace(sample_rows=lambda *args, **kwargs: []))
        from adapters import load_platform
        self.environment.platform = load_platform('4gaboards')

    def query(self, sql):
        # Exercise emitted SELECT logic locally; only PostgreSQL scalar casts differ.
        sql = re.sub(r'::(?:uuid|text)\b', '', sql)
        sql = re.sub(r"\bE'", "'", sql)
        result = self.db.execute(sql).fetchone()[0]
        return 'true' if result else 'false'

    def row(self, table, row_id, *, creator=None, owner=OWNER, retired=False):
        self.db.execute(f'INSERT INTO public."{table}" VALUES (?)', (row_id,))
        if creator is not None:
            self.db.execute('INSERT INTO data_control.resources VALUES (?,?,?,?,?)',
                            (owner, creator, table, row_id, retired))

    def test_absent_resource_pages_are_valid_negative_inputs(self):
        for route in ('cards', 'boards', 'projects'):
            with self.subTest(route=route):
                validate_case_page(self.environment, self.context, BASE + '/' + route + '/99', BASE)

    def test_project_settings_checks_foreign_owned_and_absent_targets(self):
        self.row('project', 71)
        self.row('project', 72, creator=CASE)
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, BASE + '/projects/71/settings', BASE)
        for row_id in ('72', '99'):
            with self.subTest(row_id=row_id):
                validate_case_page(self.environment, self.context, BASE + '/projects/' + row_id + '/settings', BASE)

    def test_resource_case_and_slash_variants_keep_ownership_checks(self):
        for route, table in (('cards', 'card'), ('boards', 'board'), ('projects', 'project')):
            self.row(table, 71)
            self.row(table, 72, creator=CASE)
            for prefix in ('/' + route.upper() + '/', '//' + route + '/',
                           '/' + route + '//', '//' + route.upper() + '//'):
                with self.subTest(prefix=prefix):
                    with self.assertRaises(ValueError):
                        validate_case_page(self.environment, self.context, BASE + prefix + '71', BASE)
                    validate_case_page(self.environment, self.context, BASE + prefix + '72', BASE)
                    validate_case_page(self.environment, self.context, BASE + prefix + '99', BASE)

    def test_long_leading_zeros_do_not_hide_an_existing_foreign_id(self):
        self.row('card', 71)
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, BASE + '/cards/' + '0' * 5000 + '71', BASE)

    def test_owned_pages_pass_but_existing_foreign_pages_are_rejected(self):
        self.row('card', 71, creator=CASE)
        validate_case_page(self.environment, self.context, BASE + '/cards/71', BASE)
        for row_id, kwargs in [(72, {}), (73, {'creator': OTHER}),
                               (74, {'creator': CASE, 'owner': OTHER})]:
            self.row('card', row_id, **kwargs)
            with self.subTest(row_id=row_id), self.assertRaises(ValueError):
                validate_case_page(self.environment, self.context, BASE + '/cards/' + str(row_id), BASE)

    def test_deleted_own_page_passes_but_reused_foreign_id_is_rejected(self):
        self.row('card', 71, creator=CASE, retired=True)
        self.db.execute('DELETE FROM public.card WHERE id=71')
        validate_case_page(self.environment, self.context, BASE + '/cards/71', BASE)
        self.row('card', 71)
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, BASE + '/cards/71', BASE)

    def test_bigint_overflow_never_requires_a_database_lookup(self):
        self.environment.query = Mock(side_effect=AssertionError('out-of-range lookup'))
        for value in ('9223372036854775808', '-9223372036854775809', '9' * 5000):
            with self.subTest(length=len(value)):
                validate_case_page(self.environment, self.context, BASE + '/cards/' + value, BASE)

    def test_largest_bigint_still_checks_for_foreign_data(self):
        self.row('card', 9223372036854775807)
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, BASE + '/cards/9223372036854775807', BASE)

    def test_other_case_deleted_resource_is_not_an_unclaimed_negative_input(self):
        for owner, creator in ((OWNER, OTHER), (OTHER, CASE)):
            with self.subTest(owner=owner, creator=creator):
                self.db.execute('DELETE FROM data_control.resources')
                self.db.execute('INSERT INTO data_control.resources VALUES (?,?,?,?,?)',
                                (owner, creator, 'card', 99, True))
                with self.assertRaises(ValueError):
                    validate_case_page(self.environment, self.context, BASE + '/cards/99', BASE)

    def test_encoded_resource_id_cannot_bypass_foreign_page_check(self):
        self.row('card', 71)
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, BASE + '/cards/%37%31', BASE)

    def test_database_failure_does_not_mean_resource_absence(self):
        self.environment.query = Mock(side_effect=RuntimeError('database unavailable'))
        with self.assertRaisesRegex(RuntimeError, 'database unavailable'):
            validate_case_page(self.environment, self.context, BASE + '/cards/99', BASE)

    def test_external_negative_page_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_case_page(self.environment, self.context, 'https://other.test/cards/99', BASE)

    def test_planning_observation_still_requires_registered_targets(self):
        probe = APIProbe(self.environment, self.context)
        for table in ('card', 'board', 'project', 'label'):
            with self.subTest(table=table):
                result = probe.run({'action': 'observe', 'table': table, 'id': '99'})
                self.assertFalse(result['ok'])

    def test_observation_cannot_read_an_existing_foreign_record(self):
        self.row('label', 71)
        result = APIProbe(self.environment, self.context).run(
            {'action': 'observe', 'table': 'label', 'id': '71'})
        self.assertFalse(result['ok'])

    def test_probe_writes_still_require_live_owned_targets_and_parents(self):
        probe = APIProbe(self.environment, self.context)
        for table in ('card', 'board', 'label'):
            with self.subTest(table=table), self.assertRaises(ValueError):
                probe._owned(table, '99')
