from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from cli import parse_options


class CommandTests(TestCase):
    def test_subcommand_is_required_and_old_full_run_options_are_rejected(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'scenario.md'
            source.write_text('# scenario', encoding='utf-8')
            for argv in ([], [str(source)], ['preprocess', str(source), '--plan-only'],
                         ['preprocess', str(source), '--resume', directory],
                         ['preprocess', str(source), '--worker-accounts', 'accounts.json'],
                         ['preprocess', str(source), '--browser-backend', 'testerarmy']):
                with self.subTest(argv=argv), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                    parse_options(argv)

    def test_three_commands_have_explicit_distinct_options(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'input.json'
            source.write_text('{}', encoding='utf-8')
            preprocess = parse_options(['preprocess', str(source), '--limit', '1'])
            self.assertEqual(preprocess.command, 'preprocess')
            self.assertFalse(hasattr(preprocess, 'worker_accounts'))
            self.assertEqual(parse_options(['serve', str(source), '--port', '0']).command, 'serve')
            self.assertEqual(parse_options(['execute', str(source), '--workers', '2']).command, 'execute')
