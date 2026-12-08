import hashlib
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from contracts.browser import evidence_paths
from tools.browser_cli import BrowserCLI


class BrowserUploadTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name).resolve()
        self.cli = BrowserCLI()
        self.cli.context = SimpleNamespace(evidence_dir=self.root)
        self.cli.phase = 'execution'
        self.cli.tools = SimpleNamespace(browser=Mock(), ensure_browser=Mock())
        self.cli.tools.browser.command.return_value = 'Done'

    def upload(self, fixture=None):
        return self.cli._cli(['upload', 'input[type=file]', json.dumps(
            fixture if fixture is not None else {'filename': 'board.json', 'text': '{}'})])

    def test_text_is_written_and_uploaded_once_with_hash_and_manifest(self):
        result = self.upload()
        path = Path(result['file_ref'])
        self.assertEqual(path.read_bytes(), b'{}')
        self.assertTrue(path.is_relative_to(self.root / 'uploads'))
        self.cli.tools.browser.command.assert_called_once_with('upload', 'input[type=file]', str(path))
        manifest = json.loads(Path(result['evidence_ref']).read_text(encoding='utf-8'))
        self.assertEqual(manifest['sha256'], hashlib.sha256(b'{}').hexdigest())
        self.assertEqual(manifest['status'], 'selected')
        self.assertTrue(set((result['file_ref'], result['evidence_ref'])) <= set(self.cli.file_evidence))

    def test_empty_malformed_and_wrong_type_are_preserved_as_evidence(self):
        for fixture, expected in [({'filename': 'empty.json', 'builtin': 'empty'}, b''),
                                  ({'filename': 'broken.json', 'text': '{'}, b'{'),
                                  ({'filename': 'wrong.csv', 'text': 'a,b'}, b'a,b')]:
            with self.subTest(fixture=fixture):
                result = self.upload(fixture)
                self.assertEqual(Path(result['file_ref']).read_bytes(), expected)
                self.assertIn(result['file_ref'], evidence_paths([result['file_ref']], self.root))

    def test_png_and_sized_file(self):
        png = self.upload({'filename': 'image.png', 'builtin': 'png'})
        self.assertTrue(Path(png['file_ref']).read_bytes().startswith(b'\x89PNG\r\n\x1a\n'))
        filled = self.upload({'filename': 'size.bin', 'size_bytes': 1234})
        self.assertEqual(Path(filled['file_ref']).read_bytes(), b'\0' * 1234)

    def test_json_escaping_does_not_reduce_text_byte_budget(self):
        for text in ('"' * 6000, '中' * 2000, '\0' * 6000):
            with self.subTest(text=text[:10]):
                result = self.upload({'filename': 'escaped.txt', 'text': text})
                self.assertEqual(Path(result['file_ref']).read_bytes(), text.encode('utf-8'))

    def test_rejects_paths_reserved_names_invalid_declarations_and_large_content(self):
        fixtures = [{'filename': n, 'text': 'x'} for n in
                    ('../x.json', 'a/b.json', 'a\\b.json', 'C:x.json', '.env', 'CON.txt', 'x.json:secret', 'a.json.', 'manifest.json')]
        fixtures += [{'filename': 'a.json', 'path': '.env'},
                     {'filename': 'a.json', 'text': '{}', 'builtin': 'empty'},
                     {'filename': 'a.json', 'text': '中' * 2100},
                     {'filename': 'a.bin', 'size_bytes': 8388609},
                     {'filename': 'a.bin', 'size_bytes': True},
                     {'filename': 'a.bin', 'size_bytes': -1}]
        for fixture in fixtures:
            with self.subTest(fixture=str(fixture)[:100]), self.assertRaises(ValueError):
                self.upload(fixture)
        self.cli.tools.browser.command.assert_not_called()

    def test_no_paths_extra_options_or_nonexecution_upload(self):
        for phase in ('preparation', None, 'execution'):
            self.cli.phase = phase
            args = ['upload', '#file', 'C:/secrets.env'] if phase == 'execution' else [
                'upload', '#file', '{"filename":"a.txt","text":"x"}']
            with self.assertRaises(ValueError):
                self.cli._cli(args)
        with self.assertRaises(ValueError):
            self.cli._cli(['upload', '#file', '{}', '--json'])
        self.cli.tools.browser.command.assert_not_called()

    def test_directory_links_are_rejected(self):
        original = Path.is_symlink
        with patch.object(Path, 'is_symlink', lambda p: p.name == 'uploads' or original(p)):
            with self.assertRaises(ValueError):
                self.upload()
        self.cli.tools.browser.command.assert_not_called()

    def test_count_and_total_byte_limits_and_repeated_names(self):
        for _ in range(16):
            self.upload({'filename': 'same.txt', 'builtin': 'empty'})
        with self.assertRaises(ValueError):
            self.upload()
        self.assertEqual(len(list((self.root / 'uploads').glob('*/same.txt'))), 16)

    def test_total_byte_limit(self):
        for _ in range(4):
            self.upload({'filename': 'large.bin', 'size_bytes': 8 * 1024 * 1024})
        with self.assertRaises(ValueError):
            self.upload()

    def test_junction_and_existing_fixture_links_are_rejected(self):
        with patch.object(Path, 'is_junction', lambda p: p.name == 'uploads', create=True):
            with self.assertRaises(ValueError):
                self.upload()
        result = self.upload()
        original = Path.is_symlink
        with patch.object(Path, 'is_symlink', lambda p: str(p) == result['file_ref'] or original(p)):
            with self.assertRaises(ValueError):
                self.upload()

    def test_large_selector_does_not_expand_model_receipt(self):
        result = self.cli._cli(['upload', '#' + 'a' * 7000,
                               '{"filename":"a.txt","text":"x"}'])
        self.assertLess(len(result['output']), 6000)

    def test_failure_keeps_file_and_failed_manifest_without_retry(self):
        self.cli.tools.browser.command.side_effect = RuntimeError('failed')
        with self.assertRaises(RuntimeError):
            self.upload()
        self.cli.tools.browser.command.assert_called_once()
        manifests = list((self.root / 'uploads').glob('*/manifest.json'))
        self.assertEqual(len(manifests), 1)
        self.assertEqual(json.loads(manifests[0].read_text())['status'], 'failed')
        self.assertEqual(len(self.cli.file_evidence), 2)


