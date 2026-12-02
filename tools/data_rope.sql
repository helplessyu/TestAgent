
BEGIN;
CREATE SCHEMA IF NOT EXISTS e2e_rope;

CREATE TABLE IF NOT EXISTS e2e_rope.installation (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    id uuid NOT NULL DEFAULT gen_random_uuid()
);
INSERT INTO e2e_rope.installation(singleton) VALUES(true) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS e2e_rope.parallel_batch (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    id uuid NOT NULL
);

CREATE OR REPLACE FUNCTION e2e_rope.case_data_policy_version() RETURNS integer
LANGUAGE sql IMMUTABLE AS $$ SELECT 4; $$;

CREATE OR REPLACE FUNCTION e2e_rope.parallel_identity() RETURNS jsonb
LANGUAGE sql STABLE SET search_path = pg_catalog, e2e_rope AS $$
    SELECT jsonb_build_object('protocol', 2, 'installation', i.id,
           'postmaster', extract(epoch FROM pg_postmaster_start_time())::text,
           'database_oid', (SELECT oid::text FROM pg_database WHERE datname=current_database()))
    FROM e2e_rope.installation i;
$$;

-- 保存运行标识、起止时间和清理结果。
CREATE TABLE IF NOT EXISTS e2e_rope.runs (
    id uuid PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT now(),
    closed_at timestamptz,
    result jsonb
);

CREATE TABLE IF NOT EXISTS e2e_rope.resources (
    run_id uuid NOT NULL REFERENCES e2e_rope.runs(id) ON DELETE CASCADE,
    table_name text NOT NULL,
    row_id bigint NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    PRIMARY KEY (run_id, table_name, row_id)
);

DO $$ BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE closed_at IS NULL)
       OR EXISTS (SELECT 1 FROM e2e_rope.parallel_batch) THEN
        RAISE EXCEPTION 'ROPE_ALREADY_ACTIVE: cannot change instrumentation';
    END IF;
END $$;

-- 增加当前用例和创建者标识和运行 ID。
ALTER TABLE e2e_rope.runs ADD COLUMN IF NOT EXISTS active_case_id uuid;
ALTER TABLE e2e_rope.runs ADD COLUMN IF NOT EXISTS tagged boolean NOT NULL DEFAULT false;
DROP INDEX IF EXISTS e2e_rope.one_active_run;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_exclusive_run ON e2e_rope.runs ((closed_at IS NULL))
    WHERE closed_at IS NULL AND NOT tagged;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_creator ON e2e_rope.runs (active_case_id)
    WHERE closed_at IS NULL AND active_case_id IS NOT NULL;
ALTER TABLE e2e_rope.resources ADD COLUMN IF NOT EXISTS creator_run_id uuid;
ALTER TABLE e2e_rope.resources ADD COLUMN IF NOT EXISTS retired boolean NOT NULL DEFAULT false;
UPDATE e2e_rope.resources SET creator_run_id=run_id WHERE creator_run_id IS NULL;
ALTER TABLE e2e_rope.resources ALTER COLUMN creator_run_id SET NOT NULL;

CREATE TABLE IF NOT EXISTS e2e_rope.case_results (
    run_id uuid NOT NULL REFERENCES e2e_rope.runs(id) ON DELETE CASCADE,
    creator_run_id uuid NOT NULL,
    result jsonb NOT NULL,
    PRIMARY KEY (run_id, creator_run_id)
);

