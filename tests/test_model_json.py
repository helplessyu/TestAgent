import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from schemas import ScenarioCase
from tools.model_client import ModelClient


class ModelJSONTests(unittest.TestCase):

    def test_document_plan_repairs_model_content(self):
        client = ModelClient(api_key='test')
        client.http = Mock()
        client.http.json.return_value = {'choices': [{'finish_reason': 'stop', 'message': {
            'content': '```json\n{can_share_base: false, data_requirements: "case isolation",}\n```'}}]}
        document = SimpleNamespace(scenario_id='case', title='test', cases=[
            ScenarioCase('case#1', 'case', 'test', '', 'click', 'visible')])
        self.assertEqual(client.plan_document(document), {'can_share_base': False, 'data_requirements': 'case isolation'})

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
