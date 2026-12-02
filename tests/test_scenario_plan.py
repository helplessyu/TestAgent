import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from main import main


SCENARIO = Path(__file__).resolve().parents[1] / 'data/scenarios/board/fc-board-filter-members.md'


class ScenarioPlanTests(unittest.TestCase):
    def test_plan_only_saves_selected_case_requirements_from_the_model(self):
        model_plan = {
            'shared_data': {'reusable': True, 'reason': '看板数据可共用', 'requirements': ['看板有已分配的卡片']},
            'cases': [{'case_id': 'fc-board-filter-members#1', 'additional_requirements': ['成员 A 有卡片']}],
            'access': {'reads': ['目标看板的卡片分配'], 'writes': [], 'unknown': []},
        }
        response = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(model_plan)}}]}
        with TemporaryDirectory() as directory:
            output = Path(directory) / 'plan.json'
            argv = ['main.py', str(SCENARIO), '--plan-only', '--limit', '1', '--output', str(output)]
            with patch.object(sys, 'argv', argv), patch.dict('os.environ', {
                'DEEPSEEK_API_KEY': 'test-key',
            }), patch('tools.http_client.HttpClient.json', return_value=response) as request:
                try:
                    status = main()
                except SystemExit as error:
                    status = error.code
            self.assertEqual(status, 0)
            plan = json.loads(output.read_text(encoding='utf-8'))
            self.assertEqual(plan['scenario_id'], 'fc-board-filter-members')
            self.assertEqual(len(plan['source_hash']), 64)
            self.assertEqual(plan['cases'], [{**model_plan['cases'][0], 'name': '按单个成员过滤卡片 [正向]'}])
            self.assertEqual(plan['access']['reads'], ['目标看板的卡片分配'])
            self.assertNotIn('runtime_check', plan)
            payload = json.loads(request.call_args.args[1]['messages'][1]['content'])
            self.assertEqual([case['case_id'] for case in payload['cases']], ['fc-board-filter-members#1'])

    def test_plan_only_rejects_model_output_missing_selected_cases(self):
        response = {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({
            'shared_data': {'reusable': False, 'reason': '无公共数据', 'requirements': []},
            'cases': [], 'access': {'reads': [], 'writes': [], 'unknown': []},
        })}}]}
        with TemporaryDirectory() as directory:
            output = Path(directory) / 'plan.json'
            argv = ['main.py', str(SCENARIO), '--plan-only', '--limit', '1', '--output', str(output)]
            with patch.object(sys, 'argv', argv), patch.dict('os.environ', {
                'DEEPSEEK_API_KEY': 'test-key',
            }), patch('tools.http_client.HttpClient.json', return_value=response) as request:
                try:
                    status = main()
                except SystemExit as error:
                    status = error.code
            self.assertEqual(status, 1)
            self.assertFalse(output.exists())
            request.assert_called_once()
