"""Install the checked-in trigger-based Data Control registry without invoking any model."""
import hashlib
from pathlib import Path
from uuid import uuid4
from config import _settings

from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.direct_environment import DirectEnvironment


def install():
    platform_name = _settings().get('E2E_PLATFORM', '').strip().lower() or 'generic'
    if platform_name not in {'generic', '4gaboards'}:
        raise ValueError('Unsupported E2E_PLATFORM: ' + platform_name)
    env = DirectEnvironment()
    resources = env.resources
    installation_id = str(uuid4())
    directory = resources.lock.parent / ('data-control-install-' + installation_id)
    source = (Path(__file__).with_name('data_control.sql')).read_text(encoding='utf-8').strip()
    if not source.startswith('BEGIN;') or not source.endswith('COMMIT;'):
        raise ValueError('Data Control migration must have an explicit transaction wrapper')
    platform = (Path(__file__).with_name('4gaboards_data_control_policy.sql').read_text(encoding='utf-8')
                if platform_name == '4gaboards' else '')
    resources._create_lock({'operation': 'install-data-control', 'id': installation_id}, '应用正在运行，请先完成清理：')
    try:
        installed = env.query("SELECT (to_regclass('data_control.runs') IS NOT NULL)::text;")
        if installed == 'true':
            active = env.query('SELECT ((SELECT count(*) FROM data_control.runs WHERE closed_at IS NULL) '
                               '+ (SELECT count(*) FROM data_control.parallel_batch))::text;')
            if active != '0':
                raise IntegrationNotConfigured('存在活跃运行或批次，未更新 Data Control')
        # One server statement/transaction; never route DDL through the AI SQL executor.
        sql = 'DO $install$ BEGIN EXECUTE ' + sql_literal(source[len('BEGIN;'):-len('COMMIT;')] + '\n' + platform) + '; END $install$;'
        client = env.connect()
        result = client.http.json('/api/rdb/dml/execute', {
            'dataSourceId': client.config.data_source_id, 'databaseName': client.config.database_name,
            'schemaName': client.config.schema_name, 'sql': sql,
            'pageNo': 1, 'pageSize': 100, 'single': True})
        if result.get('success') is not True or not result.get('data') or any(
                row.get('success') is not True for row in result['data']):
            message = next((row.get('message') or row.get('errorMessage') for row in result.get('data') or []
                            if row.get('success') is not True and (row.get('message') or row.get('errorMessage'))),
                           result.get('errorMessage') or 'Database returned no diagnostic')
            write_json({'id': installation_id, 'status': 'FAILED', 'database_error': str(message).splitlines()[0][:500]},
                       directory / 'installation.json')
            raise IntegrationError('Data Control install', 'MIGRATION_FAILED')
        case_version = env.query('SELECT data_control.case_data_policy_version()::text;')
        ready = env.query("SELECT (data_control.platform_policy()->>'platform'=" + sql_literal(platform_name) + " AND "
                          "data_control.triggers_ready() AND "
                          "to_regprocedure('data_control.configure_relations(text,jsonb)') IS NOT NULL AND "
                          "to_regprocedure('data_control.readonly_reference_exists(text,text,text)') IS NOT NULL AND "
                          "to_regprocedure('data_control.dry_run_setup(uuid,uuid,text)') IS NOT NULL AND "
                          "to_regprocedure('data_control.activate_group(uuid,uuid,jsonb,jsonb)') IS NOT NULL AND "
                          "to_regprocedure('data_control.deactivate_group(uuid)') IS NOT NULL AND "
                          "to_regprocedure('data_control.confirm_media_cleanup(uuid,uuid,jsonb)') IS NOT NULL)::text;")
        if case_version != '4' or ready != 'true':
            raise IntegrationError('Data Control install', 'MIGRATION_NOT_VERIFIED')
        write_json({'id': installation_id, 'status': 'INSTALLED', 'case_data_policy_version': 4,
                    'platform': platform_name,
                    'source_sha256': hashlib.sha256((source + '\n' + platform).encode('utf-8')).hexdigest()},
                   directory / 'installation.json')
        print('Data Control 触发器已更新，用例数据策略版本：4。记录：' + str(directory))
    finally:
        resources.check_lock('id', installation_id)
        resources.lock.unlink()


if __name__ == '__main__':
    install()
