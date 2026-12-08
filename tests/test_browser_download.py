import io
import json
import os
import tarfile
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest import skipUnless
from unittest.mock import Mock, patch

from config import BrowserConfig
from schemas import RunContext
from tools.browser_cli import BrowserCLI
from tools.browser_download import DownloadTimeoutError


class BrowserDownloadTests(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.cli = BrowserCLI()
        self.cli.context = RunContext('11111111-1111-4111-8111-111111111111', 'case#1', self.root)
        self.cli.directory = self.root
        self.cli.phase = 'execution'
        self.cli.budget = BrowserConfig()
        self.cli.tools = Mock()
        self.cli.tools.browser.download_directory = self.root / 'downloads'
        self.cli.tools.browser.download_directory.mkdir()
        self.cli.tools.browser.command_timeout = .05
        self.cli.tools.browser.deadline = None

    def produce(self, name, content):
        def click(*args):
            self.assertEqual(args, ('click', '@export'))
            (self.root / 'downloads' / name).write_bytes(content)
            return 'Done'
        self.cli.tools.browser.command.side_effect = click

    def result(self):
        result = self.cli._cli(['download', '@export'])
        return result, json.loads(result['output'])

    def test_csv_keeps_browser_filename_and_counts_multiline_records(self):
        raw = b'name,note\r\na,"two\r\nlines"\r\nb,plain\r\n'
        self.produce('actual-export.csv', raw)
        result, value = self.result()
        self.assertEqual(value['filename'], 'actual-export.csv')
        self.assertEqual(value['extension'], '.csv')
        self.assertEqual(value['bytes'], len(raw))
        self.assertEqual(value['line_count'], 4)
        self.assertEqual(value['csv_data_rows'], 2)
        self.assertEqual(value['csv_header'], ['name', 'note'])
        self.assertEqual(Path(result['file_ref']).read_bytes(), raw)
        self.assertTrue(Path(result['evidence_ref']).is_file())
        self.cli.tools.browser.command.assert_called_once()

    def test_archive_names_are_observed_without_extracting_even_unsafe_members(self):
        for extension in ('.zip', '.tgz', '.tar.gz'):
            with self.subTest(extension=extension):
                data = io.BytesIO()
                if extension == '.zip':
                    with zipfile.ZipFile(data, 'w') as archive:
                        archive.writestr('../escaped.txt', 'untrusted')
                        archive.writestr('board.json', '{}')
                else:
                    with tarfile.open(fileobj=data, mode='w:gz') as archive:
                        for name in ('../escaped.txt', 'board.json'):
                            info = tarfile.TarInfo(name); info.size = 2
                            archive.addfile(info, io.BytesIO(b'{}'))
                self.produce('board' + extension, data.getvalue())
                _, value = self.result()
                self.assertEqual(value['entries'], ['../escaped.txt', 'board.json'])
                self.assertEqual(value['format'], 'zip' if extension == '.zip' else 'tar.gz')
                self.assertFalse((self.root / 'escaped.txt').exists())
                self.assertFalse((self.root / 'downloads/board.json').exists())

    def test_preview_and_serialized_model_output_obey_observation_budget(self):
        self.cli.budget = BrowserConfig(snapshot_chars=1000)
        self.produce('large.txt', ('quoted "content"\n' * 2000).encode())
        result, value = self.result()
        self.assertLessEqual(len(result['output']), 1000)
        self.assertTrue(result['truncated'])
        self.assertEqual(value['line_count'], 2000)
        self.assertGreater(Path(result['file_ref']).stat().st_size, 1000)

    def test_invalid_text_and_broken_archives_are_reported_without_losing_original(self):
        for name, content, status in (('bad.csv', b'\xff\xfe\x00', 'unsupported_encoding'),
                                      ('bad.zip', b'not a zip', 'invalid_archive')):
            with self.subTest(name=name):
                self.produce(name, content)
                result, value = self.result()
                self.assertEqual(value['preview_status'], status)
                self.assertEqual(Path(result['file_ref']).read_bytes(), content)

    def test_model_cannot_choose_a_path_or_trigger_download_in_other_phases(self):
        for args in (['download'], ['download', '@export', '../outside.csv'],
                     ['download', '@export', '--json'], ['download', '--session=other']):
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.cli._cli(args)
        for phase in ('preparation', 'data_planning', None):
            self.cli.phase = phase
            with self.subTest(phase=phase), self.assertRaises(ValueError):
                self.cli._cli(['download', '@export'])
        self.cli.tools.browser.command.assert_not_called()

    def test_missing_download_times_out_without_retrying_click(self):
        self.cli.tools.browser.command.return_value = 'Done'
        with self.assertRaises(DownloadTimeoutError):
            self.result()
        self.cli.tools.browser.command.assert_called_once_with('click', '@export')

    def test_download_directory_must_match_host_browser_configuration(self):
        self.cli.tools.browser.download_directory = self.root / 'other'
        with self.assertRaises(ValueError):
            self.result()
        self.cli.tools.browser.command.assert_not_called()

    def test_large_text_does_not_invent_exact_counts_or_misread_cut_utf8(self):
        self.produce('large.txt', ('描述\n' * 100).encode('utf-8'))
        with patch('tools.browser_download.MAX_SCAN_BYTES', 20):
            _, value = self.result()
        self.assertEqual(value['preview_status'], 'scan_limit')
        self.assertIsNone(value['line_count'])
        self.assertIsNone(value['sha256'])
        self.assertTrue(value['preview'].startswith('描述'))

    def test_compressed_tar_scan_has_a_decompressed_byte_limit(self):
        data = io.BytesIO()
        with tarfile.open(fileobj=data, mode='w:gz') as archive:
            info = tarfile.TarInfo('large.bin'); info.size = 65536
            archive.addfile(info, io.BytesIO(b'\0' * info.size))
            archive.addfile(tarfile.TarInfo('unreached.txt'))
        self.produce('large.tgz', data.getvalue())
        with patch('tools.browser_download.MAX_SCAN_BYTES', 16384):
            _, value = self.result()
        self.assertEqual(value['preview_status'], 'scan_limit')
        self.assertTrue(value['entries_truncated'])
        self.assertNotIn('unreached.txt', value['entries'])

    def test_multiple_completed_files_are_not_arbitrarily_selected(self):
        def click(*args):
            for name in ('one.csv', 'two.csv'):
                (self.root / 'downloads' / name).write_text('header\n', encoding='utf-8')
            return 'Done'
        self.cli.tools.browser.command.side_effect = click
        with self.assertRaisesRegex(ValueError, '多份下载'):
            self.result()
        self.cli.tools.browser.command.assert_called_once()

    def test_partial_download_is_not_mistaken_for_a_completed_file(self):
        self.produce('unfinished.csv.crdownload', b'partial')
        with self.assertRaises(DownloadTimeoutError):
            self.result()

    def test_file_links_are_rejected_before_reading(self):
        self.produce('link.csv', b'not read')
        is_symlink = Path.is_symlink
        with patch.object(Path, 'is_symlink', lambda path: path.name == 'link.csv' or is_symlink(path)):
            with self.assertRaisesRegex(ValueError, '链接'):
                self.result()

    def test_preexisting_files_cannot_satisfy_a_new_download(self):
        (self.root / 'downloads' / 'old.csv').write_text('old\n', encoding='utf-8')
        self.cli.tools.browser.command.return_value = 'Done'
        with self.assertRaises(DownloadTimeoutError):
            self.result()

    def test_expired_budget_does_not_click(self):
        self.cli.tools.browser.deadline = 0
        with self.assertRaises(DownloadTimeoutError):
            self.result()
        self.cli.tools.browser.command.assert_not_called()

    def test_csv_header_starting_pk_is_not_a_zip(self):
        self.produce('export.csv', b'PK,name\n1,alpha\n')
        _, value = self.result()
        self.assertEqual(value['format'], 'csv')
        self.assertEqual(value['csv_data_rows'], 1)

    def test_large_valid_csv_field_is_counted_within_scan_budget(self):
        import csv
        before = csv.field_size_limit()
        self.produce('large.csv', ('header\n' + 'x' * 140000 + '\n').encode())
        _, value = self.result()
        self.assertEqual(value['preview_status'], 'complete')
        self.assertEqual(value['csv_data_rows'], 1)
        self.assertEqual(csv.field_size_limit(), before)


@skipUnless(os.environ.get('E2E_LOCAL_BROWSER') == '1', 'opt-in real local browser')
class NativeDownloadTests(TestCase):
    def test_real_browser_csv_and_tgz_preserve_filename_and_original_bytes(self):
        import threading
        from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
        from types import SimpleNamespace
        from tools.browser_evidence import AgentBrowserEvidence
        from tools.browser_download import download_directory
        packed = io.BytesIO()
        with tarfile.open(fileobj=packed, mode='w:gz') as archive:
            data = b'{"cards":[]}'
            member = tarfile.TarInfo('board.json'); member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
        files = {'/csv': ('actual-browser.csv', b'name,value\r\nalpha,1\r\n'),
                 '/tgz': ('actual-browser.tgz', packed.getvalue())}
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass
            def do_GET(self):
                self.send_response(200)
                if self.path in files:
                    name, data = files[self.path]
                    self.send_header('Content-Disposition', 'attachment; filename="' + name + '"')
                    self.send_header('Content-Type', 'application/octet-stream')
                else:
                    data = b'<a id="csv" href="/csv">CSV</a><a id="tgz" href="/tgz">TGZ</a>'
                    self.send_header('Content-Type', 'text/html')
                self.send_header('Content-Length', str(len(data)))
                self.end_headers(); self.wfile.write(data)
        server = ThreadingHTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close); self.addCleanup(server.shutdown)
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            address = 'http://127.0.0.1:' + str(server.server_port)
            browser = AgentBrowserEvidence({'app': {'baseUrl': address}})
            browser.download_directory = download_directory(root)
            cli = BrowserCLI(); cli.phase = 'execution'; cli.budget = BrowserConfig()
            cli.context = RunContext('11111111-1111-4111-8111-111111111111', 'local#1', root)
            cli.tools = SimpleNamespace(browser=browser, ensure_browser=lambda: None)
            try:
                browser.started = True; browser.command('open', address)
                for name in ('csv', 'tgz'):
                    result = cli._cli(['download', '#' + name])
                    summary = json.loads(result['output'])
                    expected_name, expected_data = files['/' + name]
                    self.assertEqual(summary['filename'], expected_name)
                    self.assertEqual(Path(result['file_ref']).read_bytes(), expected_data)
                    if name == 'csv':
                        self.assertEqual(summary['csv_data_rows'], 1)
                    else:
                        self.assertEqual(summary['format'], 'tar.gz')
                        self.assertEqual(summary['entries'], ['board.json'])
            finally:
                browser.close()
