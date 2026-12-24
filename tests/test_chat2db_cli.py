import json
import sys
import unittest
from unittest.mock import Mock, patch
from pathlib import Path
from tempfile import TemporaryDirectory
from config import Chat2DBConfig


class Chat2DBCLITests(unittest.TestCase):
    def test_batch_ids_require_inspection_and_unique_integer_counts(self):
        from tools.chat2db_cli import Chat2DBCLI
        allocator = Mock()
        cli = Chat2DBCLI(Chat2DBConfig(data_source_id=7, database_name='boards'),
                         environment=Mock(), id_allocator=allocator)
        cli.inspected_tables.update({'project', 'board'})
        for payload in ('{}', '[]', 'null', '{', '{"project":1,"project":2}', '{"project":1,"other":2}',
                        '{"board":true}', '{"board":1.5}', '{"board":"2"}', '{"board":0}', '{"board":1001}'):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                cli.run(['allocate-ids', payload, '--json'])
        allocator.allocate_many.assert_not_called()
        result = cli.run(['allocate-ids', '{"project":1,"board":2}', '--json'])
        allocator.allocate_many.assert_called_once_with({'project': 1, 'board': 2})
        self.assertEqual(result['data'], allocator.allocate_many.return_value)

    def test_auxiliary_ids_require_inspected_table_and_use_host_not_cli_process(self):
        from tools.chat2db_cli import Chat2DBCLI
        allocator, env = Mock(), Mock()
        allocator.allocate_many.return_value = {'membership': {'supported': True, 'ids': ['123']}}
        cli = Chat2DBCLI(Chat2DBConfig(data_source_id=7, database_name='boards'),
                        environment=env, id_allocator=allocator)
        args = ['allocate-ids', 'membership', '1', '--json']
        with self.assertRaises(ValueError):
            cli.run(args)
        cli.inspected_tables.add('membership')
        with patch('tools.chat2db_cli.subprocess.run', side_effect=AssertionError('no external process')):
            self.assertEqual(cli.run(args)['data']['ids'], ['123'])
        allocator.allocate_many.assert_called_once_with({'membership': 1})
        cli.run(['allocate-ids', 'membership', '1000', '--json'])
        allocator.allocate_many.assert_called_with({'membership': 1000})
        env.query.assert_not_called()
        for bad in (['allocate-ids', 'membership', '0', '--json'],
                    ['allocate-ids', 'membership', '1001', '--json']):
            with self.assertRaises(ValueError):
                cli.run(bad)

    def test_skill_metadata_uses_current_http_service_without_runtime_start(self):
        from tools.chat2db_cli import Chat2DBCLI
        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        env = Mock()
        env.connect.return_value.config = config
        env.table_structure.return_value = {'columns': [{'name': 'name'}], 'constraints': []}
        cli = Chat2DBCLI(config, environment=env, schema_mode='basic')
        result = cli.run(['db', 'table', '--data-source-id', '7', '--database', 'boards',
                          '--schema', 'public', '--table', 'card', '--json'])
        self.assertEqual(result['source'], 'chat2db-http')
        self.assertEqual(result['data']['columns'], [{'name': 'name'}])
        self.assertEqual(cli.inspected_tables, {'card'})
        env.table_structure.assert_called_once_with('card')
        env.table_names.assert_not_called()

    def test_board_list_probe_only_returns_the_supplied_case_target(self):
        from tools.chat2db_cli import Chat2DBCLI
        from tools.direct_environment import DirectEnvironment

        config = Chat2DBConfig(data_source_id=7, database_name='boards')
        env = DirectEnvironment()
        env.ensure = Mock(return_value={'platform': '4gaboards', 'app': {'username': "test'o"}})
        env.connect = Mock(return_value=Mock(config=config))
        pair = {'user_id': '1911000000000000001', 'project_id': '1911000000000000002',
                'board_id': '1911000000000000003', 'list_id': '1911000000000000004'}
        env.query = Mock(side_effect=[json.dumps(pair), '{}'])
        cli = Chat2DBCLI(config, environment=env, board_target=pair)
        args = ['board-list', '--json']
        with self.assertRaises(ValueError):
            cli.validate(['board-list', 'someone-else', '--json'])
        self.assertEqual(cli.run(args), {'ok': True, 'source': 'chat2db-http', 'data': pair})
        env.query.assert_not_called()
        self.assertIsNone(Chat2DBCLI(config, environment=env).run(args)['data'])
        self.assertEqual(cli.inspected_tables, set())

    def cli(self, executable=None):
        from tools.chat2db_cli import Chat2DBCLI
        return Chat2DBCLI(Chat2DBConfig(data_source_id=7, database_name='boards'), executable=executable)

    def test_board_list_context_filters_by_the_requested_id(self):
        from tools.direct_environment import DirectEnvironment

        env = DirectEnvironment()
        env.ensure = Mock(return_value={'platform': '4gaboards', 'app': {'username': 'test'}})
        env.query = Mock(return_value='{}')
        self.assertIsNone(env.boards.list_context('1900889641570010236'))
        env.query.assert_called_once()
        self.assertIn('b.id = 1900889641570010236', env.query.call_args.args[0])

    def test_target_metadata_command_is_accepted(self):
        args = ['db', 'table', '--data-source-id', '7', '--database', 'boards',
                '--schema', 'public', '--table', 'card', '--json']
        self.assertEqual(self.cli().validate(args), args)

    def test_writes_other_targets_and_shell_commands_are_rejected(self):
        invalid = [
            ['sql', 'query', '--sql', 'DELETE FROM card', '--json'],
            ['install', '--json'], ['runtime', 'start', '--json'],
            ['mcp', 'call', 'execute_sql', '--json'], ['db', 'datasources', '--json'],
            ['status', '--json', ';', 'whoami'],
            ['db', 'tables', '--data-source-id', '8', '--database', 'boards', '--json'],
            ['db', 'tables', '--data-source-id', '7', '--database', 'other', '--json'],
            ['db', 'tables', '--data-source-id', '7', '--database', 'boards', '--schema', 'other', '--json'],
            ['db', 'tables', '--data-source-id', '7', '--data-source-id', '8', '--database', 'boards', '--json'],
        ]
        for args in invalid:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.cli().validate(args)

    def test_real_process_json_and_error_exit_are_preserved(self):
        # Use a controlled process boundary: assert genuine subprocess output,
        # including an upstream error envelope with a nonzero exit code.
        with TemporaryDirectory() as tmp:
            script = Path(tmp) / 'cli.py'
            script.write_text('import json,sys\nprint(json.dumps({"ok":False,"error":{"code":"app_not_installed"}}))\nsys.exit(2)\n')
            cli = self.cli([sys.executable, str(script)])
            result = cli.run(['status', '--json'])
            self.assertFalse(result['ok'])
            self.assertEqual(result['error']['code'], 'app_not_installed')

    def test_cli_missing_is_reported_without_installation(self):
        result = self.cli('Z:/missing/chat2db.exe').run(['version', '--json'])
        self.assertFalse(result['ok'])
        self.assertEqual(result['error']['code'], 'CLI_NOT_AVAILABLE')

    def test_native_cli_registers_only_successful_table_detail(self):
        from subprocess import CompletedProcess

        cli = self.cli(['chat2db-test'])
        target = ['--data-source-id', '7', '--database', 'boards', '--schema', 'public', '--json']
        detail = ['db', 'table', '--table', 'card'] + target
        healthy = {'ok': True, 'data': {'status': 'running', 'healthy': True}}
        schema = {'ok': True, 'data': {'columns': [{'name': 'name', 'type': 'text', 'nullable': 'YES',
                                                  'domain': None, 'identity': 'NO', 'generated': 'NEVER'}]}}
        responses = [
            (['db', 'table', '--help'], 0, 'Table command help', True),
            (['db', 'tables'] + target, 0, json.dumps({'ok': True, 'data': ['card']}), True),
            (detail, 0, json.dumps({'ok': False, 'error': {'code': 'TABLE_NOT_FOUND'}}), False),
            (detail, 1, json.dumps(schema), False),
            (detail, 0, json.dumps({'ok': True, 'data': None}), True),
        ]
        for args, code, stdout, ok in responses:
            with self.subTest(args=args, code=code, stdout=stdout):
                preflight = [] if args[-1] == '--help' else [CompletedProcess([], 0, json.dumps(healthy))]
                with patch('tools.chat2db_cli.subprocess.run',
                           side_effect=preflight + [CompletedProcess([], code, stdout)]):
                    self.assertIs(cli.run(args)['ok'], ok)
                self.assertEqual(cli.inspected_tables, set())

        with patch('tools.chat2db_cli.subprocess.run', side_effect=[
            CompletedProcess([], 0, json.dumps(healthy)), CompletedProcess([], 0, json.dumps(schema)),
        ]):
            self.assertEqual(cli.run(detail), {'ok': True, 'data': {'columns': [
                {'name': 'name', 'type': 'text', 'nullable': 'YES'}]}})
        self.assertEqual(cli.inspected_tables, {'card'})

    def test_metadata_does_not_invoke_autostarting_command_when_runtime_is_stopped(self):
        with TemporaryDirectory() as tmp:
            log, script = Path(tmp) / 'calls.json', Path(tmp) / 'cli.py'
            script.write_text('import json,sys,pathlib\n'
                              'pathlib.Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:]))\n'
                              'print(json.dumps({"ok":True,"data":{"status":"stopped","healthy":False}}))\n')
            result = self.cli([sys.executable, str(script), str(log)]).run([
                'db', 'tables', '--data-source-id', '7', '--database', 'boards', '--schema', 'public', '--json'])
            self.assertFalse(result['ok'])
            self.assertEqual(result['error']['code'], 'CLI_RUNTIME_NOT_RUNNING')
            self.assertEqual(json.loads(log.read_text()), ['runtime', 'status', '--edition', 'community', '--json'])

    def test_help_is_text_and_version_is_json(self):
        cli = self.cli()
        self.assertEqual(cli.validate(['db', 'table', '--help']), ['db', 'table', '--help'])
        self.assertEqual(cli.validate(['version', '--json']), ['version', '--json'])
        with self.assertRaises(ValueError):
            cli.validate(['db', 'datasource-delete', '--help'])


if __name__ == '__main__':
    unittest.main()
