"""Direct application configuration, Chat2DB connections and queries."""
import json
import copy
import re
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

from config import _settings, load_chat2db_config
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.run_resources import RunResources
from contracts.data_plan import sql_literal, sql_signatures
from tools.chat2db_client import Chat2DBClient
from adapters import load_platform
from tools.case_data_queries import CaseDataQueries


def compact_columns(data):
    """Strip redundant default column flags to keep schema payloads concise."""
    return {**data, 'columns': [
        {key: value for key, value in column.items()
         if (key in {'name', 'type', 'nullable'} or value is not None)
         and not (key == 'identity' and value == 'NO')
         and not (key == 'generated' and value == 'NEVER')}
        for column in data['columns']]}


class DirectEnvironment:
    def __init__(self, runtime=None, *, runtime_state=None, chat2db_config=None, signing_key=None):
        self.runtime = Path(runtime) if runtime else None
        self.state = None
        self.client = None
        self._runtime_state = runtime_state
        self.chat2db_config = chat2db_config
        self._boards = None
        self.case_data = CaseDataQueries(self)
        self.resources = RunResources(self, signing_key=signing_key)
        self._schema_cache_hash = None
        self._reset_schema_cache()
        self.case_account = None
        self.relation_snapshot = None

    def _reset_schema_cache(self):
        self._table_names = None
        self._table_structures = {}
        self._table_enums = {}
        self._foreign_keys = {}
        self._named_parents = {}

    @property
    def platform(self):
        return load_platform(self.ensure().get('platform', 'generic'))

    @property
    def boards(self):
        if self._boards is None:
            self._boards = self.platform.board_queries(self)
        return self._boards

    def require_relation_policy(self):
        shared = sql_literal(json.dumps(sorted(self.platform.readonly_reference_tables)))
        ready = self.query("SELECT (to_regprocedure('data_control.configure_relations(text,jsonb)') IS NOT NULL "
                           "AND to_regprocedure('data_control.platform_policy()') IS NOT NULL "
                           "AND to_regprocedure('data_control.logical_relations()') IS NOT NULL "
                           "AND to_regprocedure('data_control.readonly_reference_exists(text,text,text)') IS NOT NULL "
                           "AND coalesce(data_control.platform_policy()->'readonly_reference_tables','[]'::jsonb)="
                           + shared + "::jsonb)::text;")
        if ready != 'true':
            raise IntegrationNotConfigured('关联策略迁移未部署，请先运行 .venv/Scripts/python.exe -m tools.install_data_control')
        installed = self.query("SELECT data_control.platform_policy()->>'platform';")
        if installed != self.platform.name:
            raise IntegrationNotConfigured('数据库平台策略与 E2E_PLATFORM 不一致，请先运行 .venv/Scripts/python.exe -m tools.install_data_control')

    def fresh(self):
        environment = DirectEnvironment(runtime_state=copy.deepcopy(self.ensure()),
            chat2db_config=self.chat2db_config,
            signing_key=self.resources.signing_key)
        environment.relation_snapshot = copy.deepcopy(self.relation_snapshot)
        return environment

    def ensure(self):
        if self.state is None:
            values = _settings()
            platform = load_platform(values.get('E2E_PLATFORM', 'generic'))
            state = {'mode': 'direct', 'platform': platform.name, 'id': 'direct', 'app': {
                'baseUrl': values.get('E2E_BASE_URL', platform.default_base_url),
                'username': values.get('E2E_USERNAME', ''), 'password': values.get('E2E_PASSWORD', '')}}
            if self.runtime or self._runtime_state is not None:
                state = (self._runtime_state if self._runtime_state is not None else
                         json.loads(self.runtime.read_text(encoding='utf-8-sig')))
                if state.get('mode') != 'direct':
                    raise IntegrationNotConfigured('--runtime 必须是 mode=direct 的配置，旧隔离副本配置已停用')
                state.setdefault('id', 'direct')
                state.setdefault('platform', platform.name)
                platform = load_platform(state['platform'])
            app = state['app']
            address = urlsplit(app['baseUrl'])
            if address.scheme not in {'http', 'https'} or not address.hostname or address.username or address.password:
                raise IntegrationNotConfigured('E2E_BASE_URL 必须为不含凭据的应用地址')
            if platform.name != 'generic' and (not app.get('username') or not app.get('password')):
                raise IntegrationNotConfigured('平台适配需要在 .env 设置 E2E_USERNAME 和 E2E_PASSWORD')
            state['platform'] = platform.name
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
            self.client = client
            self.chat2db_config = self.client.config
        return self.client

    def query(self, sql, *, metadata=False):
        signatures = sql_signatures(sql)
        if len(signatures) != 1 or signatures[0][0] != 'select':
            raise ValueError('元数据查询仅支持单条 SELECT')
        if metadata:
            # Chat2DB previews large scalar values; keep catalog cells small without retrying SQL.
            sql = ('SELECT substring(document FROM part FOR 160) AS metadata_chunk FROM (SELECT ('
                   + sql.rstrip().rstrip(';') + ')::text AS document) catalogue '
                   'CROSS JOIN LATERAL generate_series(1,length(document),160) part ORDER BY part;')
        client = self.connect()
        envelope = client.http.json('/api/rdb/dml/execute', {
            'dataSourceId': client.config.data_source_id, 'databaseName': client.config.database_name,
            'schemaName': client.config.schema_name, 'sql': sql,
            'pageNo': 1, 'pageSize': 1000 if metadata else 100, 'single': True})
        try:
            result = envelope['data'][0]
            if envelope.get('success') is not True or result.get('success') is not True:
                detail = str(result.get('message') or envelope.get('message') or '')
                match = re.search(r'\b(?=[0-9A-Z]{0,4}\d)[0-9A-Z]{5}\b', detail)
                code = str(result.get('errorCode') or '')
                cause = ('sqlstate=' + match.group(0) if match
                         else code if re.fullmatch(r'[A-Za-z0-9_.-]{1,40}', code) else None)
                raise IntegrationError('Chat2DB', 'SQL_EXECUTION_FAILED', cause=cause)
            if result.get('hasNextPage'):
                raise IntegrationError('Chat2DB', 'INVALID_METADATA_RESULT', cause='has_next_page')
            rows = result['dataList']
            if not rows or not metadata and len(rows) != 1:
                raise ValueError('Expected one row')
            headers = result.get('headerList')
            if headers is not None and len(headers) != len(rows[0]):
                raise ValueError('Column metadata mismatch')
            indices = ([i for i, header in enumerate(headers)
                        if header.get('dataType') != 'CHAT2DB_ROW_NUMBER']
                       if headers is not None else list(range(len(rows[0]))))
            if len(indices) != 1:
                raise ValueError('Expected one scalar column')
            values = []
            for row in rows:
                if len(row) != len(rows[0]):
                    raise ValueError('Column metadata mismatch')
                cell = row[indices[0]]
                if isinstance(cell, dict):
                    if cell.get('truncated') or cell.get('largeValue'):
                        raise ValueError('Truncated scalar')
                    cell = cell['value']
                values.append(str(cell) if cell is not None else '')
            return ''.join(values)
        except IntegrationError:
            raise
        except (KeyError, IndexError, TypeError, ValueError):
            raise IntegrationError('Chat2DB', 'INVALID_METADATA_RESULT') from None

    def table_names(self):
        if self._table_names is None:
            self._table_names = json.loads(self.query(
                "SELECT coalesce(json_agg(tablename ORDER BY tablename),'[]'::json) "
                "FROM pg_tables WHERE schemaname='public';", metadata=True))
        return list(self._table_names)

    def planning_catalog(self):
        """One metadata-only snapshot for semantic target mapping; no application rows."""
        from tools.logical_relations import fingerprint
        catalog = json.loads(self.query(
            "SELECT coalesce(json_object_agg(t.relname,json_build_object("
            "'_static',md5(json_build_array("
            "(SELECT json_agg(json_build_array(a.attnotnull,a.attidentity,a.attgenerated,"
            "pg_get_expr(d.adbin,d.adrelid),(SELECT json_agg(e.enumlabel ORDER BY e.enumsortorder) "
            "FROM pg_enum e WHERE e.enumtypid=coalesce(nullif(ty.typbasetype,0),ty.oid))) ORDER BY a.attnum) "
            "FROM pg_attribute a JOIN pg_type ty ON ty.oid=a.atttypid "
            "LEFT JOIN pg_attrdef d ON d.adrelid=a.attrelid AND d.adnum=a.attnum "
            "WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped),"
            "(SELECT json_agg(json_build_array(c.conname,pg_get_constraintdef(c.oid)) ORDER BY c.conname) "
            "FROM pg_constraint c WHERE c.conrelid=t.oid))::text),"
            "'primary_key',(SELECT coalesce(json_agg(a.attname ORDER BY k.position),'[]'::json) "
            "FROM pg_constraint p CROSS JOIN LATERAL unnest(p.conkey) WITH ORDINALITY k(num,position) "
            "JOIN pg_attribute a ON a.attrelid=p.conrelid AND a.attnum=k.num "
            "WHERE p.conrelid=t.oid AND p.contype='p'),"
            "'id_type',(SELECT ty.typname FROM pg_attribute a JOIN pg_type ty ON ty.oid=a.atttypid "
            "WHERE a.attrelid=t.oid AND a.attname='id' AND NOT a.attisdropped),"
            "'comment',obj_description(t.oid,'pg_class'),"
            "'columns',(SELECT coalesce(json_object_agg(a.attname,json_build_object("
            "'type',format_type(a.atttypid,a.atttypmod),'domain',a.atttypid::regtype::text,"
            "'comment',col_description(t.oid,a.attnum))),'{}'::json) FROM pg_attribute a "
            "WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped),"
            "'unique_keys',(SELECT coalesce(json_agg(ARRAY(SELECT a.attname "
            "FROM unnest(i.indkey) WITH ORDINALITY k(num,position) JOIN pg_attribute a "
            "ON a.attrelid=t.oid AND a.attnum=k.num WHERE k.position<=i.indnkeyatts ORDER BY k.position)),"
            "'[]'::json) FROM pg_index i WHERE i.indrelid=t.oid AND i.indisunique AND i.indisvalid "
            "AND i.indpred IS NULL AND i.indexprs IS NULL),"
            "'foreign_keys',(SELECT coalesce(json_agg(json_build_object("
            "'columns',ARRAY(SELECT a.attname FROM unnest(f.conkey) WITH ORDINALITY k(num,position) "
            "JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k.num ORDER BY k.position),"
            "'schema',pn.nspname,'table',pt.relname,"
            "'keys',ARRAY(SELECT a.attname FROM unnest(f.confkey) WITH ORDINALITY k(num,position) "
            "JOIN pg_attribute a ON a.attrelid=pt.oid AND a.attnum=k.num ORDER BY k.position))),"
            "'[]'::json) FROM pg_constraint f JOIN pg_class pt ON pt.oid=f.confrelid "
            "JOIN pg_namespace pn ON pn.oid=pt.relnamespace WHERE f.conrelid=t.oid AND f.contype='f'))),"
            "'{}'::json) FROM pg_class t JOIN pg_namespace n ON n.oid=t.relnamespace "
            "WHERE n.nspname='public' AND t.relkind IN ('r','p');", metadata=True))
        # Keep cache-only metadata out of the persisted relation snapshot.
        stamp = fingerprint(catalog)
        for info in catalog.values():
            info.pop('_static', None)
        if stamp != self._schema_cache_hash:
            self._reset_schema_cache()
            self._schema_cache_hash = stamp
        return catalog

    def prepare_relations(self, catalog, *, model=None):
        from tools.logical_relations import resolve_relations
        from tools.model_client import ModelClient
        self.require_relation_policy()
        client = model if model is not None else ModelClient()
        snapshot = resolve_relations(catalog, self.relation_cache_path(), client.infer_relations,
                                     model_name=client.config.model,
                                     reviewed_non_foreign_keys=self.platform.non_foreign_keys)
        self.install_relations(snapshot)
        return snapshot

    def relation_cache_path(self):
        from tools.logical_relations import fingerprint
        config = self.connect().config
        identity = [config.base_url, config.data_source_id, config.database_name, config.schema_name]
        path = Path(_settings().get('E2E_RELATIONS_DIR') or Path(__file__).resolve().parents[1] / '.runs' / 'relations')
        return path / (fingerprint(identity) + '.json')

    def validate_relations(self, snapshot):
        from tools.logical_relations import fingerprint
        if fingerprint(self.planning_catalog()) != snapshot['catalog_hash']:
            raise ValueError('数据库目录已变化，请重新预处理逻辑关联')
        current = json.loads(self.query('SELECT data_control.logical_relations()::text;', metadata=True))
        if current != snapshot:
            raise ValueError('逻辑关联配置已变化，请重新预处理；禁止用旧计划覆盖当前配置')
        cache = self.relation_cache_path()
        if cache.exists() and json.loads(cache.read_text(encoding='utf-8')) != snapshot:
            raise ValueError('逻辑关联人工审核或缓存已变化，请重新预处理')
        self.relation_snapshot = copy.deepcopy(snapshot)

    def install_relations(self, snapshot):
        from tools.logical_relations import fingerprint
        self.require_relation_policy()
        if snapshot.get('non_foreign_keys') and self.query(
                "SELECT (to_regprocedure('data_control.is_non_foreign_key(oid,text,text)') IS NOT NULL)::text;") != 'true':
            raise IntegrationNotConfigured('业务标识策略未部署，请先安装新版 Data Control')
        result = self.query('SELECT data_control.configure_relations(' + sql_literal(fingerprint(snapshot)) + ','
                            + sql_literal(json.dumps(snapshot, ensure_ascii=False)) + '::jsonb)::text;')
        if result != fingerprint(snapshot):
            raise ValueError('数据库逻辑关联配置未确认')
        self.relation_snapshot = copy.deepcopy(snapshot)

    def logical_parents(self, table):
        if self.relation_snapshot is None:
            self.require_relation_policy()
            self.relation_snapshot = json.loads(self.query('SELECT data_control.logical_relations()::text;', metadata=True))
        parents = {}
        for r in self.relation_snapshot.get('relations', []):
            if r['table'] != table or not r['enabled'] or r.get('review_status') == 'rejected':
                continue
            parent = {'column': r['column'], 'table': r['target_table'], 'schema': 'public',
                      'key': r['target_column'], 'keys': 1}
            if r['column'] in parents and parents[r['column']] != parent:
                if r['column'] not in {key['column'] for key in self.foreign_keys(table)}:
                    raise ValueError('存在多个候选关联：' + table + '.' + r['column'])
            else:
                parents[r['column']] = parent
        return parents

    def target_occupied(self, table, identity):
        if not re.fullmatch(r'[a-z_][a-z_0-9]*', table) or not re.fullmatch(r'[1-9][0-9]*', identity):
            raise ValueError('目标表或 ID 无效')
        result = self.query('SELECT EXISTS (SELECT 1 FROM public."' + table + '" WHERE id='
                            + identity + '::bigint)::text;')
        if result not in {'true', 'false'}:
            raise ValueError('无法确认目标 ID 是否占用')
        return result == 'true'

    def occupied_ids(self, table, identities):
        if (not re.fullmatch(r'[a-z_][a-z_0-9]*', table) or not 1 <= len(identities) <= 200
                or any(not isinstance(value, str) or not re.fullmatch('[1-9][0-9]*', value)
                       or int(value) > 2**63-1 for value in identities)):
            raise ValueError('辅助 ID 占用查询参数无效')
        result = json.loads(self.query("SELECT coalesce(json_agg(id::text),'[]'::json)::text FROM public.\""
                                      + table + '" WHERE id IN (' + ','.join(identities) + ');'))
        if not isinstance(result, list) or any(not isinstance(value, str) or value not in identities for value in result):
            raise ValueError('辅助 ID 占用查询结果无效')
        return set(result)

    def stats(self, run_id, *, lease_id=None):
        return self.case_data.stats(run_id, lease_id=lease_id)

    def table_structure(self, table):
        """Read columns and constraints of one existing public table (cached per snapshot)."""
        if table not in self._table_structures:
            literal = sql_literal(table)
            data = json.loads(self.query(
                    "SELECT jsonb_build_object('columns', (SELECT coalesce(jsonb_agg("
                    "jsonb_build_object('name',column_name,'type',udt_name,'nullable',is_nullable,"
                    "'default',column_default,'identity',is_identity,'identity_generation',identity_generation,'generated',is_generated,"
                    "'max_length',character_maximum_length,'precision',numeric_precision,"
                    "'scale',numeric_scale,'domain',domain_name) "
                    "ORDER BY ordinal_position),'[]'::jsonb) FROM information_schema.columns "
                    "WHERE table_schema='public' AND table_name=" + literal
                    + " AND EXISTS (SELECT 1 FROM pg_tables WHERE schemaname='public' AND tablename=" + literal + ")), "
                    "'constraints', (SELECT coalesce(jsonb_agg(jsonb_build_object('name',c.conname,"
                    "'type',c.contype,'definition',pg_get_constraintdef(c.oid)) ORDER BY c.conname),"
                    "'[]'::jsonb) FROM pg_constraint c JOIN pg_class t ON t.oid=c.conrelid "
                    "JOIN pg_namespace n ON n.oid=t.relnamespace "
                    "WHERE n.nspname='public' AND t.relname=" + literal + '));', metadata=True))
            if not data.get('columns'):
                return data
            self._table_structures[table] = data
        return copy.deepcopy(self._table_structures[table])

    def test_user_context(self):
        return self.platform.test_user_context(self)

    def nullable_foreign_key(self, table, column):
        structure = self.table_structure(table)
        return (any(item['name'] == column and item['nullable'] == 'YES' for item in structure['columns'])
                and any(key['column'] == column for key in self.foreign_keys(table)))

    def registered_tables(self, context):
        owner = str(UUID(context.lease_id or context.run_id))
        creator = str(UUID(context.run_id))
        return json.loads(self.query("SELECT coalesce(json_agg(table_name),'[]'::json) FROM "
            "(SELECT DISTINCT table_name FROM data_control.resources WHERE run_id='%s'::uuid "
            "AND creator_run_id='%s'::uuid AND NOT retired ORDER BY table_name) owned;" % (owner, creator)))

    def table_enum_values(self, table):
        """Native enum labels, including enums used through a domain; never sampled values."""
        if table not in self._table_enums:
            self._table_enums[table] = json.loads(self.query(
                "SELECT coalesce(jsonb_object_agg(labels.column_name,labels.enum_labels),'{}'::jsonb) "
                "FROM (SELECT a.attname AS column_name,jsonb_agg(e.enumlabel ORDER BY e.enumsortorder) AS enum_labels "
                "FROM pg_attribute a JOIN pg_class t ON t.oid=a.attrelid "
                "JOIN pg_namespace n ON n.oid=t.relnamespace JOIN pg_type ty ON ty.oid=a.atttypid "
                "JOIN pg_enum e ON e.enumtypid=coalesce(nullif(ty.typbasetype,0),ty.oid) "
                "WHERE n.nspname='public' AND t.relname=" + sql_literal(table)
                + " AND a.attnum>0 AND NOT a.attisdropped GROUP BY a.attname) labels;", metadata=True))
        return copy.deepcopy(self._table_enums[table])

    def logical_foreign_key_hints(self, table, foreign_keys):
        physical = {key['column'] for key in foreign_keys}
        logical = [{'column': column, 'candidates': candidates, 'ambiguous': len(candidates) > 1,
                    'evidence': 'column name matches table_key; same type and single-column unique key'}
                   for column, candidates in sorted(self.named_parents(table).items()) if column not in physical]
        logical += [{'column': column, 'candidates': [parent], 'ambiguous': False,
                     'evidence': 'validated logical relation snapshot; model mappings pending human review'}
                    for column, parent in self.logical_parents(table).items()
                    if column not in physical and not any(item['column'] == column for item in logical)]
        return logical

    def static_table_schema(self, table):
        """Read cached static metadata for one public table; never includes business rows."""
        data = self.table_structure(table)
        if not isinstance(data, dict) or not data.get('columns'):
            return None
        fks = self.foreign_keys(table)
        schema = compact_columns({**data, 'foreign_keys': fks})
        logical = self.logical_foreign_key_hints(table, fks)
        if logical:
            schema['logical_foreign_keys'] = logical
        enums = self.table_enum_values(table)
        if enums:
            schema['enum_values'] = enums
        return schema

    def table_samples(self, table, columns, *, context=None, sample_filter=None):
        """Read at most two rows owned by this case; never fall back to historical rows."""
        if context is None:
            return []
        if sample_filter and sample_filter[0] not in {column['name'] for column in columns}:
            raise ValueError('Unknown sample column')
        if not any(column['name'] == 'id' for column in columns):
            return []
        return self.case_data.sample_rows(table, columns, context=context,
                                         sample_filter=sample_filter)

    def table_enrichment(self, table, structure, *, context=None, sample_filter=None):
        logical = self.logical_foreign_key_hints(table, structure.get('foreign_keys', []))
        samples = self.table_samples(table, structure['columns'],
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
            "AND a.data_type IN ('smallint','integer','bigint','numeric')" + table_filter + ';', metadata=True))
        groups = {}
        for item in columns:
            table, column = item['table'], item['column']
            if column == 'id' or column.endswith('_id'):
                groups.setdefault(table, set()).add(column)
        return groups

    def validate_worker_row(self, table, row, created_rows=None, *, context=None):
        return self.case_data.validate_worker_row(table, row, created_rows, context=context)

    def reference_ids(self, table, *, context=None):
        if context is None:
            return []
        return self.case_data.reference_rows(table, self._reference_keys(table).get(table, ()),
                                            context=context)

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
                "WHERE f.contype='f' AND tn.nspname='public' AND t.relname=" + sql_literal(table) + ';', metadata=True))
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
                "WHERE n.nspname='public' AND t.relkind='r' AND t.relname=" + sql_literal(table) + ';', metadata=True))
            parents = {}
            for row in rows:
                parents.setdefault(row['column'], []).append(row)
            self._named_parents[table] = parents
        return self._named_parents[table]

    def scope_metadata(self, tables):
        """Snapshot verified relations and unique keys; no business rows are read."""
        tables = sorted(set(tables))
        if not tables:
            return {}
        if self.relation_snapshot:
            tables = sorted(set(tables) | {r['target_table'] for r in self.relation_snapshot['relations']
                                          if r['enabled'] and r['table'] in tables})
        # The same key semantics apply to unique indexes and equality exclusions.
        unknown_dependencies = (
            "EXISTS (SELECT 1 FROM pg_depend dep "
            "LEFT JOIN pg_proc fn ON dep.refclassid='pg_proc'::regclass AND fn.oid=dep.refobjid "
            "LEFT JOIN pg_type ty ON dep.refclassid='pg_type'::regclass AND ty.oid=dep.refobjid "
            "LEFT JOIN pg_operator op ON dep.refclassid='pg_operator'::regclass AND op.oid=dep.refobjid "
            "LEFT JOIN pg_class rel ON dep.refclassid='pg_class'::regclass AND rel.oid=dep.refobjid "
            "WHERE dep.classid={catalog}::regclass AND dep.objid={oid} AND ("
            "fn.pronamespace<>'pg_catalog'::regnamespace "
            "OR (ty.typnamespace<>'pg_catalog'::regnamespace AND ty.typtype<>'e') "
            "OR op.oprnamespace<>'pg_catalog'::regnamespace "
            "OR (rel.relkind IN ('r','p') AND rel.oid<>t.oid)))")
        key_fields = (
            "'unknown_dependencies',(" + unknown_dependencies.format(catalog="'pg_class'", oid='i.indexrelid') +
            " OR EXISTS (SELECT 1 FROM unnest(i.indclass) cls(oid) JOIN pg_opclass op ON op.oid=cls.oid "
            "WHERE op.opcnamespace<>'pg_catalog'::regnamespace) "
            "OR EXISTS (SELECT 1 FROM pg_attribute a JOIN pg_type ty ON ty.oid=a.atttypid "
            "WHERE a.attrelid=t.oid AND a.attnum>0 AND NOT a.attisdropped "
            "AND ty.typnamespace<>'pg_catalog'::regnamespace AND ty.typtype<>'e') "
            "OR EXISTS (SELECT 1 FROM pg_constraint ck WHERE ck.conrelid=t.oid AND ck.contype='c' AND "
            + unknown_dependencies.format(catalog="'pg_constraint'", oid='ck.oid') + ") "
            "OR EXISTS (SELECT 1 FROM pg_trigger tr JOIN pg_proc fn ON fn.oid=tr.tgfoid "
            "WHERE tr.tgrelid=t.oid AND NOT tr.tgisinternal AND tr.tgenabled<>'D' "
            "AND fn.pronamespace<>'pg_catalog'::regnamespace AND tr.tgfoid NOT IN "
            "('data_control.track_row()'::regprocedure,'data_control.track_media()'::regprocedure,"
            "'data_control.guard_singleton_write()'::regprocedure))),"
            "'unknown_defaults',(SELECT coalesce(json_agg(a.attname),'[]'::json) FROM pg_attrdef df "
            "JOIN pg_attribute a ON a.attrelid=df.adrelid AND a.attnum=df.adnum WHERE df.adrelid=t.oid AND "
            + unknown_dependencies.format(catalog="'pg_attrdef'", oid='df.oid') + "),"
            "'columns',(SELECT json_agg(a.attname ORDER BY k.position) "
            "FROM unnest(i.indkey) WITH ORDINALITY k(number,position) LEFT JOIN pg_attribute a "
            "ON a.attrelid=t.oid AND a.attnum=k.number WHERE k.position<=i.indnkeyatts),"
            "'defaults',(SELECT json_object_agg(a.attname,a.atthasdef OR a.attidentity<>'' OR a.attgenerated<>'') "
            "FROM unnest(i.indkey) WITH ORDINALITY k(number,position) JOIN pg_attribute a "
            "ON a.attrelid=t.oid AND a.attnum=k.number WHERE k.position<=i.indnkeyatts),"
            "'id_default',(SELECT pg_get_expr(d.adbin,d.adrelid) FROM pg_attrdef d JOIN pg_attribute a "
            "ON a.attrelid=d.adrelid AND a.attnum=d.adnum WHERE d.adrelid=t.oid AND a.attname='id'),"
            "'identity',(SELECT a.attidentity<>'' FROM pg_attribute a WHERE a.attrelid=t.oid AND a.attname='id'),")
        supported_keys = (
            "i.indexprs IS NULL AND i.indisvalid AND i.indnkeyatts>0 "
            "AND NOT EXISTS (SELECT 1 FROM unnest(i.indkey) WITH ORDINALITY k(num,pos) "
            "LEFT JOIN pg_attribute a ON a.attrelid=t.oid AND a.attnum=k.num "
            "LEFT JOIN pg_collation col ON col.oid=i.indcollation[k.pos::integer-1] "
            "LEFT JOIN pg_opclass op ON op.oid=i.indclass[k.pos::integer-1] "
            "WHERE k.pos<=i.indnkeyatts AND NOT coalesce((a.atttypid IN "
            "('int2'::regtype,'int4'::regtype,'int8'::regtype,'text'::regtype,'varchar'::regtype) "
            "AND (i.indcollation[k.pos::integer-1]=0 OR "
            "i.indcollation[k.pos::integer-1]='pg_catalog.\"default\"'::regcollation) "
            "AND coalesce(col.collisdeterministic,true) AND op.opcdefault "
            "AND op.opcnamespace='pg_catalog'::regnamespace),false)) ")
        table_filter = ','.join(sql_literal(table) for table in tables)
        indexes = json.loads(self.query(
            "SELECT coalesce(json_agg(json_build_object('table',t.relname," + key_fields +
            "'supported'," + supported_keys +
            "AND NOT coalesce((to_jsonb(i)->>'indnullsnotdistinct')::boolean,false))), '[]'::json) "
            "FROM pg_index i JOIN pg_class t ON t.oid=i.indrelid JOIN pg_namespace n ON n.oid=t.relnamespace "
            "WHERE n.nspname='public' AND i.indisunique AND t.relname IN (" + table_filter + ');', metadata=True))
        # A partial exclusion is safely over-approximated by locking every equal tuple.
        exclusions = json.loads(self.query(
            "SELECT coalesce(json_agg(json_build_object('table',t.relname,'name',c.conname," + key_fields +
            "'supported'," + supported_keys + "AND am.amname='btree' "
            "AND cardinality(c.conexclop)=i.indnkeyatts "
            "AND NOT EXISTS (SELECT 1 FROM unnest(c.conexclop) WITH ORDINALITY e(operator,pos) "
            "LEFT JOIN pg_opclass op ON op.oid=i.indclass[e.pos::integer-1] "
            "WHERE NOT EXISTS (SELECT 1 FROM pg_amop member JOIN pg_operator eq ON eq.oid=member.amopopr "
            "WHERE member.amopfamily=op.opcfamily AND member.amopmethod=am.oid "
            "AND member.amopstrategy=3 AND member.amoppurpose='s' AND member.amopopr=e.operator "
            "AND member.amoplefttype=op.opcintype AND member.amoprighttype=op.opcintype "
            "AND eq.oprnamespace='pg_catalog'::regnamespace AND eq.oprname='=')))), '[]'::json) "
            "FROM pg_constraint c JOIN pg_index i ON i.indexrelid=c.conindid "
            "JOIN pg_class idx ON idx.oid=i.indexrelid JOIN pg_am am ON am.oid=idx.relam "
            "JOIN pg_class t ON t.oid=c.conrelid JOIN pg_namespace n ON n.oid=t.relnamespace "
            "WHERE c.contype='x' AND n.nspname='public' AND t.relname IN (" + table_filter + ');', metadata=True))
        result = {}
        for table in tables:
            physical = self.foreign_keys(table)
            parent_keys = {key['column']: key['key'] for key in physical}
            parents = {key['column']: key['table'] if key['schema'] == 'public'
                       and key['keys'] == 1 else None for key in physical}
            for column, parent in self.logical_parents(table).items():
                parents.setdefault(column, parent['table'])
                parent_keys.setdefault(column, parent['key'])
            table_exclusions = [item for item in exclusions if item['table'] == table]
            keys = [item for item in indexes if item['table'] == table]
            keys += [item for item in table_exclusions if item.get('supported') is True]
            unique, defaults = [], {}
            for item in keys:
                if item['supported'] and item['columns'] not in unique:
                    unique.append(item['columns'])
                for column in item.get('columns') or []:
                    if column is not None:
                        # Every repeated key must explicitly agree that no default exists.
                        value = (item.get('defaults') or {}).get(column)
                        defaults[column] = defaults.get(column, False) is not False or value is not False
            default = (keys[0].get('id_default') or '').strip() if keys else ''
            # Custom function semantics belong to the explicitly selected application adapter.
            allocator = bool(keys and keys[0].get('identity')) or default in self.platform.id_allocators
            allocator = allocator or bool(re.fullmatch(r"(?:pg_catalog\.)?nextval\('(?:''|[^'])*'::regclass\)", default))
            result[table] = {'parents': parents, 'unique': unique,
                             'unknown_dependencies': any(item.get('unknown_dependencies', False)
                                                         for item in keys + table_exclusions),
                             'unknown_defaults': sorted({column for item in keys + table_exclusions
                                                        for column in item.get('unknown_defaults', [])
                                                        if column != 'id' or not allocator}),
                             'parent_keys': parent_keys,
                             'logical_relations': [r for r in (self.relation_snapshot or {}).get('relations', [])
                                                   if r['table'] == table and r['enabled']],
                             'unresolved_columns': [r['column'] for r in (self.relation_snapshot or {}).get('unresolved', [])
                                                    if r['table'] == table and r['required']],
                             'exclusions': [item for item in table_exclusions if item.get('supported') is not True],
                             'defaults': defaults,
                             'id_allocator': allocator, 'id_default': default,
                             'unsupported_unique': any(not item['supported'] for item in keys)}
            identifiers = [r['column'] for r in (self.relation_snapshot or {}).get('non_foreign_keys', [])
                           if r['table'] == table]
            if identifiers:
                result[table]['non_foreign_keys'] = identifiers
        return result

