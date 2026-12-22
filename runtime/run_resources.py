"""Application batch locks and temporary-probe ownership lifecycle."""
import json
from pathlib import Path
from uuid import UUID, uuid4

from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.data_control import DataControl
from runtime.sql_lifecycle import lifecycle_query, lifecycle_result


class RunResources:
    def __init__(self, environment, *, signing_key=None):
        self.environment = environment
        self.signing_key = signing_key
        self.lease_run = None
        self.case_run = None
        self.data_control = None
        self.pending_probe = None
        self.lock = Path(__file__).resolve().parents[1] / '.runs' / 'direct-app.lock.json'

    def _create_lock(self, owner, message):
        self.lock.parent.mkdir(parents=True, exist_ok=True)
        try:
            with self.lock.open('x', encoding='utf-8') as stream:
                json.dump(owner, stream)
        except FileExistsError:
            raise IntegrationNotConfigured(message + str(self.lock)) from None

    def reserve_batch(self, batch_id):
        self._create_lock({'batch_id': batch_id}, '存在未释放的应用锁，请核对上轮清理结果。')

    def release_batch(self, batch_id):
        self.check_lock('batch_id', batch_id)
        self.parallel_batch(batch_id, start=False)
        self.lock.unlink()

    def browser_owner_token(self, context):
        return self.data_control.browser_owner_token(context) if self.data_control is not None else None

    def verify_parallel_target(self, signing_key):
        from adapters import get_platform
        return get_platform(self.environment).verify_parallel_target(self, signing_key)

    def parallel_batch(self, batch_id, *, start):
        batch_id = str(UUID(batch_id))
        function = 'start_parallel_batch' if start else 'finish_parallel_batch'
        result = self.environment.query("SELECT data_control.%s('%s'::uuid)::text;" % (function, batch_id))
        if result != batch_id:
            raise IntegrationError('Data Control', 'BATCH_IDENTITY_MISMATCH')

    def execute_setup(self, sql, context):
        available = self.environment.query("SELECT (data_control.triggers_ready() "
                                           "AND data_control.case_data_policy_version()=4)::text;")
        if available != 'true':
            raise IntegrationError('Chat2DB', 'DATA_CONTROL_SETUP_CAPABILITY_UNVERIFIED')
        owner = str(UUID(context.lease_id or context.run_id))
        creator = str(UUID(context.run_id))
        result = json.loads(self.environment.query(
            "SELECT data_control.apply_setup('%s'::uuid,'%s'::uuid,%s)::text;" % (owner, creator, sql_literal(sql))))
        if (result.get('run_id') != owner or result.get('creator_run_id') != creator
                or result.get('executed') is not True):
            raise RuntimeError('DATA_CONTROL_SETUP_NOT_VERIFIED')
        write_json(result, context.evidence_dir / 'setup-execution.json')
        return result

    def acquire(self, context):
        self.environment.ensure()
        owner = getattr(context, 'lease_id', None) or context.run_id
        if self.lease_run == owner:
            if owner != context.run_id:
                if self.case_run is None:
                    # Retain the attempted creator if the database response is lost.
                    self.case_run = context.run_id
                    self.data_control.enter_case(context.run_id)
                elif self.case_run != context.run_id:
                    raise IntegrationNotConfigured('上一条用例的数据归属尚未结束')
            return
        if owner != context.run_id:
            raise IntegrationNotConfigured('场景应用锁已失效，不能借用其他运行的锁')
        self._create_lock({'run_id': context.run_id}, '上轮运行未释放应用锁，请先核对清理结果：')
        self.lease_run = context.run_id
        self.data_control = DataControl(self.environment, context, signing_key=self.signing_key)
        self.data_control.start(tagged=self.signing_key is not None)


    def dry_run_pair(self, setup_sql, teardown_sql, context):
        """Run and roll back both statements within one server-side subtransaction."""
        available = self.environment.query(
            "SELECT (to_regprocedure('data_control.apply_setup(uuid,uuid,text)') IS NOT NULL "
            "AND data_control.triggers_ready() "
            "AND data_control.case_data_policy_version()=4)::text;")
        if available != 'true':
            raise IntegrationError('Data Control', 'DRY_RUN_CAPABILITY_UNVERIFIED')
        owner, creator = str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))
        try:
            result = self._execute_lifecycle(setup_sql, teardown_sql, context)
        except (ValueError, TypeError):
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT') from None
        if (not isinstance(result, dict) or result.get('run_id') != owner
                or result.get('creator_run_id') != creator or result.get('rolled_back') is not True
                or type(result.get('ok')) is not bool):
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
        if result['ok']:
            if type(result.get('registered_rows')) is not int or result['registered_rows'] < 0:
                raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
            verified = {key: result[key] for key in ('run_id', 'creator_run_id', 'ok', 'rolled_back', 'registered_rows')}
            if 'setup_tables' in result:
                if (not isinstance(result['setup_tables'], list)
                        or any(not isinstance(table, str) for table in result['setup_tables'])):
                    raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
                verified['setup_tables'] = result['setup_tables']
            return verified
        state = result.get('sqlstate', '')
        descriptions = {'23502': '必填字段缺失', '23503': '外键引用不合法', '23505': '唯一键冲突',
                        '23514': 'CHECK 约束不满足', '23P01': '排他约束冲突',
                        '42601': 'SQL 语法不合法', '42703': '列不存在', '42804': '字段类型不匹配',
                        '42846': '类型转换不支持', '42883': '函数或操作符参数类型不匹配'}
        if (not isinstance(state, str) or len(state) != 5 or not state.isascii() or not state.isalnum()
                or state != state.upper() or not (state in descriptions or state.startswith(('22', '23')))):
            raise IntegrationError('Data Control', 'DRY_RUN_DATABASE_ERROR')
        diagnostic = {key: result.get(key, '') for key in ('table', 'column', 'constraint')}
        if any(not isinstance(value, str) for value in diagnostic.values()):
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
        phase = result.get('phase', 'setup')
        if phase not in {'setup', 'teardown'}:
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
        return {'ok': False, 'rolled_back': True, 'sqlstate': state, 'phase': phase, **diagnostic,
                'reason': descriptions.get(state, '字段值、类型或完整性约束不合法')}

    def _execute_lifecycle(self, setup_sql, teardown_sql, context):
        return lifecycle_result(self.environment.query(lifecycle_query(setup_sql, teardown_sql, context)), context)

    def check_lock(self, field, owner):
        if json.loads(self.lock.read_text(encoding='utf-8')).get(field) != owner:
            raise RuntimeError('运行锁归属不匹配')

    def cleanup_data_control(self, context):
        lease = getattr(context, 'lease_id', None)
        if self.data_control is not None and lease and lease == self.lease_run and lease != context.run_id:
            if self.case_run is None:
                return None
            if self.case_run != context.run_id:
                raise RuntimeError('用例清理归属不匹配')
            result = self.data_control.close_case(context.run_id)
            self.case_run = None
            return result
        if self.data_control is not None and self.lease_run == context.run_id:
            self.data_control.close()
            self.case_run = None
            return dict(self.data_control.record)


    def release(self, context):
        if self.pending_probe is not None and context.run_id != self.pending_probe.run_id:
            raise RuntimeError('PLANNING_PROBE_CLEANUP_PENDING：临时探查未确认清理，保留文档占用')
        if getattr(context, 'lease_id', None) and context.lease_id != context.run_id:
            self.cleanup_data_control(context)
            return
        if self.lease_run != context.run_id:
            return
        self.check_lock('run_id', context.run_id)
        self.cleanup_data_control(context)
        self.lock.unlink()
        self.lease_run = None
