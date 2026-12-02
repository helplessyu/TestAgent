import json
import struct
import unittest
import zlib
from pathlib import Path
from tempfile import TemporaryDirectory

from schemas import RunContext, ScenarioCase
from tools.testerarmy_browser import result_from_run
from runtime.html_report import write_html


def png_pixel():
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(b'\x00\x00\xff\x00')) + chunk(b'IEND', b''))


class ScreenshotEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.native = self.root / 'testerarmy'
        self.results = self.native / 'output/results/case/attempt-1'
        self.results.mkdir(parents=True)
        self.case = ScenarioCase('case#1', 'case', 'pagination', 'ready', 'click Next', '1. second page')
        self.context = RunContext('run', 'case#1', self.root, 'source')
        self.identity = {'run_id': 'run', 'case_id': 'case#1', 'source_hash': 'source'}

    def make_report(self, *, stage='verification', failed=False):
        (self.native / 'preparation.json').write_text(json.dumps({**self.identity,
            'status': 'READY', 'observed': 'target ready', 'observation': {'tree': 'target'}}))
        (self.results / 'verified.png').write_bytes(png_pixel())
        (self.native / 'check-1.json').write_text('{"observed":"second page"}')
        (self.native / 'checks.json').write_text(json.dumps({**self.identity, 'checks': [{
            'expectation_index': 1, 'status': 'PASS', 'observed': 'second page', 'evidence_refs': ['check-1.json']}]}))
        self.native_report = {'run': {'status': 'failed' if failed else 'passed', 'exitCode': int(failed), 'errors': [],
            'results': [{'selected': True, 'file': 'scenario.e2e.ts', 'titlePath': ['case#1'],
                'status': 'failed' if failed else 'passed', 'attempts': [{'artifacts': [{
                    'id': 'photo1', 'kind': 'screenshot', 'path': 'case/attempt-1/verified.png',
                    'mediaType': 'image/png', 'redaction': 'complete'}]}]}]}}
        (self.native / 'output/report.json').write_text(json.dumps(self.native_report))
        if failed:
            self.native_report['run']['results'][0]['attempts'][0]['failure'] = {'screenshot': 'photo1'}
            (self.native / 'output/report.json').write_text(json.dumps(self.native_report))
        self.manifest = {**self.identity, 'screenshots': [{'artifact_id': 'photo1', 'stage': stage,
            'label': '预期 1 · PASS', 'note': '第二页已显示 <script>alert(1)</script>', 'expectation_index': 1}]}
        (self.native / 'screenshots.json').write_text(json.dumps(self.manifest))

    def test_native_photo_reaches_check_evidence_and_gallery_with_stage_caption(self):
        self.make_report()
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(result.status, 'PASS')
        self.assertIn(str(self.results / 'verified.png'), result.checks[0]['evidence_refs'])
        output = self.root / 'report.html'
        write_html({'documents': [{'cases': [{'case': {'case_id': 'case#1', 'expected': '1. second page'},
            'run_id': 'run', 'status': 'PASS', 'artifacts_dir': str(self.root),
            'browser_result': {'status': 'PASS', 'checks': list(result.checks), 'evidence': list(result.evidence)}}]}]}, output)
        page = output.read_text(encoding='utf-8')
        self.assertIn('<img ', page)
        self.assertIn('预期核验', page)
        self.assertIn('预期 1 · PASS', page)
        self.assertIn('&lt;script&gt;alert(1)&lt;/script&gt;', page)
        self.assertNotIn('未记录可用截图', page)
        self.assertNotIn('print-report', page)

    def test_stage_photo_is_visible_even_without_expectation_index(self):
        self.make_report(stage='preparation')
        self.manifest['screenshots'][0].pop('expectation_index')
        self.manifest['screenshots'][0].update(label='前置准备完成', note='已显示两页')
        (self.native / 'screenshots.json').write_text(json.dumps(self.manifest))
        result_from_run(self.case, self.context, 0)
        index = json.loads((self.root / 'screenshot-index.json').read_text())
        self.assertEqual(index['screenshots'][0]['stage'], 'preparation')
        self.assertEqual(index['screenshots'][0]['label'], '前置准备完成')

    def test_wrong_run_and_paths_outside_evidence_are_never_used(self):
        self.make_report()
        self.manifest['run_id'] = 'other'
        (self.native / 'screenshots.json').write_text(json.dumps(self.manifest))
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(result.status, 'PASS')
        self.assertFalse(any(ref.endswith('.png') for ref in result.evidence))
        self.manifest['run_id'] = 'run'
        (self.native / 'screenshots.json').write_text(json.dumps(self.manifest))
        self.native_report['run']['results'][0]['attempts'][0]['artifacts'][0]['path'] = '../../../../outside.png'
        (self.native / 'output/report.json').write_text(json.dumps(self.native_report))
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(result.status, 'PASS')
        self.assertFalse(any(ref.endswith('.png') for ref in result.evidence))

    def test_native_failure_screenshot_is_indexed_when_no_custom_manifest_exists(self):
        self.make_report(failed=True)
        (self.native / 'screenshots.json').unlink()
        result = result_from_run(self.case, self.context, 1)
        self.assertEqual(result.status, 'FAIL')
        index = json.loads((self.root / 'screenshot-index.json').read_text())
        self.assertEqual(index['screenshots'][0]['stage'], 'failure')
        self.assertIn('失败现场', index['screenshots'][0]['label'])

    def test_rejected_tool_photo_is_not_mislabeled_as_native_failure(self):
        self.make_report(failed=True)
        (self.native / 'screenshots.json').unlink()
        (self.results / 'orphan-verification.png').write_bytes(png_pixel())
        self.native_report['run']['results'][0]['attempts'][0]['artifacts'].append({
            'id': 'rejected-tool-photo', 'kind': 'screenshot', 'path': 'case/attempt-1/orphan-verification.png'})
        (self.native / 'output/report.json').write_text(json.dumps(self.native_report))
        result_from_run(self.case, self.context, 1)
        index = json.loads((self.root / 'screenshot-index.json').read_text())
        self.assertEqual(len(index['screenshots']), 1)
        self.assertTrue(index['screenshots'][0]['path'].endswith('verified.png'))

    def test_capture_refusal_is_explained_without_changing_business_result(self):
        self.make_report()
        self.manifest['screenshots'][0].update(status='UNAVAILABLE', reason='POLICY_DENIED')
        (self.native / 'screenshots.json').write_text(json.dumps(self.manifest))
        result = result_from_run(self.case, self.context, 0)
        self.assertEqual(result.status, 'PASS')
        output = self.root / 'report.html'
        write_html({'documents': [{'cases': [{'case': {'case_id': 'case#1'}, 'run_id': 'run',
                    'artifacts_dir': str(self.root), 'status': 'PASS'}]}]}, output)
        page = output.read_text(encoding='utf-8')
        self.assertIn('POLICY_DENIED', page)
        self.assertIn('未能采集', page)


if __name__ == '__main__':
    unittest.main()
