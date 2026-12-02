"""Direct application configuration, Chat2DB connections and queries."""
import json
import copy
from pathlib import Path
from urllib.parse import urlsplit

from config import _settings, load_chat2db_config
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.run_resources import RunResources
from contracts.data_plan import sql_literal, sql_signatures
from tools.chat2db_client import Chat2DBClient
from tools.board_queries import BoardQueries
from tools.case_data_queries import CaseDataQueries


class DirectEnvironment:
    def __init__(self, runtime=None, *, runtime_state=None, chat2db_config=None, batch_id=None, signing_key=None):
        self.runtime = Path(runtime) if runtime else None
        self.state = None
        self.client = None
        self._runtime_state = runtime_state
        self.chat2db_config = chat2db_config
        self.boards = BoardQueries(self)
        self.case_data = CaseDataQueries(self)
        self.resources = RunResources(self, batch_id=batch_id, signing_key=signing_key)
        self._foreign_keys = {}
        self._named_parents = {}
        self.case_account = None

    def fresh(self):
        return DirectEnvironment(runtime_state=copy.deepcopy(self.ensure()),
            chat2db_config=self.chat2db_config, batch_id=self.resources.batch_id,
            signing_key=self.resources.signing_key)

    def ensure(self):
        if self.state is None:
            values = _settings()
            state = {'mode': 'direct', 'id': 'direct-4gaboards', 'app': {
                'baseUrl': values.get('E2E_BASE_URL', 'http://127.0.0.1:1337'),
                'username': values.get('E2E_USERNAME', ''), 'password': values.get('E2E_PASSWORD', '')}}
            if self.runtime or self._runtime_state is not None:
                state = (self._runtime_state if self._runtime_state is not None else
                         json.loads(self.runtime.read_text(encoding='utf-8-sig')))
                if state.get('mode') != 'direct':
                    raise IntegrationNotConfigured('--runtime 必须是 mode=direct 的配置，旧隔离副本配置已停用')
                state.setdefault('id', 'direct-4gaboards')
            app = state['app']
            address = urlsplit(app['baseUrl'])
            if address.scheme not in {'http', 'https'} or not address.hostname or address.username or address.password:
                raise IntegrationNotConfigured('E2E_BASE_URL 必须为不含凭据的应用地址')
            if not app.get('username') or not app.get('password'):
                raise IntegrationNotConfigured('请在 .env 设置原 4gaBoards 的 E2E_USERNAME 和 E2E_PASSWORD')
            self.state = state
        return self.state

    def connect(self):
        if self.client is None:
            config = self.chat2db_config if self.chat2db_config is not None else load_chat2db_config()
            if not config.data_source_id or not config.database_name:
                raise IntegrationNotConfigured('请配置原数据库的 CHAT2DB_DATASOURCE_ID 和 CHAT2DB_DATABASE_NAME')
            client = Chat2DBClient(config)
            envelope = client.http.json('/api/connection/datasource/list?pageNo=1&pageSize=100')
            rows = envelope.get('data', [])
            if isinstance(rows, dict):
                rows = rows.get('data', [])
            if envelope.get('success') is not True or not isinstance(rows, list):
                raise IntegrationError('Chat2DB', 'INVALID_DATASOURCE_LIST')
            source = next((row for row in rows if row.get('id') == config.data_source_id), None)
            if source is None:
                raise IntegrationNotConfigured('指定的原数据库数据源不存在')
            if str(source.get('port')) == '15432' or str(source.get('alias', '')).startswith('python-e2e-'):
                raise IntegrationNotConfigured('当前数据源仍指向旧隔离副本，请改为原 4gaBoards 数据源')
            self.client = client
            self.chat2db_config = self.client.config
        return self.client

    def query(self, sql):
        signatures = sql_signatures(sql)
        if len(signatures) != 1 or signatures[0][0] != 'select':
            raise ValueError('元数据查询仅支持单条 SELECT')
        client = self.connect()
        envelope = client.http.json('/api/rdb/dml/execute', {
            'dataSourceId': client.config.data_source_id, 'databaseName': client.config.database_name,
            'schemaName': client.config.schema_name, 'sql': sql,
            'pageNo': 1, 'pageSize': 100, 'single': True})
        try:
            result = envelope['data'][0]
            if envelope.get('success') is not True or result.get('success') is not True or result.get('hasNextPage'):
                raise ValueError('Query failed or paginated')
            rows = result['dataList']
            if len(rows) != 1:
                raise ValueError('Expected one row')
            headers = result.get('headerList')
            if headers is not None and len(headers) != len(rows[0]):
                raise ValueError('Column metadata mismatch')
            indices = ([i for i, header in enumerate(headers)
                        if header.get('dataType') != 'CHAT2DB_ROW_NUMBER']
                       if headers is not None else list(range(len(rows[0]))))
            if len(indices) != 1:
                raise ValueError('Expected one scalar column')
            cell = rows[0][indices[0]]
            if isinstance(cell, dict):
                if cell.get('truncated') or cell.get('largeValue'):
                    raise ValueError('Truncated scalar')
                cell = cell['value']
            return str(cell) if cell is not None else ''
        except (KeyError, IndexError, TypeError, ValueError):
            raise IntegrationError('Chat2DB', 'INVALID_METADATA_RESULT') from None

    def table_names(self):
        return json.loads(self.query("SELECT coalesce(json_agg(tablename ORDER BY tablename),'[]'::json) "
                                     "FROM pg_tables WHERE schemaname='public';"))

    def stats(self, run_id, *, lease_id=None):
        return self.case_data.stats(run_id, lease_id=lease_id)

    def table_structure(self, table):
        """Read columns and constraints of one existing public table."""
        literal = sql_literal(table)
        return json.loads(self.query(
                "SELECT jsonb_build_object('columns', (SELECT coalesce(jsonb_agg("
                "jsonb_build_object('name',column_name,'type',udt_name,'nullable',is_nullable,"
                "'default',column_default,'identity',is_identity,'generated',is_generated,"
                "'max_length',character_maximum_length,'precision',numeric_precision,"
                "'scale',numeric_scale,'domain',domain_name) "
                "ORDER BY ordinal_position),'[]'::jsonb) FROM information_schema.columns "
                "WHERE table_schema='public' AND table_name=" + literal
                + " AND EXISTS (SELECT 1 FROM pg_tables WHERE schemaname='public' AND tablename=" + literal + ")), "
                "'constraints', (SELECT coalesce(jsonb_agg(jsonb_build_object('name',c.conname,"
                "'type',c.contype,'definition',pg_get_constraintdef(c.oid)) ORDER BY c.conname),"
                "'[]'::jsonb) FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid "
                "JOIN pg_namespace n ON n.oid=t.relnamespace "
                "WHERE n.nspname='public' AND t.relname=" + literal + '));'))

    def test_user_context(self, *, resource_plan=None):
        if resource_plan is not None:
            whole_tables = {scope['table'] for scope in resource_plan['reads'] + resource_plan['writes']
                            if not scope['where']}
            if not {'public.user_account', 'public.user_prefs'} <= whole_tables:
                raise IntegrationNotConfigured('测试账号概况需要声明用户和偏好表的整表范围。')
        state = self.ensure()
        username = sql_literal(state['app']['username'])
        identity = self.query(
            "SELECT json_build_object('id',u.id::text,'username',u.username,'is_admin',u.is_admin,"
            "'has_logged_in',u.last_login IS NOT NULL,'preferences_id',p.id::text) "
            "FROM public.user_account u JOIN public.user_prefs p ON p.id=u.id WHERE u.username=" + username + ';')
        if not identity:
            raise IntegrationNotConfigured('原数据库中未找到测试账号及其偏好，未修改已有账号')
        return json.loads(identity)

    def table_enum_values(self, table):
        """Native enum labels, including enums used through a domain; never sampled values."""
        return json.loads(self.query(
            "SELECT coalesce(jsonb_object_agg(labels.column_name,labels.enum_labels),'{}'::jsonb) "
            "FROM (SELECT a.attname AS column_name,jsonb_agg(e.enumlabel ORDER BY e.enumsortorder) AS enum_labels "
            "FROM pg_attribute a JOIN pg_class t ON t.oid=a.attrelid "
            "JOIN pg_namespace n ON n.oid=t.relnamespace JOIN pg_type ty ON ty.oid=a.atttypid "
            "JOIN pg_enum e ON e.enumtypid=coalesce(nullif(ty.typbasetype,0),ty.oid) "
            "WHERE n.nspname='public' AND t.relname=" + sql_literal(table)
            + " AND a.attnum>0 AND NOT a.attisdropped GROUP BY a.attname) labels;"))

    def table_samples(self, table, columns, *, resource_plan=None, context=None, sample_filter=None):
        """Read at most two rows owned by this case; never fall back to historical rows."""
        if context is None:
            return []
        if sample_filter and sample_filter[0] not in {column['name'] for column in columns}:
            raise ValueError('Unknown sample column')
        filters = None
        if resource_plan is not None:
            filters = [scope['where'] for scope in resource_plan['reads'] + resource_plan['writes']
                       if scope['table'] == 'public.' + table]
            if not filters:
                raise IntegrationNotConfigured('样本记录超出用例的资源范围。')
        if not any(column['name'] == 'id' for column in columns):
            return []
        return self.case_data.sample_rows(table, columns, filters=filters, context=context,
                                         sample_filter=sample_filter)

    def table_enrichment(self, table, structure, *, resource_plan=None, context=None, sample_filter=None):
        physical = {key['column'] for key in structure.get('foreign_keys', [])}
        logical = [{'column': column, 'candidates': candidates, 'ambiguous': len(candidates) > 1,
                    'evidence': 'column name matches table_key; same type and single-column unique key'}
                   for column, candidates in sorted(self.named_parents(table).items()) if column not in physical]
        samples = self.table_samples(table, structure['columns'], resource_plan=resource_plan,
                                     context=context, sample_filter=sample_filter)
        enum_values = self.table_enum_values(table)
        categories = {'type', 'status', 'state', 'role', 'mode'}
        observed_columns = {column['name'] for column in structure['columns']
                            if column.get('type') == 'bool' or column['name'] in enum_values
                            or column['name'].rsplit('_', 1)[-1] in categories}
        observed = {}
        for row in samples:
            for column, value in row.items():
                if (column in observed_columns and value is not None and not isinstance(value, (dict, list))
                        and (not isinstance(value, str) or len(value) <= 80)):
                    values = observed.setdefault(column, [])
                    if value not in values:
                        values.append(value)
        return {'logical_foreign_keys': logical, 'enum_values': enum_values,
                'samples': samples, 'sample_scope': 'current_case', 'observed_values': observed}

    def _reference_keys(self, table=None):
        table_filter = ' AND k.table_name=' + sql_literal(table) if table is not None else ''
        columns = json.loads(self.query(
            "SELECT coalesce(json_agg(DISTINCT jsonb_build_object('table',k.table_name,'column',k.column_name)), '[]'::json) "
            "FROM information_schema.table_constraints c JOIN information_schema.key_column_usage k "
            "ON k.constraint_catalog=c.constraint_catalog AND k.constraint_schema=c.constraint_schema "
            "AND k.constraint_name=c.constraint_name AND k.table_name=c.table_name "
            "JOIN information_schema.columns a ON a.table_schema=k.table_schema "
            "AND a.table_name=k.table_name AND a.column_name=k.column_name "
            "WHERE k.table_schema='public' AND c.constraint_type IN ('PRIMARY KEY','FOREIGN KEY') "
            "AND a.data_type IN ('smallint','integer','bigint','numeric')" + table_filter + ';'))
        groups = {}
        for item in columns:
            table, column = item['table'], item['column']
            if column == 'id' or column.endswith('_id'):
                groups.setdefault(table, set()).add(column)
        return groups

    def validate_worker_row(self, table, row, created_rows=None, *, context=None):
        return self.case_data.validate_worker_row(table, row, created_rows, context=context)

    def reference_ids(self, table, *, resource_plan=None, context=None):
        if context is None:
            return []
        filters = None
        if resource_plan is not None:
            filters = [scope['where'] for scope in resource_plan['reads'] + resource_plan['writes']
                       if scope['table'] == 'public.' + table]
            if not filters:
                raise IntegrationNotConfigured('参考记录超出用例的资源范围。')
        return self.case_data.reference_rows(table, self._reference_keys(table).get(table, ()),
                                    filters=filters, context=context)

    def foreign_keys(self, table):
        if table not in self._foreign_keys:
            self._foreign_keys[table] = json.loads(self.query(
                "SELECT coalesce(json_agg(json_build_object('column',a.attname,'table',p.relname,"
                "'schema',n.nspname,'key',pa.attname,'keys',array_length(f.conkey,1))), '[]'::json) "
                "FROM pg_constraint f JOIN pg_class t ON t.oid=f.conrelid "
                "JOIN pg_namespace tn ON tn.oid=t.relnamespace "
                "JOIN pg_class p ON p.oid=f.confrelid JOIN pg_namespace n ON n.oid=p.relnamespace "
                "JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=f.conkey[1] "
                "JOIN pg_attribute pa ON pa.attrelid=p.oid AND pa.attnum=f.confkey[1] "
                "WHERE f.contype='f' AND tn.nspname='public' AND t.relname=" + sql_literal(table) + ';'))
        return self._foreign_keys[table]

    def named_parents(self, table):
        """Resolve table_column names against compatible single-column unique keys."""
        if table not in self._named_parents:
            rows = json.loads(self.query(
                "SELECT coalesce(json_agg(DISTINCT jsonb_build_object('column',a.attname,"
                "'table',p.relname,'schema','public','key',pa.attname,'keys',1)), '[]'::json) "
                "FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace "
                "JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped "
                "JOIN pg_class p ON p.relnamespace=n.oid AND p.relkind='r' "
                "JOIN pg_attribute pa ON pa.attrelid=p.oid AND pa.attnum>0 AND NOT pa.attisdropped "
                "AND a.attname=p.relname||'_'||pa.attname AND a.atttypid=pa.atttypid "
                "JOIN pg_index i ON i.indrelid=p.oid AND i.indisunique AND i.indisvalid "
                "AND i.indnkeyatts=1 AND i.indkey[0]=pa.attnum "
                "AND i.indpred IS NULL AND i.indexprs IS NULL "
                "WHERE n.nspname='public' AND t.relkind='r' AND t.relname=" + sql_literal(table) + ';'))
            parents = {}
            for row in rows:
                parents.setdefault(row['column'], []).append(row)
            self._named_parents[table] = parents
        return self._named_parents[table]