-- 新增和修改的业务关联必须属于当前用例。
CREATE OR REPLACE FUNCTION e2e_rope.check_parents(
    source_table oid, source_name text, item jsonb, owner uuid, creator uuid) RETURNS void
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE parent record; parent_id bigint;
BEGIN
    FOR parent IN
        SELECT child.attname AS column_name, target.relname AS table_name,
               referenced.attname AS key_name, array_length(fk.conkey,1) AS key_count,
               target_ns.nspname AS schema_name
        FROM pg_constraint fk JOIN pg_class target ON target.oid=fk.confrelid
        JOIN pg_namespace target_ns ON target_ns.oid=target.relnamespace
        JOIN pg_attribute child ON child.attrelid=fk.conrelid AND child.attnum=fk.conkey[1]
        JOIN pg_attribute referenced ON referenced.attrelid=fk.confrelid AND referenced.attnum=fk.confkey[1]
        WHERE fk.contype='f' AND fk.conrelid=source_table
        UNION ALL
        SELECT a.attname, 'user_account', 'id', 1, 'public'
        FROM pg_attribute a
        WHERE a.attrelid=source_table AND a.attnum>0 AND NOT a.attisdropped
        AND a.attname IN ('created_by_id','updated_by_id','deleted_by_id')
        AND a.atttypid='bigint'::regtype
        AND NOT EXISTS (SELECT 1 FROM pg_constraint f WHERE f.contype='f'
                        AND f.conrelid=source_table AND a.attnum=ANY(f.conkey))
    LOOP
        IF parent.schema_name<>'public' OR parent.key_count<>1 OR parent.key_name<>'id' THEN
            RAISE EXCEPTION 'ROPE_UNSUPPORTED_PARENT: %.%', source_name,parent.column_name;
        END IF;
        parent_id := (item->>parent.column_name)::bigint;
        -- Registration fills the new user's own ID after creating it with a zero creator.
        IF source_name='user_account' AND parent.column_name='created_by_id' AND parent_id=0 THEN CONTINUE; END IF;
        -- A newly inserted row may refer to itself.
        IF parent.table_name=source_name AND parent_id=(item->>'id')::bigint THEN CONTINUE; END IF;
        IF parent_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM e2e_rope.resources r WHERE r.run_id=owner AND r.creator_run_id=creator
            AND r.table_name=parent.table_name AND r.row_id=parent_id AND NOT r.retired
        ) THEN RAISE EXCEPTION 'ROPE_FOREIGN_PARENT: %.%', source_name,parent.column_name; END IF;
    END LOOP;
    IF source_name='user_prefs' AND NOT EXISTS (
        SELECT 1 FROM e2e_rope.resources r WHERE r.run_id=owner AND r.creator_run_id=creator
        AND r.table_name='user_account' AND r.row_id=(item->>'id')::bigint AND NOT r.retired
    ) THEN RAISE EXCEPTION 'ROPE_FOREIGN_PARENT: user_prefs.id'; END IF;
END $$;

-- 数据库触发器统一登记后台和页面产生的新增记录。
CREATE OR REPLACE FUNCTION e2e_rope.write_owner() RETURNS TABLE(owner uuid, creator uuid)
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    run_tag text := nullif(current_setting('e2e_rope.write_run', true), '');
    creator_tag text := nullif(current_setting('e2e_rope.write_creator', true), '');
