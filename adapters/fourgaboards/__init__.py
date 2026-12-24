"""4gaBoards rules, isolated from generic SQL planning and resource management."""
import json
import re
from uuid import uuid4
from urllib.parse import urlsplit

from adapters import GenericPlatform
from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.file_storage import DIRECTORY_NAME
from tools.planning_prompt import load_prompt_sections


class FourGaBoards(GenericPlatform):
    name = '4gaboards'
    module_labels = {
        'user_account': '用户', 'user_prefs': '用户', 'session': '会话', 'mail_token': '邮件验证',
        'project': '项目', 'project_manager': '项目', 'project_membership': '项目',
        'board': '看板', 'board_membership': '看板', 'list': '列表', 'card': '卡片',
        'card_membership': '卡片', 'card_subscription': '卡片订阅', 'card_label': '标签',
        'label': '标签', 'attachment': '附件', 'comment': '评论', 'notification': '通知',
        'task': '任务', 'action': '活动',
    }
    default_base_url = 'http://127.0.0.1:1337'
    protected_tables = frozenset({'core', 'migration', 'migration_lock'})
    login_tables = frozenset({'session', 'user_account', 'user_prefs'})
    readonly_reference_tables = frozenset({'core'})
    id_allocators = frozenset({'next_id()', 'public.next_id()'})
    account_table = 'user_account'
    # Inbox records belong to recipients even when they reference a business object.
    ownership_columns = {'user_account': (), 'notification': ('user_id',), 'card_label': ('card_id',)}
    reference_links = frozenset({('card', 'cover_attachment_id')})
    shared_primary_keys = {'user_prefs': 'user_account'}
    shared_audit_links = frozenset({('created_by_id', 'user_account'), ('updated_by_id', 'user_account')})
    non_foreign_keys = {('system_notification', 'system_notification_id'): 'uuid'}

    def validate_group_identity(self, assigned, rows):
        accounts = {key for key in assigned if key[0] == 'user_account'}
        if not accounts:
            raise ValueError('组内每篇文档须准备独立登录账号')
        for key in accounts:
            if ('user_prefs', key[1]) not in assigned or rows[key].get('password', '').lower() != 'null':
                raise ValueError('独立登录账号须配套同归属偏好且 password=NULL')

    def planning_rules(self, environment):
        sections = load_prompt_sections('platforms/4gaboards_sql_rules.txt')
        worker = environment.ensure().get('worker')
        key = 'sandbox_identity' if isinstance(worker, dict) and worker.get('sandbox') is True else 'default_identity'
        return '\n' + sections['rules'].replace('{identity}', sections[key])

    def validate_series(self, table):
        if table in {'user_account', 'user_prefs', 'attachment'}:
            raise ValueError('该表的专用宿主校验不支持 generate_series')

    def validate_backfill(self, statement, inserted):
        from adapters.fourgaboards.attachments import check_cover
        check_cover(statement, inserted)

    def prepare_files(self, environment, run_id, writes):
        from adapters.fourgaboards.attachments import prepare_attachments
        prepare_attachments(environment, run_id, writes)

    def validate_insert(self, table, row):
        if table in self.protected_tables:
            raise ValueError('平台系统表禁止作为用例数据写入：' + table)
        if table == 'attachment':
            from adapters.fourgaboards.attachments import check_fixture
            check_fixture(row)
            dirname = row.get('dirname', '')
            if dirname != 'gen_random_uuid' and (not dirname.startswith("'") or not dirname.endswith("'")
                    or not DIRECTORY_NAME.fullmatch(dirname[1:-1].replace("''", "'"))):
                raise ValueError('attachment.dirname 仅允许安全目录名或 gen_random_uuid()')
        if table != 'user_account':
            return None
        identity = {}
        for field in ('username', 'email'):
            value = row.get(field, '')
            if not value.startswith("'") or not value.endswith("'"):
                raise ValueError('临时用户（待测目标对象）必须使用明确的用户名和邮箱')
            identity[field] = value[1:-1].replace("''", "'")
        if re.fullmatch(r"[1-9][0-9]*|'[1-9][0-9]*'", row.get('id', '')) is None:
            raise ValueError('临时用户（待测目标对象）必须显式指定新 ID，供偏好和成员关系使用')
        return dict(identity, user_id=row['id'].strip("'"))

    def validate_owned_insert(self, environment, table, row):
        worker = environment.ensure().get('worker')
        if table == 'user_account' and worker and row.get('id', '').strip("'") == worker['user_id']:
            raise ValueError('默认用例账号已经存在，不能作为新增用户再次插入')

    def test_user_context(self, environment):
        username = sql_literal(environment.ensure()['app']['username'])
        value = environment.query("SELECT json_build_object('id',u.id::text,'username',u.username,'is_admin',u.is_admin,"
            "'has_logged_in',u.last_login IS NOT NULL,'preferences_id',p.id::text) "
            "FROM public.user_account u JOIN public.user_prefs p ON p.id=u.id WHERE u.username=" + username + ';')
        if not value:
            raise IntegrationNotConfigured('原数据库中未找到测试账号及其偏好，未修改已有账号')
        return json.loads(value)

    def board_queries(self, environment):
        from adapters.fourgaboards.boards import BoardQueries
        return BoardQueries(environment)

    def create_sandbox(self, environment, context):
        from adapters.fourgaboards.sandbox import DocumentSandbox
        return DocumentSandbox(environment, context)

    def create_identity(self, environment, context):
        from adapters.fourgaboards.identity import CaseIdentity
        return CaseIdentity(environment, context)

    def create_api_probe(self, environment, context):
        from adapters.fourgaboards.api_probe import APIProbe
        return APIProbe(environment, context)

    def build_browser(self, *args, **kwargs):
        from adapters.fourgaboards.browser import build_leased_browser
        return build_leased_browser(*args, **kwargs)

    def verify_parallel_target(self, resources, signing_key):
        from tools.data_control import signing_secret, sign_owner
        from tools.http_client import HttpClient
        app = resources.environment.ensure()['app']
        if urlsplit(app['baseUrl']).path.rstrip('/'):
            raise IntegrationNotConfigured('并行测试的应用地址需要使用站点根地址')
        try:
            database = json.loads(resources.environment.query('SELECT data_control.parallel_identity()::text;'))
        except (IntegrationError, ValueError):
            raise IntegrationNotConfigured('Chat2DB 目标库尚未提供 Data Control 并行身份校验') from None
        nonce = str(uuid4())
        token = sign_owner(signing_secret(signing_key), nonce, nonce)
        try:
            response = HttpClient('4gaBoards', app['baseUrl'],
                headers={'Cookie': 'dataControlOwner=' + token}, timeout=10).json('/api/data-control/capability')
        except IntegrationError:
            raise IntegrationNotConfigured('应用未通过 Data Control 并行身份校验，请核对 hook 和签名密钥') from None
        if (not isinstance(database, dict) or database.get('protocol') != 2
                or not database.get('installation') or not database.get('database_oid') or not database.get('postmaster')
                or response != {'nonce': nonce, 'database': database, 'hook_protocol': 4}):
            raise IntegrationNotConfigured('应用和 Chat2DB 未确认连到同一个已升级的数据库')

    def browser_login(self, browser, owner_token=None):
        app = browser.state['app']
        if not browser.started:
            browser.start(owner_token=owner_token)
        failed = False
        try:
            browser.command('auth', 'save', browser.session, '--url', app['baseUrl'] + '/login',
                '--username', app['username'], '--password-stdin', '--username-selector', 'input[name="emailOrUsername"]',
                '--password-selector', 'input[name="password"]', '--submit-selector', 'button[type="submit"]',
                stdin=app['password'] + '\n')
            browser.command('auth', 'login', browser.session)
            browser.command('wait', '--fn', '!document.querySelector(\'input[name="password"]\')')
        except BaseException:
            failed = True
            raise
        finally:
            try:
                browser.command('auth', 'delete', browser.session)
            except Exception:
                if not failed:
                    raise

    def validate_page_target(self, environment, context, url, base_url):
        from adapters.fourgaboards.pages import validate_case_page
        return validate_case_page(environment, context, url, base_url)

    def probe_page_target(self, environment, target):
        base = environment.ensure()['app']['baseUrl'].rstrip('/')
        return base + '/boards/' + target['board_id'] if target else base

    def cleanup_files(self, environment, settings, owner, creator):
        from adapters.fourgaboards.attachment_cleanup import cleanup_attachments
        from adapters.fourgaboards.media_cleanup import cleanup_media
        if settings.get('E2E_ATTACHMENT_ROOT'):
            cleanup_attachments(environment, settings['E2E_ATTACHMENT_ROOT'], owner, creator)
        cleanup_media(environment, settings, owner, creator)
