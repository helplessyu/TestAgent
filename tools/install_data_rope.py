"""Install the checked-in trigger-based Data Rope registry without invoking any model."""
import hashlib
from pathlib import Path
from uuid import uuid4

from contracts.data_plan import sql_literal
from exceptions import IntegrationError, IntegrationNotConfigured
from runtime.state_store import write_json
from tools.direct_environment import DirectEnvironment


def install():
    env = DirectEnvironment()
    resources = env.resources
    installation_id = str(uuid4())
    directory = resources.lock.parent / ('data-rope-install-' + installation_id)
    source = (Path(__file__).with_name('data_rope.sql')).read_text(encoding='utf-8').strip()
    if not source.startswith('BEGIN;') or not source.endswith('COMMIT;'):
        raise ValueError('Data Rope migration must have an explicit transaction wrapper')
    resources._create_lock({'operation': 'install-data-rope', 'id': installation_id}, '应用正在运行，请先完成清理：')
    try:
        installed = env.query("SELECT (to_regclass('e2e_rope.runs') IS NOT NULL)::text;")
        if installed == 'true':
            active = env.query('SELECT ((SELECT count(*) FROM e2e_rope.runs WHERE closed_at IS NULL) '
                               '+ (SELECT count(*) FROM e2e_rope.parallel_batch))::text;')
            if active != '0':
                raise IntegrationNotConfigured('存在活跃运行或批次，未更新 Data Rope')
        # One server statement/transaction; never route DDL through the AI SQL executor.
        sql = 'DO $install$ BEGIN EXECUTE ' + sql_literal(source[len('BEGIN;'):-len('COMMIT;')]) + '; END $install$;'
        client = env.connect()
        result = client.http.json('/api/rdb/dml/execute', {
            'dataSourceId': client.config.data_source_id, 'databaseName': client.config.database_name,
            'schemaName': client.config.schema_name, 'sql': sql,
            'pageNo': 1, 'pageSize': 100, 'single': True})
        if result.get('success') is not True or not result.get('data') or any(
                row.get('success') is not True for row in result['data']):
            write_json({'id': installation_id, 'status': 'FAILED'}, directory / 'installation.json')
            raise IntegrationError('Data Rope install', 'MIGRATION_FAILED')
        case_version = env.query('SELECT e2e_rope.case_data_policy_version()::text;')
        ready = env.query("SELECT (e2e_rope.triggers_ready() AND "
                          "to_regprocedure('e2e_rope.dry_run_setup(uuid,uuid,text)') IS NOT NULL)::text;")
        if case_version != '4' or ready != 'true':
            raise IntegrationError('Data Rope install', 'MIGRATION_NOT_VERIFIED')
        write_json({'id': installation_id, 'status': 'INSTALLED', 'case_data_policy_version': 4,
                    'source_sha256': hashlib.sha256(source.encode('utf-8')).hexdigest()},
                   directory / 'installation.json')
        print('Data Rope 触发器已更新，用例数据策略版本：4。记录：' + str(directory))
    finally:
        resources.check_lock('id', installation_id)
        resources.lock.unlink()


if __name__ == '__main__':
    install()