BEGIN
    IF run_tag IS NOT NULL OR creator_tag IS NOT NULL THEN
        RETURN QUERY SELECT r.id, coalesce(r.active_case_id,r.id)
        FROM e2e_rope.runs r WHERE r.id=run_tag::uuid AND r.closed_at IS NULL
        AND coalesce(r.active_case_id,r.id)=creator_tag::uuid;
        IF NOT FOUND THEN RAISE EXCEPTION 'ROPE_CREATOR_NOT_ACTIVE'; END IF;
    ELSE
        IF EXISTS (SELECT 1 FROM e2e_rope.runs r WHERE r.closed_at IS NULL AND r.tagged) THEN
            RAISE EXCEPTION 'ROPE_WRITE_OWNER_REQUIRED';
        END IF;
        RETURN QUERY SELECT r.id, r.active_case_id
        FROM e2e_rope.runs r WHERE r.closed_at IS NULL;
    END IF;
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.track_row() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    owner uuid;
    creator uuid;
    cleaning text;
    metadata jsonb := '{}'::jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF TG_OP = 'INSERT' THEN
        SELECT w.owner, coalesce(w.creator,w.owner) INTO owner, creator FROM e2e_rope.write_owner() w;
        IF owner IS NOT NULL THEN
            PERFORM e2e_rope.check_parents(TG_RELID,TG_TABLE_NAME,to_jsonb(NEW),owner,creator);
            IF TG_TABLE_NAME = 'attachment' THEN
                metadata := jsonb_build_object('dirname', NEW.dirname, 'filename', NEW.filename);
            END IF;
            INSERT INTO e2e_rope.resources(run_id, creator_run_id, table_name, row_id, details)
            VALUES (owner, creator, TG_TABLE_NAME, NEW.id, metadata)
            ON CONFLICT (run_id, table_name, row_id) DO UPDATE
            SET creator_run_id=excluded.creator_run_id, details=excluded.details, retired=false;
        END IF;
        RETURN NEW;
    END IF;
    cleaning := current_setting('e2e_rope.cleaning_run', true);
    IF coalesce(cleaning, '') <> '' THEN
        owner := cleaning::uuid;
        creator := nullif(current_setting('e2e_rope.cleaning_creator', true), '')::uuid;
    ELSE
        SELECT w.owner, w.creator INTO owner, creator FROM e2e_rope.write_owner() w;
        IF owner IS NOT NULL AND TG_OP = 'UPDATE' THEN
            IF EXISTS (SELECT 1
                FROM e2e_rope.runs r JOIN e2e_rope.resources item ON item.run_id=r.id
                WHERE r.closed_at IS NULL AND NOT item.retired
                AND item.table_name=TG_TABLE_NAME AND item.row_id=OLD.id
                AND (item.run_id IS DISTINCT FROM owner OR item.creator_run_id IS DISTINCT FROM creator
                     OR NEW.id IS DISTINCT FROM OLD.id)
            ) THEN
                RAISE EXCEPTION 'ROPE_OTHER_OWNER_ROW: cannot update %.%', TG_TABLE_NAME, OLD.id;
            END IF;
            IF NEW.id IS NOT DISTINCT FROM OLD.id AND EXISTS (
                SELECT 1 FROM e2e_rope.resources r WHERE r.run_id=owner
                AND r.creator_run_id=coalesce(creator,owner) AND r.table_name=TG_TABLE_NAME
                AND r.row_id=OLD.id AND NOT r.retired
            ) THEN
                PERFORM e2e_rope.check_parents(TG_RELID,TG_TABLE_NAME,to_jsonb(NEW),owner,coalesce(creator,owner));
                RETURN NEW;
            END IF;
            -- Login bookkeeping may update a stable actor; identity changes may not.
            IF TG_TABLE_NAME='user_account' AND NEW.id IS NOT DISTINCT FROM OLD.id THEN
                IF (to_jsonb(NEW) - ARRAY['last_login','updated_at','updated_by_id']) IS NOT DISTINCT FROM
                   (to_jsonb(OLD) - ARRAY['last_login','updated_at','updated_by_id']) THEN RETURN NEW; END IF;
                RAISE EXCEPTION 'ROPE_ACTOR_PROTECTED: existing user %.% is not a target', TG_TABLE_NAME, OLD.id;
            END IF;
            RAISE EXCEPTION 'ROPE_UNOWNED_ROW: cannot update %.%', TG_TABLE_NAME, OLD.id;
        END IF;
    END IF;
    IF owner IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM e2e_rope.resources
        WHERE run_id = owner AND table_name = TG_TABLE_NAME AND row_id = OLD.id
          AND NOT retired AND (creator IS NULL OR creator_run_id = creator)
    ) THEN
        RAISE EXCEPTION 'ROPE_UNOWNED_ROW: cleanup would change %.%', TG_TABLE_NAME, OLD.id;
    END IF;
    IF TG_OP = 'DELETE' THEN
        IF TG_WHEN = 'AFTER' THEN
            UPDATE e2e_rope.resources SET retired=true
            WHERE run_id=owner AND table_name=TG_TABLE_NAME AND row_id=OLD.id;
        END IF;
        RETURN OLD;
    END IF;
    RETURN NEW;
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.guard_singleton_write() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'ROPE_GLOBAL_WRITE_UNSUPPORTED: cannot write % during a test', TG_TABLE_NAME;
    END IF;
    RETURN NULL;
