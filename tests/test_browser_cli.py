import json
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from tools.browser_cli import BrowserCLI


class BrowserCLIOutputTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cli = BrowserCLI()
        self.cli.directory = Path(self.tmp.name)
        self.cli.tools = SimpleNamespace(browser=Mock())
        self.cli.budget = SimpleNamespace(snapshot_chars=24000)

    def test_network_list_projects_fields_and_keeps_complete_local_evidence(self):
        request = {'requestId': 'r1', 'method': 'GET', 'status': 200, 'url': 'http://localhost/api/actions',
                   'resourceType': 'XHR', 'headers': {'X-Test': 'x' * 16000},
                   'responseHeaders': {'Server': 'test'}, 'responseBody': 'large body'}
        raw = json.dumps({'success': True, 'data': {'requests': [request], 'lifecycle': {'reused': True},
                                                 'truncated': True}, 'error': None})
        self.cli.tools.browser.command.return_value = raw
        result = self.cli._cli(['network', 'requests'])
        data = json.loads(result['output'])
        self.assertEqual(data['data']['requests'], [{key: request[key] for key in
            ('requestId', 'method', 'status', 'url', 'resourceType')}])
        self.assertTrue(data['data']['truncated'])
        self.assertNotIn('lifecycle', data['data'])
        self.assertLess(len(result['output']), 500)
        saved = json.loads(Path(result['evidence_ref']).read_text(encoding='utf-8'))
        self.assertEqual(saved['output'], raw)
        self.assertEqual(saved['sha256'], hashlib.sha256(raw.encode('utf-8')).hexdigest())

    def test_request_details_and_errors_remain_intact(self):
        for args, value in [(['network', 'request', 'r1'], {'success': True, 'data': {
            'headers': {'X-Test': 'value'}, 'responseBody': '{"pageSize":25}'}}),
            (['network', 'requests'], {'success': False, 'data': None, 'error': {'message': 'unavailable'}})]:
            with self.subTest(args=args):
                raw = json.dumps(value)
                self.cli.tools.browser.command.return_value = raw
                self.assertEqual(self.cli._cli(args)['output'], raw)

    def test_unrecognized_network_list_is_not_silently_dropped(self):
        self.cli.tools.browser.command.return_value = '{"success":true,"data":{"unexpected":[]}}'
        with self.assertRaises(ValueError):
            self.cli._cli(['network', 'requests'])
