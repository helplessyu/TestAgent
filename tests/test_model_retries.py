import io
import json
import unittest
from http.client import IncompleteRead
from types import SimpleNamespace
from unittest.mock import Mock, call, patch
from urllib.error import HTTPError

from exceptions import IntegrationError
from runtime.metrics import collect_metrics
from schemas import ScenarioCase
from tools.http_client import HttpClient
from tools.model_client import ModelClient


class ModelRetryTests(unittest.TestCase):
    def setUp(self):
        self.client = ModelClient(api_key='synthetic-key')
        self.case = ScenarioCase('case#1', 'case', 'test', '', 'click', 'visible')
        self.response = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
            'case_id': self.case.case_id, 'automation': 'YES', 'needs_db_data': 'NO',
            'reason': 'UI only'})}}]}

    def test_transient_errors_retry_the_same_assessment_request(self):
        for code in ('NETWORK_ERROR', 'HTTP_429', 'HTTP_500', 'HTTP_502', 'HTTP_503', 'HTTP_504'):
            with self.subTest(code=code), patch('time.sleep') as sleep:
                self.client.http.json = Mock(side_effect=[IntegrationError('DeepSeek', code), self.response])
                self.assertEqual(self.client.assess(self.case).reason, 'UI only')
                self.assertEqual(self.client.http.json.call_count, 2)
                calls = self.client.http.json.call_args_list
                self.assertEqual(calls[0], calls[1])
                sleep.assert_called_once_with(1)

    def test_two_retries_have_short_backoff(self):
        self.client.http.json = Mock(side_effect=[IntegrationError('DeepSeek', 'HTTP_502'),
            IntegrationError('DeepSeek', 'NETWORK_ERROR'), self.response])
        with patch('time.sleep') as sleep:
            self.assertEqual(self.client.assess(self.case).reason, 'UI only')
        self.assertEqual(self.client.http.json.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(1), call(2)])

    def test_exhausted_retries_raise_the_last_error(self):
        errors = [IntegrationError('DeepSeek', code) for code in ('HTTP_502', 'HTTP_503', 'HTTP_504')]
        self.client.http.json = Mock(side_effect=errors)
        with patch('time.sleep') as sleep, self.assertRaises(IntegrationError) as caught:
            self.client.assess(self.case)
        self.assertIs(caught.exception, errors[-1])
        self.assertEqual(self.client.http.json.call_count, 3)
        self.assertEqual(sleep.call_args_list, [call(1), call(2)])

    def test_permanent_errors_are_not_retried(self):
        for code in ('HTTP_400', 'HTTP_401', 'HTTP_403', 'HTTP_404', 'HTTP_422',
                     'INVALID_JSON', 'RESPONSE_TOO_LARGE'):
            with self.subTest(code=code), patch('time.sleep') as sleep:
                error = IntegrationError('DeepSeek', code)
                self.client.http.json = Mock(side_effect=error)
                with self.assertRaises(IntegrationError) as caught:
                    self.client.assess(self.case)
                self.assertIs(caught.exception, error)
                self.client.http.json.assert_called_once()
                sleep.assert_not_called()

    def test_invalid_assessment_is_not_retried(self):
        self.client.http.json = Mock(return_value={'choices': []})
        with patch('time.sleep') as sleep, self.assertRaisesRegex(IntegrationError, 'INVALID_ASSESSMENT'):
            self.client.assess(self.case)
        self.client.http.json.assert_called_once()
        sleep.assert_not_called()

    def test_document_planning_uses_the_same_retry_policy(self):
        response = {'choices': [{'finish_reason': 'stop', 'message': {'content': '{"cases":[]}'}}]}
        self.client.http.json = Mock(side_effect=[IntegrationError('DeepSeek', 'HTTP_429'), response])
        document = SimpleNamespace(scenario_id='case', title='test', cases=[self.case])
        with patch('time.sleep') as sleep:
            self.assertEqual(self.client.plan_document(document), {'cases': []})
        self.assertEqual(self.client.http.json.call_count, 2)
        sleep.assert_called_once_with(1)

    def test_each_http_attempt_is_counted_in_model_metrics(self):
        self.response['usage'] = {'prompt_tokens': 10, 'completion_tokens': 2, 'total_tokens': 12}
        self.client.http.opener.open = Mock(side_effect=[
            HTTPError('https://example.invalid', 502, 'temporary', {}, io.BytesIO()),
            io.BytesIO(json.dumps(self.response).encode())])
        with patch('time.sleep'), collect_metrics() as metrics:
            self.assertEqual(self.client.assess(self.case).reason, 'UI only')
        usage = metrics.snapshot()['model_usage']
        self.assertEqual(usage['requests'], 2)
        self.assertEqual(usage['failed_requests'], 1)
        self.assertEqual(usage['total_tokens'], 12)

    def test_database_http_requests_are_not_retried(self):
        client = HttpClient('Chat2DB', 'http://127.0.0.1:10825')
        client.opener.open = Mock(side_effect=HTTPError(
            'http://127.0.0.1:10825', 503, 'temporary', {}, io.BytesIO()))
        with patch('time.sleep') as sleep, self.assertRaisesRegex(IntegrationError, 'HTTP_503'):
            client.json('/api/rdb/dml/execute', {'sql': 'INSERT INTO test VALUES (1)'})
        client.opener.open.assert_called_once()
        sleep.assert_not_called()

    def test_interrupted_response_read_is_retried(self):
        broken = io.BytesIO()
        broken.read = Mock(side_effect=IncompleteRead(b'partial', 100))
        self.client.http.opener.open = Mock(side_effect=[
            broken, io.BytesIO(json.dumps(self.response).encode())])
        with patch('time.sleep') as sleep:
            self.assertEqual(self.client.assess(self.case).reason, 'UI only')
        self.assertEqual(self.client.http.opener.open.call_count, 2)
        sleep.assert_called_once_with(1)
