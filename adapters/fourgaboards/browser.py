"""Host-local adapter; browser actions remain in the existing implementation."""
import json
from uuid import UUID

from config import _settings
from adapters.fourgaboards.identity import CaseIdentity
from schemas import RunContext
from tools.browser_session import BrowserSession
from tools.data_control import DataControl
from tools.direct_environment import DirectEnvironment
from tools.opencode_browser import OpenCodeBrowser


class LeasedCaseIdentity(CaseIdentity):
    def __init__(self, environment, context):
        self.environment, self.context = environment, context
        self.accounts, self.worker = {}, {}

    def _owned_user(self, user_id):
        # The inherited query still requires this exact user to be owned by the lease.
        self.worker = {'user_id': str(int(user_id))}
        return super()._owned_user(user_id)


class LeasedBrowserSession(BrowserSession):
    def __init__(self, environment, lease_id, headed=False):
        super().__init__(environment, headed=headed)
        self.lease_id, self.lease_credentials = lease_id, None

    def start(self, context, config, deadline):
        if context.run_id != self.lease_id or context.lease_id is not None:
            raise ValueError('浏览器只能使用已获准的文档租约')
        super().start(context, config, deadline)

    def _identities(self):
        if self.lease_credentials is None:
            self.lease_credentials = LeasedCaseIdentity(self.environment, self.context)
        self.lease_credentials.context = self.context
        self.identities = self.lease_credentials
        return self.lease_credentials

    def release(self, context):
        raise RuntimeError('RESOURCE_SERVICE_OWNS_TEARDOWN')


class LeasedBrowser(OpenCodeBrowser):
    def execute(self, case, context, test_data=None):
        users = [user for user in self.users if user['user_id'] not in self.user_cases
                 or case.case_id in self.user_cases[user['user_id']]]
        return super().execute(case, context, {**(test_data or {}), 'target_users': users})


def build_leased_browser(lease, item, directory, *, runtime=None, headed=False):
    identity = str(UUID(lease['lease_id']))
    if lease.get('status') != 'ACTIVE' or lease.get('document_id') != item['document_id']:
        raise ValueError('未获准的文档租约')
    key = _settings().get('DATA_CONTROL_SIGNING_KEY')
    if not key:
        raise ValueError('本地浏览器适配需要现有 DATA_CONTROL_SIGNING_KEY')
    env = DirectEnvironment(runtime, signing_key=key)
    state = env.ensure()
    active = json.loads(env.query("SELECT coalesce((SELECT json_build_object('active',true) FROM data_control.runs "
        "WHERE id='%s'::uuid AND closed_at IS NULL AND tagged AND active_case_id IS NULL),'{}'::json)::text;" % identity))
    if active != {'active': True}:
        raise ValueError('数据库租约未激活或身份不匹配')
    env.resources.verify_parallel_target(key)
    state.pop('worker', None)  # No invented default account, project or role.
    context = RunContext(identity, item['document_id'], directory, lease['source_hash'])
    control = DataControl(env, context, signing_key=key)
    control.record.update(status='ACTIVE', scope='tagged_database_writes')
    env.resources.lease_run, env.resources.data_control = identity, control
    users = json.loads(env.query("SELECT coalesce(json_agg(json_build_object('user_id',u.id::text,"
        "'username',u.username,'email',u.email,'is_admin',u.is_admin)),'[]'::json)::text "
        "FROM public.user_account u JOIN data_control.resources r ON r.table_name='user_account' AND r.row_id=u.id "
        "WHERE r.run_id='%s'::uuid AND r.creator_run_id='%s'::uuid AND NOT r.retired AND u.deleted_at IS NULL;"
        % (identity, identity)))
    browser = LeasedBrowser(env, headed=headed, tools=LeasedBrowserSession(env, identity, headed=headed))
    browser.users = users
    browser.user_cases = {ref['id']: ids for key, ids in lease.get('case_data_owners', {}).items()
                          if (ref := lease['test_data'][key])['table'] == 'user_account'}
    return browser