END $$;

CREATE OR REPLACE TRIGGER e2e_rope_singleton_guard BEFORE INSERT OR UPDATE OR DELETE ON public.core
FOR EACH STATEMENT EXECUTE FUNCTION e2e_rope.guard_singleton_write();

DO $$
DECLARE t record;
BEGIN
    FOR t IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='r'
        AND c.relname NOT IN ('core','migration','migration_lock')
    LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid=format('public.%I',t.relname)::regclass
                       AND attname='id' AND atttypid='bigint'::regtype AND NOT attisdropped) THEN
            RAISE EXCEPTION 'ROPE_UNSUPPORTED_PRIMARY_KEY: %', t.relname;
        END IF;
        EXECUTE format('CREATE OR REPLACE TRIGGER e2e_rope_capture AFTER INSERT OR DELETE ON public.%I
                        FOR EACH ROW EXECUTE FUNCTION e2e_rope.track_row()', t.relname);
        EXECUTE format('CREATE OR REPLACE TRIGGER e2e_rope_cleanup_guard BEFORE UPDATE OR DELETE ON public.%I
                        FOR EACH ROW EXECUTE FUNCTION e2e_rope.track_row()', t.relname);
    END LOOP;
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.triggers_ready() RETURNS boolean
LANGUAGE sql STABLE SET search_path = pg_catalog, e2e_rope AS $$
    SELECT NOT EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='r'
        AND c.relname NOT IN ('core','migration','migration_lock')
        AND (NOT EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid
            AND t.tgname='e2e_rope_capture' AND t.tgenabled='O' AND t.tgtype=13
            AND t.tgfoid='e2e_rope.track_row()'::regprocedure)
        OR NOT EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid
            AND t.tgname='e2e_rope_cleanup_guard' AND t.tgenabled='O' AND t.tgtype=27
            AND t.tgfoid='e2e_rope.track_row()'::regprocedure)))
    AND EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid='public.core'::regclass
        AND t.tgname='e2e_rope_singleton_guard' AND t.tgenabled='O' AND t.tgtype=30
        AND t.tgfoid='e2e_rope.guard_singleton_write()'::regprocedure);
$$;

DROP FUNCTION IF EXISTS e2e_rope.register_row(text,jsonb);
DROP FUNCTION IF EXISTS e2e_rope.begin_browser_write(uuid,uuid);

