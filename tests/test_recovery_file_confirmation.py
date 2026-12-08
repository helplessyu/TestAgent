"""File cleanup must also work after checkpoint recovery seals the run."""
import os
import unittest
from uuid import uuid4

from tools.direct_environment import DirectEnvironment


@unittest.skipUnless(os.environ.get('E2E_RECOVERY_FILES_INTEGRATION') == '1', 'opt-in PostgreSQL, no models')
class RecoveryFileConfirmationTests(unittest.TestCase):
    def test_quarantined_owner_can_confirm_attachment_and_media_cleanup(self):
        env = DirectEnvironment()
        owner = str(uuid4())
        sql = f"""DO $test$ BEGIN
            BEGIN
                INSERT INTO data_control.runs(id,closed_at,result)
                    VALUES('{owner}'::uuid,now(),'{{"status":"DIRTY"}}'::jsonb);
                PERFORM data_control.confirm_attachment_cleanup('{owner}'::uuid,NULL,'[]'::jsonb);
                PERFORM data_control.confirm_media_cleanup('{owner}'::uuid,NULL,'[]'::jsonb);
                RAISE EXCEPTION USING ERRCODE='ZTF01',MESSAGE='test rollback';
            EXCEPTION WHEN SQLSTATE 'ZTF01' THEN NULL;
            END;
        END $test$;"""
        client = env.connect()
        result = client.http.json('/api/rdb/dml/execute', {
            'dataSourceId': client.config.data_source_id, 'databaseName': client.config.database_name,
            'schemaName': client.config.schema_name, 'sql': sql, 'pageNo': 1, 'pageSize': 100, 'single': True})
        self.assertTrue(result.get('success') and result.get('data')
                        and all(row.get('success') is True for row in result['data']),
                        'Quarantined run file confirmations were rejected')
        self.assertEqual(env.query(f"SELECT count(*)::text FROM data_control.runs WHERE id='{owner}'::uuid;"), '0')
