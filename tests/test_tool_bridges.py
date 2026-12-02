"""Native browser tools retain authentication and error boundaries."""
import json
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from tools.opencode_tool_bridge import OpenCodeToolBridge


class ToolBridgeProtocolTests(unittest.TestCase):
    def post(self, bridge, payload, headers=None):
        request = Request(bridge.url, data=json.dumps(payload).encode(), headers={
            'Authorization': 'Bearer ' + bridge.token, **(headers or {})})
        with urlopen(request, timeout=3) as response:
            return json.load(response)

    def test_invalid_transport_and_payload_never_reach_callback(self):
        calls = []
        bridge = OpenCodeToolBridge(lambda *args: calls.append(args))
        try:
            for headers in ({'Origin': 'http://example.invalid'},
                            {'Authorization': 'Bearer wrong'}):
                with self.subTest(headers=headers), self.assertRaises(HTTPError) as error:
                    self.post(bridge, {'tool': 'read', 'args': {}}, headers)
                self.assertEqual(error.exception.code, 403)
            with self.assertRaises(HTTPError) as error:
                self.post(bridge, {'unexpected': True})
            self.assertEqual(error.exception.code, 400)
            self.assertEqual(calls, [])
        finally:
            self.assertTrue(bridge.close())

    def test_bridge_preserves_callback_error_format(self):
        def fail(*args):
            raise ValueError('invalid input')

        browser = OpenCodeToolBridge(fail)
        try:
            self.assertEqual(self.post(browser, {'tool': 'read', 'args': {}}),
                             {'ok': False, 'error': 'invalid input'})
        finally:
            self.assertTrue(browser.close())
