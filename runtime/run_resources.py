"""Manage application locks and Data Control ownership for runs and parallel batches."""
import json
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID, uuid4

from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.data_control import DataControl, sign_owner, signing_secret
from tools.http_client import HttpClient


class RunResources:
    def __init__(self, environment, *, batch_id=None, signing_key=None):
        self.environment = environment
        self.batch_id = str(UUID(batch_id)) if batch_id is not None else None
        self.signing_key = signing_key
        self.lease_run = None
        self.case_run = None
        self.data_control = None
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

    def release_batch(self, batch_id, *, dirty=False):
        self.check_lock('batch_id', batch_id)
        if dirty:
            result = self.environment.query(
                "SELECT data_control.finish_dirty_batch('%s'::uuid)::text;" % UUID(batch_id))
            if result != str(UUID(batch_id)):
                raise IntegrationError('Data Control', 'BATCH_IDENTITY_MISMATCH')
        else:
            self.parallel_batch(batch_id, start=False)
        self.lock.unlink()

    def browser_owner_token(self, context):
        return self.data_control.browser_owner_token(context) if self.data_control is not None else None

    def verify_parallel_target(self, signing_key):
        secret = signing_secret(signing_key)
        app = self.environment.ensure()['app']
        address = urlsplit(app['baseUrl'])
        if address.path.rstrip('/'):
            raise IntegrationNotConfigured('并行测试的应用地址需要使用站点根地址')
        try:
            database = json.loads(self.environment.query('SELECT data_control.parallel_identity()::text;'))
        except (IntegrationError, ValueError):
            raise IntegrationNotConfigured('Chat2DB 目标库尚未提供 Data Control 并行身份校验') from None
        nonce = str(uuid4())
        token = sign_owner(secret, nonce, nonce)
        client = HttpClient('4gaBoards', app['baseUrl'],
                            headers={'Cookie': 'dataControlOwner=' + token}, timeout=10)
        try:
            response = client.json('/api/data-control/capability')
        except IntegrationError:
            raise IntegrationNotConfigured('应用未通过 Data Control 并行身份校验，请核对 hook 和签名密钥') from None
        if (not isinstance(database, dict) or database.get('protocol') != 2
                or not database.get('installation') or not database.get('database_oid') or not database.get('postmaster')
                or response != {'nonce': nonce, 'database': database, 'hook_protocol': 4}):
            raise IntegrationNotConfigured('应用和 Chat2DB 未确认连到同一个已升级的数据库')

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
        if self.batch_id is not None:
            self.check_lock('batch_id', self.batch_id)
            self.lease_run = context.run_id
            self.data_control = DataControl(self.environment, context, signing_key=self.signing_key, batch_id=self.batch_id)
            self.data_control.start(tagged=True)
            return
        self._create_lock({'run_id': context.run_id}, '上轮运行未释放应用锁，请先核对清理结果：')
        self.lease_run = context.run_id
        self.data_control = DataControl(self.environment, context, signing_key=self.signing_key)
        self.data_control.start(tagged=self.signing_key is not None)

    def dry_run_setup(self, sql, context):
        """Preflight trigger-captured INSERTs; only verified rolled-back candidate errors are repairable."""
        available = self.environment.query(
            "SELECT (to_regprocedure('data_control.dry_run_setup(uuid,uuid,text)') IS NOT NULL "
            "AND data_control.triggers_ready() "
            "AND data_control.case_data_policy_version()=4)::text;")
        if available != 'true':
            raise IntegrationError('Data Control', 'DRY_RUN_CAPABILITY_UNVERIFIED')
        owner, creator = str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))
        try:
            result = json.loads(self.environment.query(
                "SELECT data_control.dry_run_setup('%s'::uuid,'%s'::uuid,%s)::text;"
                % (owner, creator, sql_literal(sql))))
        except (ValueError, TypeError):
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT') from None
        if (not isinstance(result, dict) or result.get('run_id') != owner
                or result.get('creator_run_id') != creator or result.get('rolled_back') is not True
                or type(result.get('ok')) is not bool):
            raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
        if result['ok']:
            if type(result.get('registered_rows')) is not int or result['registered_rows'] < 0:
                raise IntegrationError('Data Control', 'INVALID_DRY_RUN_RESULT')
            return {key: result[key] for key in ('run_id', 'creator_run_id', 'ok', 'rolled_back', 'registered_rows')}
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
        return {'ok': False, 'rolled_back': True, 'sqlstate': state, **diagnostic,
                'reason': descriptions.get(state, '字段值、类型或完整性约束不合法')}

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

    def quarantine(self, context, reason, *, worker_stopped=True):
        if self.lease_run != context.run_id or self.data_control is None:
            raise RuntimeError('隔离运行的归属不匹配')
        if not worker_stopped and self.data_control.record.get('scope') != 'tagged_database_writes':
            raise IntegrationNotConfigured('未确认停止的浏览器需要签名归属隔离，不能继续复用无签名环境')
        result = self.data_control.quarantine(reason)
        if self.batch_id is None:
            self.check_lock('run_id', context.run_id)
            self.lock.unlink()
        self.lease_run, self.case_run = None, None
        return result

    def release(self, context):
        if getattr(context, 'lease_id', None) and context.lease_id != context.run_id:
            self.cleanup_data_control(context)
            return
        if self.lease_run != context.run_id:
            return
        if self.batch_id is not None:
            self.check_lock('batch_id', self.batch_id)
            self.cleanup_data_control(context)
            self.lease_run = None
            return
        self.check_lock('run_id', context.run_id)
        self.cleanup_data_control(context)
        self.lock.unlink()
        self.lease_run = None
