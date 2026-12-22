-- Explicit 4gaBoards policy; loaded only when E2E_PLATFORM=4gaboards.
SELECT data_control.configure_platform('{"platform":"4gaboards","protected_tables":["core","migration","migration_lock"],
    "readonly_reference_tables":["core"],
    "actor_table":"user_account","actor_bookkeeping_columns":["last_login","updated_at","updated_by_id"],
    "file_table":"attachment","media":[{"table":"user_account","column":"avatar","kind":"avatar"},
    {"table":"project","column":"background_image","kind":"background"}]}'::jsonb);
-- Platform-specific registration convention; not an inferred database relation.
-- The backend inserts creator=0 and then assigns the newly registered user's ID.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema='public'
               AND table_name='user_account' AND column_name='created_by_id' AND udt_name='int8') THEN
        INSERT INTO data_control.relation_exceptions(schema_name,table_name,column_name,operation,sentinel,reason)
        VALUES ('public','user_account','created_by_id','INSERT','0',
                '4gaBoards registration assigns the new user ID after INSERT; zero is not a historical actor')
        ON CONFLICT (schema_name,table_name,column_name,operation,sentinel) DO UPDATE SET reason=excluded.reason;
    END IF;
END $$;

SELECT data_control.instrument_tables();
