from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from parsers.markdown_parser import read_scenario
from tests.support import make_document


class MarkdownInputTests(TestCase):
    def test_original_cases_and_preconditions_are_preserved(self):
        with TemporaryDirectory() as directory:
            document = make_document(Path(directory))
            self.assertEqual(len(document.cases), 2)
            self.assertEqual(document.cases[0].preconditions, '存在基础用户')
            self.assertEqual(document.cases[1].steps, '1. 查询基础用户')

    def test_retired_resource_declarations_are_rejected(self):
        with TemporaryDirectory() as directory:
            document = make_document(Path(directory))
            path = Path(document.source_path)
            path.write_text(path.read_text(encoding='utf-8').replace('存在基础用户',
                '```e2e-resources\n{"writes": []}\n```'), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, '已停用'):
                read_scenario(path)
