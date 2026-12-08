import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock

from config import BrowserConfig
from schemas import RunContext
from tools.browser_cli import BrowserCLI


class BrowserContextTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.cli = BrowserCLI()
        self.cli.directory = Path(self.tmp.name)
        self.cli.provenance = {}
        self.cli.budget = BrowserConfig()
        self.cli.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', self.cli.directory)
        self.cli.environment = Mock()
        self.cli.tools = Mock()
        self.cli.tools.browser.state = {'app': {'baseUrl': 'http://localhost:1337'}}

    def test_formal_guide_preserves_native_source_and_hashes_but_returns_concise_instructions(self):
        raw = 'Complete live native guide\n' * 2000
        self.cli.tools.browser.command.return_value = raw
        for args in (['skills', 'get', 'core'], ['skills', 'get', 'core', '--full']):
            result = self.cli._cli(args)
            self.assertLess(len(result['output']), 6000)
            self.assertIn('record_check', result['output'])
            self.assertIn('fill', result['output'])
            saved = json.loads((self.cli.directory / 'core-guide.json').read_text(encoding='utf-8'))
            self.assertEqual(saved['output'], raw)
            self.assertEqual(saved['model_output'], result['output'])
            self.assertEqual(saved['sha256'], hashlib.sha256(raw.encode()).hexdigest())
            self.assertEqual(saved['model_sha256'], hashlib.sha256(result['output'].encode()).hexdigest())
            self.cli.tools.browser.command.assert_called_with(*args)

    def test_html_is_fully_saved_and_large_return_has_narrowing_guidance(self):
        raw = '<main>' + '描述' * 7000 + '<button>last target</button></main>'
        self.cli.tools.browser.command.return_value = raw
        result = self.cli._cli(['get', 'html', 'main'])
        self.assertEqual(result['output'], raw[:6000])
        self.assertTrue(result['truncated'])
        self.assertEqual(result['total_chars'], len(raw))
        self.assertIn('选择器', result['guidance'])
        saved = json.loads(Path(result['evidence_ref']).read_text(encoding='utf-8'))
        self.assertEqual(saved['output'], raw)
        self.assertEqual(saved['command'], ['get', 'html', 'main'])
        self.assertEqual(saved['sha256'], hashlib.sha256(raw.encode()).hexdigest())
        self.cli.tools.browser.command.return_value = '<button>last target</button>'
        local = self.cli._cli(['get', 'html', 'main button'])
        self.assertEqual(local['output'], '<button>last target</button>')
        self.assertFalse(local['truncated'])
        self.assertNotEqual(local['evidence_ref'], result['evidence_ref'])

    def test_smaller_configured_budget_still_limits_html(self):
        self.cli.budget = BrowserConfig(snapshot_chars=1000)
        self.cli.tools.browser.command.return_value = 'x' * 8000
        self.assertEqual(len(self.cli._cli(['get', 'html', 'body'])['output']), 1000)

    def test_html_options_do_not_bypass_budget_or_evidence(self):
        raw = '<main>' + 'x' * 9000 + '</main>'
        self.cli.tools.browser.command.return_value = raw
        for args in (['get', '--json', 'html', 'body'],
                     ['get', '--exact', 'html', 'body'],
                     ['get', '--json', '--exact', 'html', 'body'],
                     ['get', 'html', 'body', '--json']):
            with self.subTest(args=args):
                result = self.cli._cli(args)
                self.assertEqual(result['output'], raw[:6000])
                self.assertTrue(result['truncated'])
                self.assertEqual(result['total_chars'], len(raw))
                self.assertIn('选择器', result['guidance'])
                saved = json.loads(Path(result['evidence_ref']).read_text(encoding='utf-8'))
                self.assertEqual(saved['output'], raw)
                self.assertEqual(saved['command'], args)
                self.assertEqual(saved['sha256'], hashlib.sha256(raw.encode()).hexdigest())
                self.cli.tools.browser.command.assert_called_with(*args)

    def test_snapshot_and_single_network_detail_keep_existing_limit(self):
        raw = 'x' * 20000
        self.cli.tools.browser.command.return_value = raw
        for args in (['snapshot', '-c'], ['network', 'request', 'request-1']):
            result = self.cli._cli(args)
            self.assertEqual(result['output'], raw)
            self.assertFalse(result['truncated'])
