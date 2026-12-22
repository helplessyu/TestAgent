"""Read-only Chat2DB commands for the SQL planning skill."""
import json
import os
from pathlib import Path
import shutil
import subprocess

from adapters import get_platform
from config import _settings, load_chat2db_config
from exceptions import IntegrationError, IntegrationNotConfigured
from tools.planning_ids import MAX_IDS_PER_REQUEST


class Chat2DBCLI:
    def __init__(self, config=None, executable=None, environment=None, board_target=None,
                 *, context=None, schema_mode=None, id_allocator=None):
        self.config = config if config is not None else load_chat2db_config()
        self.environment = environment
        self.board_target = board_target
        self.context = context
        self.id_allocator = id_allocator
        self.schema_mode = schema_mode if schema_mode is not None else _settings().get('CHAT2DB_SCHEMA_MODE', 'enriched')
        if self.schema_mode not in {'basic', 'enriched'}:
            raise ValueError('CHAT2DB_SCHEMA_MODE must be basic or enriched')
        self.inspected_tables = set()
        portable = Path(__file__).resolve().parents[1] / '.tools/chat2db/0.2.1/chat2db.exe'
        self.executable = executable or _settings().get('CHAT2DB_CLI_EXECUTABLE') or (
            str(portable) if portable.is_file() else 'chat2db')

    def validate(self, args):
        if (not isinstance(args, list) or not 1 <= len(args) <= 30
                or any(not isinstance(arg, str) or not arg or len(arg) > (64000 if i == 2 and args[0] == "revise-targets" else 1000)
                       for i, arg in enumerate(args))):
            raise ValueError('Expected Chat2DB CLI arguments only')
        if self.environment is not None:
            if args[0] == 'revise-targets':
                if len(args) == 5 and args[-1] == '--json' and self.id_allocator is not None:
                    return args
                raise ValueError('revise-targets <document_id> <完整目标 JSON 数组> <reason> --json')
            if args[0] == 'split-shared':
                if len(args) == 5 and args[-1] == '--json' and getattr(self.id_allocator, 'group', None) is not None:
                    return args
                raise ValueError('仅组级规划支持 split-shared <document_id> <table> <reason> --json')
            if args[0] == 'allocate-ids':
                if (self.id_allocator is not None and len(args) == 4 and args[3] == '--json'
                        and args[1] in self.inspected_tables and args[2].isdigit()
                        and 1 <= int(args[2]) <= MAX_IDS_PER_REQUEST):
                    return args
                raise ValueError(f'先用 db table 核实表，再调用 allocate-ids <table> <1..{MAX_IDS_PER_REQUEST}> --json；仅文档预处理支持')
            if args in (['test-user', '--json'], ['board-list', '--json']):
                return args
            if args[0] == 'reference-ids':
                if len(args) == 3 and args[2] == '--json':
                    return args
                raise ValueError('Use exactly ["reference-ids","<table>","--json"]; '
                                 'returns at most five rows and takes no other options')
        commands = {('version',), ('status',), ('runtime', 'status'),
                    ('db', 'databases'), ('db', 'schemas'), ('db', 'tables'), ('db', 'table')}
        command = tuple(args[:2]) if args[0] in {'db', 'runtime'} else (args[0],)
        if args == ['--help']:
            return args
        if command not in commands:
            raise ValueError('Planning permits version/status/help and target metadata only; no SQL or lifecycle commands')
        rest = args[len(command):]
        if rest == ['--help']:
            return args
        options, i = {}, 0
        while i < len(rest):
            key = rest[i]
            if key in options or key not in {'--json', '--edition', '--data-source-id', '--database', '--schema', '--table',
                                             '--sample-column', '--sample-value'}:
                raise ValueError('Unknown or duplicate CLI option')
            if key == '--json':
                options[key] = True
                i += 1
            else:
                if i + 1 >= len(rest) or rest[i + 1].startswith('--'):
                    raise ValueError('Missing CLI option value')
                options[key] = rest[i + 1]
                i += 2
        if options.get('--json') is not True or options.get('--edition', 'community') != 'community':
            raise ValueError('Use Community and JSON output')
        allowed = {'--json'}
        if command == ('runtime', 'status'):
            allowed.add('--edition')
        if command[0] == 'db':
            allowed |= {'--edition', '--data-source-id'}
            if not self.config.data_source_id or options.get('--data-source-id') != str(self.config.data_source_id):
                raise ValueError('Datasource is outside the configured target')
            if command[1] != 'databases':
                allowed.add('--database')
                if options.get('--database') != self.config.database_name:
                    raise ValueError('Database is outside the configured target')
            if command[1] in {'tables', 'table'}:
                allowed.add('--schema')
                if options.get('--schema') != self.config.schema_name:
                    raise ValueError('Specify the configured schema explicitly')
            if command[1] == 'table':
                allowed.add('--table')
                if not options.get('--table'):
                    raise ValueError('Table is required')
                if self.environment is not None and self.schema_mode == 'enriched':
                    allowed |= {'--sample-column', '--sample-value'}
                    if ('--sample-column' in options) != ('--sample-value' in options):
                        raise ValueError('Use --sample-column and --sample-value together')
        if set(options) - allowed:
            raise ValueError('Option is invalid for this command')
        return args

    def run(self, args):
        self.validate(args)
        if args[0] == 'revise-targets':
            return {'ok': True, 'source': 'host-id-allocator',
                    'data': self.id_allocator.revise_targets(args[1], json.loads(args[2]), args[3])}
        if args[0] == 'split-shared':
            return {'ok': True, 'source': 'host-id-allocator', 'data': self.id_allocator.split_shared(*args[1:4])}
        if args[0] == 'allocate-ids':
            return {'ok': True, 'source': 'host-id-allocator',
                    'data': self.id_allocator.allocate(args[1], int(args[2]))}
        if self.environment is not None and args[-1] != '--help':
            if args[:2] in (['db', 'databases'], ['db', 'schemas']):
                return {'ok': False, 'error': {'code': 'USE_CONFIGURED_TARGET'}}
            if args[0] in {'db', 'test-user', 'board-list', 'reference-ids'}:
                return self._probe(args)
        if args[0] == 'db' and args[-1] != '--help':
            runtime = self.run(['runtime', 'status', '--edition', 'community', '--json'])
            if not runtime.get('ok'):
                return runtime
            data = runtime.get('data', {})
            if data.get('status') != 'running' or data.get('healthy') is not True:
                return {'ok': False, 'error': {'code': 'CLI_RUNTIME_NOT_RUNNING',
                        'message': 'Native CLI metadata requires an already running runtime'}}
        executable = self.executable
        command = executable if isinstance(executable, list) else [shutil.which(executable) or executable]
        try:
            result = subprocess.run(command + args, shell=False, capture_output=True,
                                    text=True, encoding='utf-8', errors='replace', timeout=25,
                                    env={**os.environ, 'CHAT2DB_NO_UPDATE_CHECK': '1'},
                                    **({'creationflags': subprocess.CREATE_NO_WINDOW} if os.name == 'nt' else {}))
        except OSError:
            return {'ok': False, 'error': {'code': 'CLI_NOT_AVAILABLE',
                    'message': 'Chat2DB CLI unavailable; do not install or switch services automatically'}}
        except subprocess.TimeoutExpired:
            return {'ok': False, 'error': {'code': 'CLI_TIMEOUT'}}
        try:
            output = json.loads(result.stdout)
        except ValueError:
            if args[-1] == '--help' and result.returncode == 0:
                output = {'ok': True, 'data': {'help': result.stdout[:16000]}}
            else:
                return {'ok': False, 'error': {'code': 'CLI_INVALID_RESPONSE'}}
        if not isinstance(output, dict) or type(output.get('ok')) is not bool:
            return {'ok': False, 'error': {'code': 'CLI_INVALID_RESPONSE'}}
        if result.returncode != 0 and output['ok']:
            return {'ok': False, 'error': {'code': 'CLI_PROCESS_FAILED'}}
        if output['ok'] and output.get('data') and args[:2] == ['db', 'table'] and args[-1] != '--help':
            output = {**output, 'data': self._compact_columns(output['data'])}
            self.inspected_tables.add(args[args.index('--table') + 1])
        return output

    @staticmethod
    def _compact_columns(data):
        """Transport projection only; internal schema, constraints and samples stay intact."""
        return {**data, 'columns': [
            {key: value for key, value in column.items()
             if (key in {'name', 'type', 'nullable'} or value is not None)
             and not (key == 'identity' and value == 'NO')
             and not (key == 'generated' and value == 'NEVER')}
            for column in data['columns']]}

    def _probe(self, args):
        env = self.environment
        try:
            target = env.connect().config
            if target.schema_name != 'public' or any(getattr(target, field) != getattr(self.config, field)
                    for field in ('base_url', 'data_source_id', 'database_name', 'schema_name')):
                return {'ok': False, 'error': {'code': 'CHAT2DB_TARGET_MISMATCH'}}
            if args[0] == 'test-user':
                data = env.test_user_context()
            elif args[0] == 'board-list':
                data = self.board_target
            elif args[0] == 'reference-ids':
                data = env.reference_ids(args[1], context=self.context)
            elif args[1] == 'tables':
                data = env.table_names()
            else:
                table = args[args.index('--table') + 1]
                data = env.table_structure(table)
                if not data['columns']:
                    return {'ok': False, 'error': {'code': 'TABLE_NOT_FOUND'}}
                if self.context is not None or self.schema_mode == 'enriched':
                    data = {**data, 'foreign_keys': env.foreign_keys(table),
                        'creation_rule': 'Before generating INSERTs, inspect target tables and required referenced tables with db table. '
                        'Create missing parents first in the same SQL candidate, then reference their new IDs. '
                        'Only parents already created by this case may be reused, except existing records in '
                        'readonly_reference_tables whose write protection and existence the host verifies. '
                        'Never write or clean these shared parents. '
                        'Use column nullability/defaults and the original case to determine which relationships are needed.',
                        'readonly_reference_tables': sorted(get_platform(env).readonly_reference_tables)}
                if self.schema_mode == 'enriched':
                    sample_filter = ((args[args.index('--sample-column') + 1], args[args.index('--sample-value') + 1])
                                     if '--sample-column' in args else None)
                    if sample_filter and sample_filter[0] not in {column['name'] for column in data['columns']}:
                        return {'ok': False, 'error': {'code': 'UNKNOWN_SAMPLE_COLUMN'}}
                    data = {**data, **env.table_enrichment(table, data,
                                                         context=self.context, sample_filter=sample_filter)}
                self.inspected_tables.add(table)
                data = self._compact_columns(data)
        except (IntegrationError, IntegrationNotConfigured):
            return {'ok': False, 'error': {'code': 'CHAT2DB_PROBE_FAILED'}}
        return {'ok': True, 'source': 'chat2db-http', 'data': data}
