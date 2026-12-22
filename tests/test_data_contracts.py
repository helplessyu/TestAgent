"""Shared plan parsing keeps the existing wire format and rejection rules."""
import json
import unittest

from contracts.data_plan import parse_data_plan, unique_object
from exceptions import IntegrationError


class DataContractTests(unittest.TestCase):
    def test_json_insert_uses_the_same_contract_as_any_other_table(self):
        sql = "INSERT INTO public.action (id,type,data) VALUES (101,'customEvent',E'{\"nested\":{\"value\":true}}'::jsonb);"
        raw = {'status': 'READY', 'reason': 'model authored', 'setupSql': sql,
               'teardownSql': 'SELECT cleanup();', 'expectedSetupRows': 1}
        self.assertEqual(parse_data_plan(json.dumps(raw))['setupSql'], sql)
        with self.assertRaises(IntegrationError):
            parse_data_plan(json.dumps({**raw, 'setupSql': '', 'actions': [{'operation': 'create'}]}))

    def test_generated_and_blocked_plans_keep_existing_status_and_summary(self):
        raw = {'status': 'READY', 'reason': 'verified schema',
               'setupSql': "INSERT INTO public.demo (name) VALUES ('a');",
               'teardownSql': "DELETE FROM public.demo WHERE name = 'a';",
               'expectedSetupRows': 1, 'testData': {'name': 'a'}}
        self.assertEqual(parse_data_plan(json.dumps(raw)), {
            **raw, 'status': 'GENERATED', 'validation_status': 'NOT_RUN',
            'dataSummary': 'verified schema'})
        self.assertEqual(parse_data_plan('{"status":"FAIL","reason":"missing relation"}'),
                         {'status': 'FAIL', 'reason': 'missing relation',
                          'validation_status': 'NOT_RUN'})

    def test_invalid_pair_count_and_browser_data_keep_existing_error(self):
        raw = {'status': 'READY', 'reason': 'verified schema',
               'setupSql': 'INSERT', 'teardownSql': 'DELETE', 'expectedSetupRows': 1}
        for changes in ({'setupSql': ''}, {'teardownSql': None},
                        {'expectedSetupRows': True}, {'expectedSetupRows': 0},
                        {'testData': []}, {'dataSummary': 1}):
            with self.subTest(changes=changes), self.assertRaises(IntegrationError) as error:
                parse_data_plan(json.dumps({**raw, **changes}))
            self.assertEqual(error.exception.code, 'INVALID_DATA_PLAN')

    def test_summary_budget_applies_to_each_expected_group_member(self):
        data = {m: {'label': 'x' * 9000} for m in ('a', 'b')}
        raw = dict(status='READY', reason='ok', setupSql='INSERT', teardownSql='DELETE',
                   expectedSetupRows=2, testData=data)
        self.assertEqual(parse_data_plan(json.dumps(raw), group_members=('a', 'b'))['testData'], data)
        with self.assertRaises(IntegrationError):
            parse_data_plan(json.dumps(raw))
        data['a']['label'] *= 2
        with self.assertRaises(IntegrationError):
            parse_data_plan(json.dumps(raw), group_members=('a', 'b'))

    def test_strict_json_reader_rejects_duplicate_keys_in_nested_objects(self):
        with self.assertRaises(ValueError):
            json.loads('{"testData":{"name":"a","name":"b"}}',
                       object_pairs_hook=unique_object)
