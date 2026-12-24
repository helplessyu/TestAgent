"""文档规划模型客户端；同一次请求的有限网络重试。"""

import json
import time
from dataclasses import replace

from config import load_deepseek_config
from exceptions import IntegrationError, IntegrationNotConfigured
from tools.http_client import HttpClient
from tools.planning_prompt import load_prompt
from contracts.model_json import parse_model_json


def _document_catalog(catalog):
    result = {}
    for table, info in catalog.items():
        item = {k: v for k, v in info.items() if v is not None}
        if 'columns' in item:
            item['columns'] = {
                name: {k: v for k, v in spec.items() if v is not None and not (k == 'domain' and v == spec.get('type'))}
                for name, spec in item['columns'].items()}
        result[table] = item
    return result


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

    def plan_document(self, document, *, catalog=None, feedback=None, previous_candidate=None, capture=None):
        payload = {'scenario_id': document.scenario_id, 'title': document.title,
                   'preconditions': document.cases[0].preconditions,
                   'cases': [{'case_id': index, 'name': case.name,
                              **({'preconditions': case.preconditions}
                                 if case.preconditions != document.cases[0].preconditions else {}),
                              'steps': case.steps, 'expected': case.expected} for index, case in enumerate(document.cases, 1)]}
        if previous_candidate is not None:
            payload['previous_candidate'] = previous_candidate
        if feedback:
            payload['validation_feedback'] = feedback
        if catalog is not None:
            payload['database_catalog'] = _document_catalog(catalog)
        return self._plan('scenario_plan.txt', payload, 'SCOPE', 4096, capture=capture)

    def plan_features(self, documents, *, feedback=None, previous_candidate=None):
        payload = {'documents': [{'index': i, 'title': d['title'], 'checks': d.get('checks', [])}
                                 for i, d in enumerate(documents, 1)]}
        if previous_candidate is not None:
            payload['previous_candidate'] = previous_candidate
        if feedback:
            payload['validation_feedback'] = feedback
        return self._plan('scenario_features.txt', payload, 'FEATURE', 16384)

    def plan_scenarios(self, summaries, candidates, *, features, feedback=None):
        payload = {'documents': summaries, 'candidates': candidates,
                   'features': [{'name': f['name'], 'members': f['members']} for f in features]}
        if feedback:
            payload['validation_feedback'] = feedback
        return self._plan('scenario_groups.txt', payload, 'GROUP', 8192)

    def infer_relations(self, catalog, candidates):
        return self._plan('logical_relations.txt', {'database_catalog': catalog, 'candidates': candidates},
                          'RELATION', 8192)

    def _plan(self, prompt, payload, kind, max_tokens, *, capture=None):
        if not self.config.api_key:
            raise IntegrationNotConfigured('关联推断未配置模型' if kind == 'RELATION' else '场景规划未配置模型')
        response = self._complete({
            'model': self.config.model, 'messages': [{'role': 'system', 'content': load_prompt(prompt)},
                {'role': 'user', 'content': json.dumps(payload, ensure_ascii=False, separators=(',', ':'))}],
            'response_format': {'type': 'json_object'}, 'thinking': {'type': 'enabled' if kind == 'FEATURE' else 'disabled'},
            'temperature': 0, 'max_tokens': max_tokens, 'stream': False})
        choice = response['choices'][0]
        if capture is not None:
            capture['candidate'] = choice.get('message', {}).get('content')
        if choice['finish_reason'] != 'stop':
            raise IntegrationError('DeepSeek', 'INCOMPLETE_' + kind + '_PLAN')
        return parse_model_json(choice['message']['content'])
