"""Explicit application integrations; generic database planning is the default."""
from exceptions import IntegrationNotConfigured


class GenericPlatform:
    name = 'generic'
    default_base_url = 'http://127.0.0.1'
    protected_tables = frozenset()
    login_tables = frozenset()
    readonly_reference_tables = frozenset()
    id_allocators = frozenset()
    account_table = None
    ownership_columns = {}
    reference_links = frozenset()
    shared_primary_keys = {}
    shared_audit_links = frozenset()
    non_foreign_keys = {}
    module_labels = {}

    def validate_group_identity(self, assigned, rows):
        pass

    def unavailable(self, feature):
        raise IntegrationNotConfigured(feature + '需要显式配置平台适配器（E2E_PLATFORM）')

    def planning_rules(self, environment):
        return ''

    def validate_series(self, table):
        pass

    def validate_insert(self, table, row):
        return None

    def validate_backfill(self, statement, inserted):
        raise ValueError('该平台禁止 setup UPDATE')

    def prepare_files(self, environment, run_id, writes):
        pass

    def validate_owned_insert(self, environment, table, row):
        pass

    def test_user_context(self, environment):
        self.unavailable('执行账号探查')

    def board_queries(self, environment):
        self.unavailable('业务区域探查')

    def create_sandbox(self, environment, context):
        self.unavailable('临时探查数据准备')

    def create_identity(self, environment, context):
        self.unavailable('账号凭据初始化')

    def create_api_probe(self, environment, context):
        return UnsupportedProbe()

    def build_browser(self, *args, **kwargs):
        self.unavailable('内置浏览器执行；也可由外部④实现')

    def verify_parallel_target(self, resources, signing_key):
        self.unavailable('应用与数据库的签名身份核验')

    def browser_login(self, browser, owner_token=None):
        self.unavailable('应用自动登录')

    def validate_page_target(self, environment, context, url, base_url):
        pass

    def probe_page_target(self, environment, target):
        if target:
            self.unavailable('业务页面定位')
        return environment.ensure()['app']['baseUrl'].rstrip('/')

    def cleanup_files(self, environment, settings, owner, creator):
        # The database lifecycle still refuses unconfirmed file/media records.
        pass


class UnsupportedProbe:
    unsettled = False

    def validate(self, args):
        raise ValueError('API 探查需要显式配置平台适配器（E2E_PLATFORM）')

    def run(self, args):
        return {'ok': False, 'error': {'code': 'PLATFORM_ADAPTER_REQUIRED',
                                     'message': 'API 探查需要显式配置平台适配器'}}


def load_platform(name='generic'):
    name = name.strip().lower() if isinstance(name, str) else name
    if name == 'generic':
        return GenericPlatform()
    if name == '4gaboards':
        from adapters.fourgaboards import FourGaBoards
        return FourGaBoards()
    raise ValueError('E2E_PLATFORM 只支持 generic 或 4gaboards；其他应用需提供显式平台适配')


def get_platform(environment):
    platform = getattr(environment, 'platform', None)
    return platform if isinstance(platform, GenericPlatform) else GenericPlatform()
