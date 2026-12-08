import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

from cli import parse_options
from runtime.assembly import build_pipeline
from tools.chat2db_client import Chat2DBClient
from tools.direct_environment import DirectEnvironment
from config import Chat2DBConfig


class SQLBackendTests(unittest.TestCase):
    def test_removed_generator_option_is_rejected(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / 'scenario.md'
            source.write_text('# Scenario', encoding='utf-8')
            with patch('sys.stderr'), self.assertRaises(SystemExit):
                parse_options([str(source), '--sql-generator', 'chat2db'])
            self.assertFalse(hasattr(parse_options([str(source)]), 'sql_generator'))

    def test_pipeline_always_uses_opencode(self):
        env, generator = Mock(), Mock()
        with patch('runtime.assembly.ScenarioEvaluator'), \
                patch('tools.opencode_sql.OpenCodeSQLGenerator', return_value=generator) as create, \
                patch('tools.opencode_browser.OpenCodeBrowser'):
            pipeline = build_pipeline(SimpleNamespace(runtime=None, debug=False), environment=env)
        create.assert_called_once_with(environment=env)
        self.assertIs(pipeline.data_agent.generator, generator)

    def test_chat2db_connection_retains_database_http_without_ai_methods(self):
        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        client = Chat2DBClient(config)
        for method in ('prepare', 'chat', 'describe', 'execute_sql', '_repair_plan_format'):
            self.assertFalse(hasattr(client, method), method)
        client.http.json = Mock(return_value={'success': True, 'data': [{'id': 7, 'port': 5432}]})
        env = DirectEnvironment(chat2db_config=config)
        with patch('tools.direct_environment.Chat2DBClient', return_value=client) as create:
            self.assertIs(env.connect(), client)
        create.assert_called_once_with(config)
        client.http.json.assert_called_once_with('/api/connection/datasource/list?pageNo=1&pageSize=100')
