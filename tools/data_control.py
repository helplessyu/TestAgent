"""Database ownership and cleanup for a test run."""
import json
import hmac
import re
from uuid import UUID

from runtime.state_store import write_json


def signing_secret(key):
    if not isinstance(key, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', key):
        raise ValueError('Data Control 签名密钥必须为 32 字节十六进制')
    return bytes.fromhex(key)


def sign_owner(secret, run_id, creator_id):
    payload = str(UUID(run_id)) + '.' + str(UUID(creator_id))
    return payload + '.' + hmac.new(secret, payload.encode('ascii'), 'sha256').hexdigest()


class DataControl:
    def __init__(self, environment, context, *, signing_key=None, batch_id=None):
        self.environment = environment
        self.run_id = str(UUID(context.run_id))
        self._signing_key = signing_secret(signing_key) if signing_key is not None else None
        self.batch_id = str(UUID(batch_id)) if batch_id is not None else None
        self.path = context.evidence_dir / 'data-control.json'
        self.record = {'run_id': self.run_id, 'status': 'STARTING',
                       'verification_scope': 'registered_rows_only',
                       'scope': 'exclusive_local_database_inserts'}

    def browser_owner_token(self, context):
        if self.record['scope'] != 'tagged_database_writes':
            return None
        owner = str(UUID(context.lease_id or context.run_id))
        if self.record['status'] != 'ACTIVE' or owner != self.run_id:
            raise RuntimeError('DATA_CONTROL_BROWSER_OWNER_MISMATCH')
        return sign_owner(self._signing_key, owner, context.run_id)

    def _call(self, function, *, batch_id=None):
        batch = ",'%s'::uuid" % batch_id if batch_id is not None else ''
        value = json.loads(self.environment.query(
            "SELECT data_control.%s('%s'::uuid%s)::text;" % (function, self.run_id, batch)))
        if not isinstance(value, dict) or value.get('run_id') != self.run_id:
            raise RuntimeError('DATA_CONTROL_RESULT_IDENTITY_MISMATCH')
        return value

    def enter_case(self, run_id):
        creator = str(UUID(run_id))
        result = json.loads(self.environment.query(
            "SELECT data_control.enter_case('%s'::uuid,'%s'::uuid)::text;" % (self.run_id, creator)))
        if (result.get('run_id') != self.run_id or result.get('creator_run_id') != creator
                or result.get('status') != 'ACTIVE'):
            raise RuntimeError('DATA_CONTROL_CASE_NOT_ACTIVE')

    def close_case(self, run_id):
        from tools.sql_policy import data_control_teardown_sql
        creator = str(UUID(run_id))
        self._cleanup_files(creator)
        if self.record['scope'] == 'tagged_database_writes':
            command = "SELECT data_control.finish_case('%s'::uuid,'%s'::uuid)::text;" % (self.run_id, creator)
        else:
            command = data_control_teardown_sql(creator).removesuffix(';') + '::text;'
        result = json.loads(self.environment.query(command))
        if (result.get('run_id') != self.run_id or result.get('creator_run_id') != creator
                or result.get('status') != 'CLEAN' or type(result.get('remaining')) is not int or result['remaining'] != 0):
            raise RuntimeError('DATA_CONTROL_CASE_CLEANUP_NOT_VERIFIED')
        return result

    def start(self, *, tagged=False):
        if tagged:
            if self._signing_key is None:
                raise ValueError('带身份的运行必须配置浏览器签名密钥')
            self.record['scope'] = 'tagged_database_writes'
        write_json(self.record, self.path)
        try:
            result = self._call('start_tagged_run' if tagged else 'start_run', batch_id=self.batch_id)
            if result.get('status') != 'ACTIVE' or (tagged and result.get('tagged') is not True):
                raise RuntimeError('DATA_CONTROL_NOT_ACTIVE')
            self.record.update(result)
        except Exception:
            self.record['status'] = 'DIRTY'
            raise
        finally:
            write_json(self.record, self.path)

    def quarantine(self, reason):
        from contracts.data_plan import sql_literal
        result = json.loads(self.environment.query(
            "SELECT data_control.quarantine_run('%s'::uuid,%s)::text;" % (self.run_id, sql_literal(reason))))
        if result.get('run_id') != self.run_id or result.get('status') not in {'DIRTY', 'CLEAN'}:
            raise RuntimeError('DATA_CONTROL_QUARANTINE_NOT_VERIFIED')
        self.record.update(result)
        write_json(self.record, self.path)
        return result

    def _cleanup_files(self, creator=None):
        from config import _settings
        settings = _settings()
        root = settings.get('E2E_ATTACHMENT_ROOT')
        if root:
            from runtime.attachment_cleanup import cleanup_attachments
            cleanup_attachments(self.environment, root, self.run_id, creator)
        from runtime.media_cleanup import cleanup_media
        cleanup_media(self.environment, settings, self.run_id, creator)

    def close(self):
        if self.record['status'] == 'CLEAN':
            return
        self.record['status'] = 'CLEANING'
        write_json(self.record, self.path)
        try:
            self._cleanup_files()
            result = self._call('finish_run')
            if result.get('status') != 'CLEAN' or type(result.get('remaining')) is not int or result['remaining'] != 0:
                raise RuntimeError('DATA_CONTROL_CLEANUP_NOT_VERIFIED')
            self.record.update(result)
        except Exception:
            self.record['status'] = 'DIRTY'
            raise
        finally:
            write_json(self.record, self.path)