@skipUnless(os.environ.get('E2E_LOCAL_BROWSER') == '1', 'opt-in real local browser')
class NativeUploadTests(TestCase):
    def test_hidden_file_input_receives_original_name_size_and_content(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from tools.browser_evidence import AgentBrowserEvidence
        page = b'''<input id="file" type="file" hidden onchange="const f=this.files[0];
          f.text().then(t=>document.getElementById('result').textContent=f.name+'|'+f.size+'|'+t)">
          <output id="result"></output>'''
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                self.send_response(200)
                self.send_header('Content-Type', 'text/html; charset=utf-8')
                self.end_headers()
                self.wfile.write(page)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        with TemporaryDirectory() as tmp:
            address = 'http://127.0.0.1:' + str(server.server_port)
            browser = AgentBrowserEvidence({'app': {'baseUrl': address}})
            cli = BrowserCLI()
            cli.context = SimpleNamespace(evidence_dir=Path(tmp))
            cli.phase = 'execution'
            cli.tools = SimpleNamespace(browser=browser, ensure_browser=lambda: None)
            try:
                browser.started = True
                browser.command('open', address)
                for fixture, expected in [({'filename': 'board.json', 'text': '{"lists":[],"cards":[]}'},
                                           'board.json|23|{"lists":[],"cards":[]}'),
                                          ({'filename': 'empty.json', 'builtin': 'empty'}, 'empty.json|0|')]:
                    result = cli._cli(['upload', '#file', json.dumps(fixture)])
                    browser.command('wait', '--text', expected)
                    self.assertEqual(browser.command('get', 'text', '#result').strip(), expected)
                    self.assertTrue(Path(result['evidence_ref']).is_file())
            finally:
                browser.close()
