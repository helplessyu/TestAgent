import json
import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from exceptions import IntegrationError
from schemas import ScenarioCase
from tools.model_client import ModelClient


class ModelJSONTests(unittest.TestCase):
    def test_assessment_repairs_format_but_keeps_identity_and_field_validation(self):
        client = ModelClient(api_key='test')
        case = ScenarioCase('case#1', 'case', 'test', '', 'click', 'visible')
        value = {'case_id': case.case_id, 'automation': 'YES', 'needs_db_data': 'NO', 'reason': 'UI only'}
        answer = json.dumps(value)[:-1] + ']}'
        self.assertEqual(client._parse_assessment(case, answer).reason, 'UI only')
        for changes in ({'case_id': 'other'}, {'automation': 'MAYBE'}, {'reason': []}):
            with self.subTest(changes=changes), self.assertRaises(IntegrationError):
                client._parse_assessment(case, json.dumps({**value, **changes})[:-1] + ']}')

    def test_document_plan_repairs_model_content(self):
        client = ModelClient(api_key='test')
        client.http = Mock()
        client.http.json.return_value = {'choices': [{'finish_reason': 'stop', 'message': {
            'content': '```json\n{reusable: false, reason: "case isolation",}\n```'}}]}
        document = SimpleNamespace(scenario_id='case', title='test', cases=[
            ScenarioCase('case#1', 'case', 'test', '', 'click', 'visible')])
        self.assertEqual(client.plan_document(document), {'reusable': False, 'reason': 'case isolation'})

    def test_shared_reader_rejects_multiple_objects_and_duplicate_keys(self):
        from contracts.model_json import parse_model_json
        for text in ('{"status":"FAIL"}\n{"status":"PASS"}',
                     '{"status":"FAIL","status":"PASS"}'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_model_json(text)

    def test_shared_reader_does_not_invent_a_result_from_prose(self):
        from contracts.model_json import parse_model_json
        with self.assertRaises(ValueError):
            parse_model_json('The test did not finish.')
