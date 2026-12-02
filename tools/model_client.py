"""调用 LLM api，严格解析逐条用例的评估结果。"""

import json
import time
from dataclasses import asdict, replace
from pathlib import Path

from config import load_deepseek_config
from exceptions import IntegrationError, IntegrationNotConfigured
from schemas import Assessment, Decision, ScenarioCase
from tools.http_client import HttpClient
from contracts.model_json import parse_model_json


class ModelClient:
    def __init__(self, api_key=None, base_url=None, model=None):
        config = load_deepseek_config()
        self.config = replace(
            config,
            api_key=config.api_key if api_key is None else api_key,
            base_url=config.base_url if base_url is None else base_url,
            model=config.model if model is None else model,
        )
        headers = {"Authorization": "Bearer " + self.config.api_key} if self.config.api_key else {}
        self.http = HttpClient("DeepSeek", self.config.base_url, headers, self.config.timeout)

    def _complete(self, payload):
        for attempt in range(3):
            try:
                return self.http.json('/chat/completions', payload)
            except IntegrationError as error:
                if attempt == 2 or error.code not in {
                    'NETWORK_ERROR', 'HTTP_429', 'HTTP_500', 'HTTP_502', 'HTTP_503', 'HTTP_504',
                }:
                    raise
                time.sleep(attempt + 1)

    def plan_document(self, document):
        prompt = (Path(__file__).resolve().parents[1] / 'prompts/scenario_plan.txt').read_text(encoding='utf-8')
        payload = {'scenario_id': document.scenario_id, 'title': document.title,
                   'preconditions': document.cases[0].preconditions,
                   'cases': [{'case_id': case.case_id, 'name': case.name, 'steps': case.steps,
                              'expected': case.expected} for case in document.cases]}
        if not self.config.api_key:
            raise IntegrationNotConfigured('场景规划未配置模型')
        response = self._complete({
            'model': self.config.model, 'messages': [{'role': 'system', 'content': prompt},
                {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False)}],
            'response_format': {'type': 'json_object'}, 'thinking': {'type': 'disabled'},
            'temperature': 0, 'max_tokens': 4096, 'stream': False})
        choice = response['choices'][0]
        if choice['finish_reason'] != 'stop':
            raise IntegrationError('DeepSeek', 'INCOMPLETE_SCOPE_PLAN')
        text = choice['message']['content']
        return parse_model_json(text)

    def assess(self, case: ScenarioCase) -> Assessment:
        if not self.config.api_key:
            return Assessment(reason="未配置 DEEPSEEK_API_KEY，尚未调用模型", model=self.config.model)
        prompt = (Path(__file__).resolve().parents[1] / "prompts/assessment.txt").read_text(encoding="utf-8")
        payload = asdict(case)
        content = json.dumps(payload, ensure_ascii=False)
        response = self._complete({
            "model": self.config.model,
            "messages": [{"role": "system", "content": prompt},
                         {"role": "user", "content": content}],
            "response_format": {"type": "json_object"},
            "thinking": {"type": "disabled"},
            "temperature": 0,
            "max_tokens": 2048,
            "stream": False,
        })
        try:
            choice = response["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError("模型未完整返回")
            return self._parse_assessment(case, choice["message"]["content"], response.get("usage", {}))
        except (KeyError, IndexError, TypeError, ValueError):
            raise IntegrationError("DeepSeek", "INVALID_ASSESSMENT") from None

    def _parse_assessment(self, case, text, raw_usage=None):
        try:
            content = parse_model_json(text)
            if content["case_id"] != case.case_id:
                raise ValueError("用例编号不匹配")
            automation = Decision(content["automation"])
            needs_data = Decision(content["needs_db_data"])
            reason = content["reason"]
            requirements = content.get("data_requirements", "")
            if not isinstance(reason, str) or not reason.strip() or not isinstance(requirements, str):
                raise ValueError("缺少判断依据")
            if needs_data == Decision.YES and not requirements.strip():
                raise ValueError("缺少数据需求")
            usage = {key: value for key, value in (raw_usage or {}).items()
                     if key in {"prompt_tokens", "completion_tokens", "total_tokens"}
                     and type(value) is int and value >= 0}
            return Assessment(automation, needs_data, reason, requirements, self.config.model,
                              usage if raw_usage is not None else None)
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            raise IntegrationError("DeepSeek", "INVALID_ASSESSMENT") from None
