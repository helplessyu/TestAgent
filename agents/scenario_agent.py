"""接收单条原始用例，委托模型判断自动执行条件和数据库造数需求。"""

from typing import Optional, Protocol
from exceptions import IntegrationError

from schemas import Assessment, ScenarioCase
from tools.model_client import ModelClient


class ScenarioAssessor(Protocol):
    def assess(self, case: ScenarioCase) -> Assessment:
        ...


class ScenarioAgent:
    def __init__(self, model: Optional[ModelClient] = None):
        self.model = model if model is not None else ModelClient()

    def assess(self, case: ScenarioCase) -> Assessment:
        return self.model.assess(case)

    def build_scenario_plan(self, document):
        def text_list(values):
            if not isinstance(values, list) or any(not isinstance(v, str) or not v.strip() for v in values):
                raise ValueError('Expected a list of nonempty descriptions')
            return values

        try:
            plan = self.model.plan_document(document)
            shared = plan['shared_data']
            if (type(shared['reusable']) is not bool or not isinstance(shared['reason'], str)
                    or not shared['reason'].strip()):
                raise ValueError('Missing shared data decision')
            requirements = {item['case_id']: text_list(item['additional_requirements']) for item in plan['cases']}
            if (set(requirements) != {case.case_id for case in document.cases}
                    or len(requirements) != len(plan['cases'])):
                raise ValueError('Case coverage mismatch')
            return {
                'status': 'CANDIDATE',
                'scenario_id': document.scenario_id,
                'title': document.title,
                'source_path': str(document.source_path),
                'source_hash': document.source_hash,
                'shared_data': {'reusable': shared['reusable'], 'reason': shared['reason'],
                                'requirements': text_list(shared['requirements'])},
                'cases': [{'case_id': case.case_id, 'name': case.name,
                           'additional_requirements': requirements[case.case_id]} for case in document.cases],
                'access': {key: text_list(plan['access'][key]) for key in ('reads', 'writes', 'unknown')},
            }
        except (KeyError, IndexError, TypeError, ValueError):
            raise IntegrationError('DeepSeek', 'INVALID_SCENARIO_PLAN') from None
