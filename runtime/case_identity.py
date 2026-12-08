"""Private credentials for case-owned actors; only public identity leaves this module."""
import json
import secrets
import bcrypt
from uuid import UUID

from contracts.data_plan import sql_literal
from exceptions import IntegrationNotConfigured


class CaseIdentity:
    def __init__(self, environment, context):
        self.environment, self.context = environment, context
        state = environment.ensure()
        self.worker = state.get('worker')
        if not self.worker or not self.worker.get('sandbox'):
            raise IntegrationNotConfigured('身份凭据需要当前用例沙箱')
        self.accounts = {}
        account = environment.case_account
        if isinstance(account, dict) and account['user_id'] == self.worker['user_id']:
            self.accounts[account['user_id']] = {'password': account['password']}

    def _owned_user(self, user_id):
        user_id = str(int(user_id))
        owner = str(UUID(self.context.lease_id or self.context.run_id))
        creator = str(UUID(self.context.run_id))
        row = json.loads(self.environment.query(
            "SELECT coalesce((SELECT json_build_object('user_id',u.id::text,'username',u.username,"
            "'is_admin',u.is_admin,'has_password',u.password IS NOT NULL) "
            "FROM public.user_account u JOIN data_control.resources r ON r.table_name='user_account' "
            "AND r.row_id=u.id CROSS JOIN public.user_account a "
            f"WHERE u.id={user_id} AND u.deleted_at IS NULL AND a.id={int(self.worker['user_id'])} "
            f"AND r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid AND NOT r.retired), '{{}}'::json);"))
        if not row or row.get('user_id') != user_id or not row.get('username'):
            raise ValueError('只能使用本用例拥有且尚未删除的临时用户')
        return row

    def prepare(self, user_id):
        if not isinstance(user_id, str) or not user_id.isascii() or not user_id.isdecimal():
            raise ValueError('需要明确的数字字符串用户 ID')
        row = self._owned_user(user_id)
        if user_id not in self.accounts:
            if row['has_password']:
                raise IntegrationNotConfigured('宿主不知道该待测目标对象的登录密码，不能覆盖其已设密码')
            account = self._password()
            owner = str(UUID(self.context.lease_id or self.context.run_id))
            creator = str(UUID(self.context.run_id))
            self.environment.resources.execute_setup(f"""DO $target$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM public.user_prefs p JOIN data_control.resources r
      ON r.table_name='user_prefs' AND r.row_id=p.id WHERE p.id={int(user_id)}
      AND r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid AND NOT r.retired) THEN
    RAISE EXCEPTION 'IDENTITY_PREFERENCES_NOT_PREPARED';
  END IF;
  UPDATE public.user_account SET password={sql_literal(account['hash'])}
    WHERE id={int(user_id)} AND password IS NULL AND EXISTS (
      SELECT 1 FROM data_control.resources r WHERE r.table_name='user_account' AND r.row_id={int(user_id)}
      AND r.run_id='{owner}'::uuid AND r.creator_run_id='{creator}'::uuid AND NOT r.retired);
  IF NOT FOUND THEN RAISE EXCEPTION 'IDENTITY_USER_NOT_OWNED_OR_PASSWORD_SET'; END IF;
END $target$;""", self.context)
            self.accounts[user_id] = account
        return {'user_id': user_id, 'username': row['username'], 'is_admin': row['is_admin'],
                'protected': False}

    @staticmethod
    def _password():
        password = secrets.token_urlsafe(24)
        return {'password': password, 'hash': bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()}

    def secret(self, user_id, field):
        if field not in {'password', 'new_password'}:
            raise ValueError('仅临时用户可填写身份密码')
        self.prepare(user_id)
        account = self.accounts[user_id]
        if field == 'new_password' and field not in account:
            account[field] = secrets.token_urlsafe(24)
        return account[field]

    def login_succeeded(self, user_id, use_new_password):
        if use_new_password:
            account = self.accounts[user_id]
            account['password'] = account.pop('new_password')