-- 默认运行仍独占。带身份的运行之间可以并存。
CREATE OR REPLACE FUNCTION e2e_rope.start_parallel_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM e2e_rope.parallel_batch WHERE id=p_batch) THEN RETURN p_batch; END IF;
    IF EXISTS (SELECT 1 FROM e2e_rope.parallel_batch)
       OR EXISTS (SELECT 1 FROM e2e_rope.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'ROPE_ALREADY_ACTIVE';
    END IF;
    INSERT INTO e2e_rope.parallel_batch(id) VALUES(p_batch);
    RETURN p_batch;
END $$;

-- Seal a failed owner without claiming its residual rows/files were cleaned.
CREATE OR REPLACE FUNCTION e2e_rope.quarantine_run(p_run uuid, p_reason text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM e2e_rope.runs WHERE id=p_run FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'ROPE_RUN_NOT_FOUND'; END IF;
    IF saved IS NOT NULL THEN RETURN saved; END IF;
    saved := jsonb_build_object('run_id',p_run,'status','DIRTY','reason',p_reason,
        'retained_resources',(SELECT count(*) FROM e2e_rope.resources WHERE run_id=p_run AND NOT retired));
    UPDATE e2e_rope.runs SET closed_at=clock_timestamp(),active_case_id=NULL,result=saved WHERE id=p_run;
    RETURN saved;
END $$;

-- Called only after the batch executor has finished; seal any crashed worker owners.
CREATE OR REPLACE FUNCTION e2e_rope.finish_dirty_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE item record;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF NOT EXISTS (SELECT 1 FROM e2e_rope.parallel_batch WHERE id=p_batch) THEN
        RAISE EXCEPTION 'ROPE_BATCH_MISMATCH';
    END IF;
    FOR item IN SELECT id FROM e2e_rope.runs WHERE closed_at IS NULL LOOP
        PERFORM e2e_rope.quarantine_run(item.id,'Worker exited without confirmed cleanup');
    END LOOP;
    DELETE FROM e2e_rope.parallel_batch WHERE id=p_batch;
    RETURN p_batch;
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.finish_parallel_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'ROPE_ALREADY_ACTIVE';
    END IF;
    DELETE FROM e2e_rope.parallel_batch WHERE id=p_batch;
    IF NOT FOUND THEN RAISE EXCEPTION 'ROPE_BATCH_MISMATCH'; END IF;
    RETURN p_batch;
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.begin_run(p_run uuid, p_tagged boolean, p_batch uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF (p_batch IS NULL AND EXISTS (SELECT 1 FROM e2e_rope.parallel_batch))
       OR (p_batch IS NOT NULL AND (NOT p_tagged OR NOT EXISTS
           (SELECT 1 FROM e2e_rope.parallel_batch WHERE id=p_batch))) THEN
        RAISE EXCEPTION 'ROPE_BATCH_MISMATCH';
    END IF;
    IF EXISTS (SELECT 1 FROM e2e_rope.runs r WHERE r.closed_at IS NULL AND r.id<>p_run
               AND (NOT p_tagged OR NOT r.tagged)) THEN RAISE EXCEPTION 'ROPE_ALREADY_ACTIVE'; END IF;
    IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE id=p_run AND closed_at IS NOT NULL) THEN
        RAISE EXCEPTION 'ROPE_RUN_ALREADY_CLOSED';
    END IF;
    IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE id=p_run AND tagged<>p_tagged) THEN
        RAISE EXCEPTION 'ROPE_MODE_MISMATCH';
    END IF;
    IF NOT e2e_rope.triggers_ready() THEN
        RAISE EXCEPTION 'ROPE_TABLE_NOT_INSTRUMENTED';
    END IF;
    INSERT INTO e2e_rope.runs(id, tagged) VALUES(p_run, p_tagged) ON CONFLICT DO NOTHING;
    RETURN jsonb_build_object('run_id', p_run, 'status', 'ACTIVE', 'tagged', p_tagged);
END $$;

CREATE OR REPLACE FUNCTION e2e_rope.begin_run(p_run uuid, p_tagged boolean) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, e2e_rope AS $$
    SELECT e2e_rope.begin_run(p_run, p_tagged, NULL::uuid);
$$;

CREATE OR REPLACE FUNCTION e2e_rope.start_run(p_run uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, e2e_rope AS $$
    SELECT e2e_rope.begin_run(p_run, false);
$$;

CREATE OR REPLACE FUNCTION e2e_rope.start_tagged_run(p_run uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, e2e_rope AS $$
    SELECT e2e_rope.begin_run(p_run, true);
$$;

CREATE OR REPLACE FUNCTION e2e_rope.start_tagged_run(p_run uuid, p_batch uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, e2e_rope AS $$
    SELECT e2e_rope.begin_run(p_run, true, p_batch);
$$;

-- 在活跃运行中登记当前用例。已有其他活跃用例时拒绝切换。
CREATE OR REPLACE FUNCTION e2e_rope.enter_case(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    UPDATE e2e_rope.runs SET active_case_id=p_creator
    WHERE id=p_run AND closed_at IS NULL AND p_creator<>p_run
      AND (active_case_id IS NULL OR active_case_id=p_creator)
      AND NOT EXISTS (SELECT 1 FROM e2e_rope.case_results WHERE run_id=p_run AND creator_run_id=p_creator);
    IF NOT FOUND THEN RAISE EXCEPTION 'ROPE_CASE_CONFLICT'; END IF;
    RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,'status','ACTIVE');
END $$;

-- 核对身份并在同一事务内执行调用方冻结的 SQL。
CREATE OR REPLACE FUNCTION e2e_rope.apply_setup(p_run uuid, p_creator uuid, p_sql text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $$
DECLARE
    previous_run text := coalesce(current_setting('e2e_rope.write_run', true), '');
    previous_creator text := coalesce(current_setting('e2e_rope.write_creator', true), '');
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF NOT EXISTS (SELECT 1 FROM e2e_rope.runs WHERE id=p_run AND closed_at IS NULL
                   AND coalesce(active_case_id,id)=p_creator) THEN
        RAISE EXCEPTION 'ROPE_CREATOR_NOT_ACTIVE';
    END IF;
    PERFORM set_config('e2e_rope.write_run', p_run::text, true);
    PERFORM set_config('e2e_rope.write_creator', p_creator::text, true);
    EXECUTE p_sql;
    PERFORM set_config('e2e_rope.write_run', previous_run, true);
    PERFORM set_config('e2e_rope.write_creator', previous_creator, true);
    RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,'executed',true,'method','data_rope');
END $$;

-- 所有候选写入在异常子事务中回滚；序列和外部副作用不在此保证内。
CREATE OR REPLACE FUNCTION e2e_rope.dry_run_setup(p_run uuid, p_creator uuid, p_sql text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    before_rows bigint;
    added_rows bigint;
    completed boolean := false;
    state text; relation_name text; column_name text; constraint_name text;
BEGIN
    -- Prevent cleanup from changing the baseline; shared writers still follow case lifecycle ordering.
    PERFORM pg_advisory_xact_lock_shared(514326901);
    SELECT count(*) INTO before_rows FROM e2e_rope.resources
        WHERE run_id=p_run AND creator_run_id=p_creator AND NOT retired;
    BEGIN
        PERFORM e2e_rope.apply_setup(p_run,p_creator,p_sql);
        SET CONSTRAINTS ALL IMMEDIATE;
        SELECT count(*)-before_rows INTO added_rows FROM e2e_rope.resources
            WHERE run_id=p_run AND creator_run_id=p_creator AND NOT retired;
        completed := true;
        RAISE EXCEPTION USING ERRCODE='ZDR01', MESSAGE='ROPE_PREFLIGHT_ROLLBACK';
    EXCEPTION
        WHEN SQLSTATE 'ZDR01' THEN
            IF NOT completed THEN RAISE; END IF;
            RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,
                'ok',true,'rolled_back',true,'registered_rows',added_rows);
        WHEN OTHERS THEN
            GET STACKED DIAGNOSTICS state=RETURNED_SQLSTATE, relation_name=TABLE_NAME,
                column_name=COLUMN_NAME, constraint_name=CONSTRAINT_NAME;
            RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,
                'ok',false,'rolled_back',true,'sqlstate',state,
                'table',relation_name,'column',column_name,'constraint',constraint_name);
    END;
END $$;

-- Python 已确认浏览器停止并清理映射存储中的目录后，登记文件回收结果。
CREATE OR REPLACE FUNCTION e2e_rope.confirm_attachment_cleanup(p_run uuid, p_creator uuid, p_dirs jsonb)
RETURNS uuid LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF NOT EXISTS (SELECT 1 FROM e2e_rope.runs WHERE id=p_run AND closed_at IS NULL)
       OR jsonb_typeof(p_dirs) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'ROPE_FILE_CLEANUP_OWNER_INVALID';
    END IF;
    IF EXISTS (SELECT 1 FROM public.attachment a
        WHERE a.dirname IN (SELECT jsonb_array_elements_text(p_dirs))
        AND NOT EXISTS (SELECT 1 FROM e2e_rope.resources r
            WHERE r.run_id=p_run AND r.table_name='attachment' AND r.row_id=a.id
            AND (p_creator IS NULL OR r.creator_run_id=p_creator))) THEN
        RAISE EXCEPTION 'ROPE_FILE_DIRECTORY_SHARED';
    END IF;
    UPDATE e2e_rope.resources SET details=details || '{"files_cleaned":true}'::jsonb
    WHERE run_id=p_run AND table_name='attachment'
      AND (p_creator IS NULL OR creator_run_id=p_creator)
      AND details->>'dirname' IN (SELECT jsonb_array_elements_text(p_dirs));
    RETURN p_run;
END $$;

-- 清理指定创建者登记的业务行。p_creator 为 NULL 时清理整次运行。
CREATE OR REPLACE FUNCTION e2e_rope.cleanup_resources(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    t record;
    registered bigint;
    present bigint := 0;
    remaining bigint := 0;
    n bigint;
    table_counts jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    -- 发现附件登记时在删除前报错，因为此函数无法清理附件文件。
    IF EXISTS (SELECT 1 FROM e2e_rope.resources WHERE run_id=p_run AND table_name='attachment'
               AND (p_creator IS NULL OR creator_run_id=p_creator)
               AND NOT coalesce((details->>'files_cleaned')::boolean,false)) THEN
        RAISE EXCEPTION 'ROPE_FILE_CLEANUP_UNSUPPORTED: attachment paths retained in resources';
    END IF;
    -- 统计登记总数、各表登记数及清理开始时仍存在的登记行数。
    SELECT count(*) INTO registered FROM e2e_rope.resources WHERE run_id=p_run
    AND (p_creator IS NULL OR creator_run_id=p_creator);
    SELECT coalesce(jsonb_object_agg(table_name, total), '{}'::jsonb) INTO table_counts FROM (
        SELECT table_name, count(*) AS total FROM e2e_rope.resources WHERE run_id=p_run
        AND (p_creator IS NULL OR creator_run_id=p_creator) GROUP BY table_name
    ) counts;
    FOR t IN SELECT DISTINCT table_name FROM e2e_rope.resources WHERE run_id=p_run
             AND (p_creator IS NULL OR creator_run_id=p_creator) LOOP
        EXECUTE format('SELECT count(*) FROM public.%I t JOIN e2e_rope.resources r
                        ON r.row_id=t.id WHERE r.run_id=$1 AND r.table_name=$2 AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            INTO n USING p_run, t.table_name, p_creator;
        present := present + n;
    END LOOP;
    PERFORM set_config('e2e_rope.cleaning_run', p_run::text, true);
    PERFORM set_config('e2e_rope.cleaning_creator', coalesce(p_creator::text,''), true);
    -- 按真实外键依赖先子后父；只覆盖已登记资源。
    FOR t IN
        WITH RECURSIVE depth(relid, level, trail) AS (
            SELECT c.oid, 0, ARRAY[c.oid] FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
            WHERE n.nspname='public' AND c.relkind='r'
            UNION ALL
            SELECT fk.conrelid, d.level+1, d.trail || fk.conrelid
            FROM depth d JOIN pg_constraint fk ON fk.confrelid=d.relid AND fk.contype='f'
            WHERE NOT fk.conrelid=ANY(d.trail)
        )
        SELECT r.table_name, max(d.level) AS level FROM e2e_rope.resources r
        JOIN pg_class c ON c.oid=format('public.%I',r.table_name)::regclass
        JOIN depth d ON d.relid=c.oid WHERE r.run_id=p_run
        AND (p_creator IS NULL OR r.creator_run_id=p_creator)
        GROUP BY r.table_name ORDER BY max(d.level) DESC, r.table_name
    LOOP
        -- 按运行 ID、表名和行 ID 删除。指定创建者时同时按创建者过滤。
        EXECUTE format('DELETE FROM public.%I t USING e2e_rope.resources r
                         WHERE r.run_id=$1 AND r.table_name=$2 AND t.id=r.row_id AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            USING p_run, t.table_name, p_creator;
    END LOOP;
    FOR t IN SELECT DISTINCT table_name FROM e2e_rope.resources WHERE run_id=p_run
             AND (p_creator IS NULL OR creator_run_id=p_creator) LOOP
        EXECUTE format('SELECT count(*) FROM public.%I t JOIN e2e_rope.resources r
                        ON r.row_id=t.id WHERE r.run_id=$1 AND r.table_name=$2 AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            INTO n USING p_run, t.table_name, p_creator;
        remaining := remaining + n;
    END LOOP;
    IF remaining <> 0 THEN RAISE EXCEPTION 'ROPE_RESIDUE'; END IF;
    UPDATE e2e_rope.resources SET retired=true WHERE run_id=p_run
        AND (p_creator IS NULL OR creator_run_id=p_creator);
    PERFORM set_config('e2e_rope.cleaning_run', '', true);
    PERFORM set_config('e2e_rope.cleaning_creator', '', true);
    -- deleted 取清理前存在的登记行数，already_absent 取清理前已不存在的登记行数。
    RETURN jsonb_build_object('run_id', p_run, 'status', 'CLEAN', 'registered', registered,
        'deleted', present, 'already_absent', registered-present, 'remaining', remaining,
        'verification_scope','registered_rows_only','tables', table_counts);
END $$;

-- 用例级清理结果按父运行保存，供浏览器收尾或响应丢失后的重试复用。
CREATE OR REPLACE FUNCTION e2e_rope.finish_case(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM e2e_rope.case_results WHERE run_id=p_run AND creator_run_id=p_creator;
    IF FOUND THEN RETURN saved; END IF;
    IF NOT EXISTS (SELECT 1 FROM e2e_rope.runs WHERE id=p_run AND closed_at IS NULL
                   AND tagged AND active_case_id=p_creator) THEN
        RAISE EXCEPTION 'ROPE_CREATOR_NOT_ACTIVE';
    END IF;
    saved := e2e_rope.cleanup_resources(p_run,p_creator) || jsonb_build_object('creator_run_id',p_creator);
    INSERT INTO e2e_rope.case_results(run_id,creator_run_id,result) VALUES(p_run,p_creator,saved);
    UPDATE e2e_rope.runs SET active_case_id=NULL WHERE id=p_run;
    RETURN saved;
END $$;

-- 清理指定创建者的登记范围。若该创建者是当前用例，清理成功后清除用例标识。
CREATE OR REPLACE FUNCTION e2e_rope.cleanup_creator(p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    owner uuid;
    creator uuid;
    summary jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    BEGIN
        SELECT id, active_case_id INTO STRICT owner, creator FROM e2e_rope.runs WHERE closed_at IS NULL
        AND NOT tagged;
    EXCEPTION WHEN no_data_found OR too_many_rows THEN
        RAISE EXCEPTION 'ROPE_CREATOR_NOT_ACTIVE';
    END;
    IF p_creator IS NULL OR (creator IS NOT NULL AND creator<>p_creator) THEN
        RAISE EXCEPTION 'ROPE_CREATOR_NOT_ACTIVE';
    END IF;
    summary := e2e_rope.cleanup_resources(owner,p_creator);
    UPDATE e2e_rope.runs SET active_case_id=NULL WHERE id=owner AND active_case_id=p_creator;
    RETURN summary || jsonb_build_object('creator_run_id',p_creator);
END $$;

-- 清理整次运行并保存结果。重复调用时直接返回已保存的结果。
CREATE OR REPLACE FUNCTION e2e_rope.finish_run(p_run uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, e2e_rope AS $$
DECLARE
    saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM e2e_rope.runs WHERE id=p_run FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'ROPE_RUN_NOT_FOUND'; END IF;
    IF saved IS NOT NULL THEN RETURN saved; END IF;
    saved := e2e_rope.cleanup_resources(p_run,NULL);
    UPDATE e2e_rope.runs SET closed_at=clock_timestamp(), result=saved, active_case_id=NULL WHERE id=p_run;
    RETURN saved;
END $$;
COMMIT;
