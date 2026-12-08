
BEGIN;
-- Upgrade the previous management namespace in place, preserving its ledger.
DO $rename$ DECLARE item record; BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF to_regnamespace('e2e_rope') IS NOT NULL THEN
        IF to_regnamespace('data_control') IS NOT NULL THEN
            RAISE EXCEPTION 'DATA_CONTROL_NAMESPACE_CONFLICT';
        END IF;
        IF EXISTS (SELECT 1 FROM e2e_rope.runs WHERE closed_at IS NULL)
           OR EXISTS (SELECT 1 FROM e2e_rope.parallel_batch) THEN
            RAISE EXCEPTION 'DATA_CONTROL_ALREADY_ACTIVE: cannot rename instrumentation';
        END IF;
        ALTER SCHEMA e2e_rope RENAME TO data_control;
        FOR item IN
            SELECT t.tgname, t.tgrelid::regclass AS relation
            FROM pg_trigger t JOIN pg_proc p ON p.oid=t.tgfoid
            WHERE p.pronamespace='data_control'::regnamespace
              AND NOT t.tgisinternal
        LOOP
            EXECUTE format('DROP TRIGGER %I ON %s', item.tgname, item.relation);
        END LOOP;
    END IF;
END $rename$;
CREATE SCHEMA IF NOT EXISTS data_control;

CREATE TABLE IF NOT EXISTS data_control.installation (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    id uuid NOT NULL DEFAULT gen_random_uuid()
);
INSERT INTO data_control.installation(singleton) VALUES(true) ON CONFLICT DO NOTHING;

CREATE TABLE IF NOT EXISTS data_control.parallel_batch (
    singleton boolean PRIMARY KEY DEFAULT true CHECK (singleton),
    id uuid NOT NULL
);

CREATE OR REPLACE FUNCTION data_control.case_data_policy_version() RETURNS integer
LANGUAGE sql IMMUTABLE AS $$ SELECT 4; $$;

CREATE OR REPLACE FUNCTION data_control.parallel_identity() RETURNS jsonb
LANGUAGE sql STABLE SET search_path = pg_catalog, data_control AS $$
    SELECT jsonb_build_object('protocol', 2, 'installation', i.id,
           'postmaster', extract(epoch FROM pg_postmaster_start_time())::text,
           'database_oid', (SELECT oid::text FROM pg_database WHERE datname=current_database()))
    FROM data_control.installation i;
$$;

-- 保存运行标识、起止时间和清理结果。
CREATE TABLE IF NOT EXISTS data_control.runs (
    id uuid PRIMARY KEY,
    started_at timestamptz NOT NULL DEFAULT now(),
    closed_at timestamptz,
    result jsonb
);

CREATE TABLE IF NOT EXISTS data_control.resources (
    run_id uuid NOT NULL REFERENCES data_control.runs(id) ON DELETE CASCADE,
    table_name text NOT NULL,
    row_id bigint NOT NULL,
    details jsonb NOT NULL DEFAULT '{}'::jsonb,
    PRIMARY KEY (run_id, table_name, row_id)
);

DO $$ BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM data_control.runs WHERE closed_at IS NULL)
       OR EXISTS (SELECT 1 FROM data_control.parallel_batch) THEN
        RAISE EXCEPTION 'DATA_CONTROL_ALREADY_ACTIVE: cannot change instrumentation';
    END IF;
END $$;

-- 增加当前用例和创建者标识和运行 ID。
ALTER TABLE data_control.runs ADD COLUMN IF NOT EXISTS active_case_id uuid;
ALTER TABLE data_control.runs ADD COLUMN IF NOT EXISTS tagged boolean NOT NULL DEFAULT false;
DROP INDEX IF EXISTS data_control.one_active_run;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_exclusive_run ON data_control.runs ((closed_at IS NULL))
    WHERE closed_at IS NULL AND NOT tagged;
CREATE UNIQUE INDEX IF NOT EXISTS one_active_creator ON data_control.runs (active_case_id)
    WHERE closed_at IS NULL AND active_case_id IS NOT NULL;
ALTER TABLE data_control.resources ADD COLUMN IF NOT EXISTS creator_run_id uuid;
ALTER TABLE data_control.resources ADD COLUMN IF NOT EXISTS retired boolean NOT NULL DEFAULT false;
UPDATE data_control.resources SET creator_run_id=run_id WHERE creator_run_id IS NULL;
ALTER TABLE data_control.resources ALTER COLUMN creator_run_id SET NOT NULL;

CREATE TABLE IF NOT EXISTS data_control.media_files (
    run_id uuid NOT NULL REFERENCES data_control.runs(id) ON DELETE CASCADE,
    creator_run_id uuid NOT NULL,
    kind text NOT NULL CHECK (kind IN ('avatar','background')),
    dirname text NOT NULL CHECK (dirname ~ '^[A-Za-z0-9_-]+$'),
    cleaned boolean NOT NULL DEFAULT false,
    PRIMARY KEY (run_id,creator_run_id,kind,dirname)
);

CREATE TABLE IF NOT EXISTS data_control.case_results (
    run_id uuid NOT NULL REFERENCES data_control.runs(id) ON DELETE CASCADE,
    creator_run_id uuid NOT NULL,
    result jsonb NOT NULL,
    PRIMARY KEY (run_id, creator_run_id)
);

-- 新增和修改的业务关联必须属于当前用例。
CREATE OR REPLACE FUNCTION data_control.check_parents(
    source_table oid, source_name text, item jsonb, owner uuid, creator uuid) RETURNS void
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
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
            RAISE EXCEPTION 'DATA_CONTROL_UNSUPPORTED_PARENT: %.%', source_name,parent.column_name;
        END IF;
        parent_id := (item->>parent.column_name)::bigint;
        -- Registration fills the new user's own ID after creating it with a zero creator.
        IF source_name='user_account' AND parent.column_name='created_by_id' AND parent_id=0 THEN CONTINUE; END IF;
        -- A newly inserted row may refer to itself.
        IF parent.table_name=source_name AND parent_id=(item->>'id')::bigint THEN CONTINUE; END IF;
        IF parent_id IS NOT NULL AND NOT EXISTS (
            SELECT 1 FROM data_control.resources r WHERE r.run_id=owner AND r.creator_run_id=creator
            AND r.table_name=parent.table_name AND r.row_id=parent_id AND NOT r.retired
        ) THEN RAISE EXCEPTION 'DATA_CONTROL_FOREIGN_PARENT: %.%', source_name,parent.column_name; END IF;
    END LOOP;
    IF source_name='user_prefs' AND NOT EXISTS (
        SELECT 1 FROM data_control.resources r WHERE r.run_id=owner AND r.creator_run_id=creator
        AND r.table_name='user_account' AND r.row_id=(item->>'id')::bigint AND NOT r.retired
    ) THEN RAISE EXCEPTION 'DATA_CONTROL_FOREIGN_PARENT: user_prefs.id'; END IF;
END $$;

-- 数据库触发器统一登记后台和页面产生的新增记录。
CREATE OR REPLACE FUNCTION data_control.write_owner() RETURNS TABLE(owner uuid, creator uuid)
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    run_tag text := nullif(current_setting('data_control.write_run', true), '');
    creator_tag text := nullif(current_setting('data_control.write_creator', true), '');
BEGIN
    IF run_tag IS NOT NULL OR creator_tag IS NOT NULL THEN
        RETURN QUERY SELECT r.id, coalesce(r.active_case_id,r.id)
        FROM data_control.runs r WHERE r.id=run_tag::uuid AND r.closed_at IS NULL
        AND coalesce(r.active_case_id,r.id)=creator_tag::uuid;
        IF NOT FOUND THEN RAISE EXCEPTION 'DATA_CONTROL_CREATOR_NOT_ACTIVE'; END IF;
    ELSE
        IF EXISTS (SELECT 1 FROM data_control.runs r WHERE r.closed_at IS NULL AND r.tagged) THEN
            RAISE EXCEPTION 'DATA_CONTROL_WRITE_OWNER_REQUIRED';
        END IF;
        RETURN QUERY SELECT r.id, r.active_case_id
        FROM data_control.runs r WHERE r.closed_at IS NULL;
    END IF;
END $$;

CREATE OR REPLACE FUNCTION data_control.track_row() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    owner uuid;
    creator uuid;
    cleaning text;
    metadata jsonb := '{}'::jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF TG_OP = 'INSERT' THEN
        SELECT w.owner, coalesce(w.creator,w.owner) INTO owner, creator FROM data_control.write_owner() w;
        IF owner IS NOT NULL THEN
            PERFORM data_control.check_parents(TG_RELID,TG_TABLE_NAME,to_jsonb(NEW),owner,creator);
            IF TG_TABLE_NAME = 'attachment' THEN
                metadata := jsonb_build_object('dirname', NEW.dirname, 'filename', NEW.filename);
            END IF;
            INSERT INTO data_control.resources(run_id, creator_run_id, table_name, row_id, details)
            VALUES (owner, creator, TG_TABLE_NAME, NEW.id, metadata)
            ON CONFLICT (run_id, table_name, row_id) DO UPDATE
            SET creator_run_id=excluded.creator_run_id, details=excluded.details, retired=false;
        END IF;
        RETURN NEW;
    END IF;
    cleaning := current_setting('data_control.cleaning_run', true);
    IF coalesce(cleaning, '') <> '' THEN
        owner := cleaning::uuid;
        creator := nullif(current_setting('data_control.cleaning_creator', true), '')::uuid;
    ELSE
        SELECT w.owner, w.creator INTO owner, creator FROM data_control.write_owner() w;
        IF owner IS NOT NULL AND TG_OP = 'UPDATE' THEN
            IF EXISTS (SELECT 1
                FROM data_control.runs r JOIN data_control.resources item ON item.run_id=r.id
                WHERE r.closed_at IS NULL AND NOT item.retired
                AND item.table_name=TG_TABLE_NAME AND item.row_id=OLD.id
                AND (item.run_id IS DISTINCT FROM owner OR item.creator_run_id IS DISTINCT FROM creator
                     OR NEW.id IS DISTINCT FROM OLD.id)
            ) THEN
                RAISE EXCEPTION 'DATA_CONTROL_OTHER_OWNER_ROW: cannot update %.%', TG_TABLE_NAME, OLD.id;
            END IF;
            IF NEW.id IS NOT DISTINCT FROM OLD.id AND EXISTS (
                SELECT 1 FROM data_control.resources r WHERE r.run_id=owner
                AND r.creator_run_id=coalesce(creator,owner) AND r.table_name=TG_TABLE_NAME
                AND r.row_id=OLD.id AND NOT r.retired
            ) THEN
                PERFORM data_control.check_parents(TG_RELID,TG_TABLE_NAME,to_jsonb(NEW),owner,coalesce(creator,owner));
                RETURN NEW;
            END IF;
            -- Login bookkeeping may update a stable actor; identity changes may not.
            IF TG_TABLE_NAME='user_account' AND NEW.id IS NOT DISTINCT FROM OLD.id THEN
                IF (to_jsonb(NEW) - ARRAY['last_login','updated_at','updated_by_id']) IS NOT DISTINCT FROM
                   (to_jsonb(OLD) - ARRAY['last_login','updated_at','updated_by_id']) THEN RETURN NEW; END IF;
                RAISE EXCEPTION 'DATA_CONTROL_ACTOR_PROTECTED: existing user %.% is not a target', TG_TABLE_NAME, OLD.id;
            END IF;
            RAISE EXCEPTION 'DATA_CONTROL_UNOWNED_ROW: cannot update %.%', TG_TABLE_NAME, OLD.id;
        END IF;
    END IF;
    IF owner IS NOT NULL AND NOT EXISTS (
        SELECT 1 FROM data_control.resources
        WHERE run_id = owner AND table_name = TG_TABLE_NAME AND row_id = OLD.id
          AND NOT retired AND (creator IS NULL OR creator_run_id = creator)
    ) THEN
        RAISE EXCEPTION 'DATA_CONTROL_UNOWNED_ROW: cleanup would change %.%', TG_TABLE_NAME, OLD.id;
    END IF;
    IF TG_OP = 'DELETE' THEN
        IF TG_WHEN = 'AFTER' THEN
            UPDATE data_control.resources SET retired=true
            WHERE run_id=owner AND table_name=TG_TABLE_NAME AND row_id=OLD.id;
        END IF;
        RETURN OLD;
    END IF;
    RETURN NEW;
END $$;

-- Keep all image directories, even when replaced, cleared or deleted by the UI.
CREATE OR REPLACE FUNCTION data_control.track_media() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    owned record; image jsonb; images jsonb[] := ARRAY[]::jsonb[];
    row_key bigint; field_name text; media_kind text; folder text;
    scope_owner uuid; scope_creator uuid;
BEGIN
    scope_owner := nullif(current_setting('data_control.cleaning_run',true),'')::uuid;
    scope_creator := nullif(current_setting('data_control.cleaning_creator',true),'')::uuid;
    IF scope_owner IS NULL THEN
        SELECT w.owner,coalesce(w.creator,w.owner) INTO scope_owner,scope_creator FROM data_control.write_owner() w;
    END IF;
    IF scope_owner IS NULL THEN RETURN NULL; END IF;
    row_key := CASE WHEN TG_OP='DELETE' THEN OLD.id ELSE NEW.id END;
    SELECT r.run_id,r.creator_run_id INTO owned FROM data_control.resources r
        JOIN data_control.runs active ON active.id=r.run_id AND active.closed_at IS NULL
        WHERE r.table_name=TG_TABLE_NAME AND r.row_id=row_key
        AND r.run_id=scope_owner AND (scope_creator IS NULL OR r.creator_run_id=scope_creator)
        AND (NOT r.retired OR TG_OP='DELETE');
    IF NOT FOUND THEN RETURN NULL; END IF;
    field_name := CASE WHEN TG_TABLE_NAME='user_account' THEN 'avatar' ELSE 'background_image' END;
    media_kind := CASE WHEN TG_TABLE_NAME='user_account' THEN 'avatar' ELSE 'background' END;
    IF TG_OP<>'INSERT' THEN images := array_append(images,to_jsonb(OLD)->field_name); END IF;
    IF TG_OP<>'DELETE' THEN images := array_append(images,to_jsonb(NEW)->field_name); END IF;
    FOREACH image IN ARRAY images LOOP
        IF image IS NULL OR image='null'::jsonb THEN CONTINUE; END IF;
        folder := image->>'dirname';
        IF jsonb_typeof(image)<>'object' OR folder IS NULL OR folder !~ '^[A-Za-z0-9_-]+$' THEN
            RAISE EXCEPTION 'DATA_CONTROL_MEDIA_PATH_INVALID';
        END IF;
        INSERT INTO data_control.media_files(run_id,creator_run_id,kind,dirname)
            VALUES(owned.run_id,owned.creator_run_id,media_kind,folder)
            ON CONFLICT(run_id,creator_run_id,kind,dirname) DO UPDATE
            SET cleaned=CASE WHEN TG_OP='DELETE' THEN media_files.cleaned ELSE false END;
    END LOOP;
    RETURN NULL;
END $$;

CREATE OR REPLACE TRIGGER data_control_media AFTER INSERT OR UPDATE OR DELETE ON public.user_account
FOR EACH ROW EXECUTE FUNCTION data_control.track_media();
CREATE OR REPLACE TRIGGER data_control_media AFTER INSERT OR UPDATE OR DELETE ON public.project
FOR EACH ROW EXECUTE FUNCTION data_control.track_media();

CREATE OR REPLACE FUNCTION data_control.media_cleanup_candidates(p_run uuid,p_creator uuid) RETURNS jsonb
LANGUAGE sql STABLE SET search_path = pg_catalog, data_control AS $$
    SELECT coalesce(jsonb_agg(jsonb_build_object('kind',f.kind,'dirname',f.dirname,'shared',
        EXISTS (SELECT 1 FROM data_control.media_files other WHERE other.kind=f.kind AND other.dirname=f.dirname
                AND (other.run_id<>f.run_id OR other.creator_run_id<>f.creator_run_id))
        OR EXISTS (SELECT 1 FROM public.user_account u WHERE f.kind='avatar' AND u.avatar->>'dirname'=f.dirname
                AND NOT EXISTS (SELECT 1 FROM data_control.resources r WHERE r.run_id=f.run_id
                    AND r.creator_run_id=f.creator_run_id AND r.table_name='user_account' AND r.row_id=u.id))
        OR EXISTS (SELECT 1 FROM public.project p WHERE f.kind='background' AND p.background_image->>'dirname'=f.dirname
                AND NOT EXISTS (SELECT 1 FROM data_control.resources r WHERE r.run_id=f.run_id
                    AND r.creator_run_id=f.creator_run_id AND r.table_name='project' AND r.row_id=p.id))
        )), '[]'::jsonb) FROM data_control.media_files f WHERE f.run_id=p_run
        AND (p_creator IS NULL OR f.creator_run_id=p_creator) AND NOT f.cleaned;
$$;

CREATE OR REPLACE FUNCTION data_control.confirm_media_cleanup(p_run uuid,p_creator uuid,p_dirs jsonb) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF NOT EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run
                   AND (closed_at IS NULL OR result->>'status'='DIRTY'))
       OR jsonb_typeof(p_dirs) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'DATA_CONTROL_MEDIA_CLEANUP_OWNER_INVALID';
    END IF;
    IF EXISTS (SELECT 1 FROM jsonb_array_elements(data_control.media_cleanup_candidates(p_run,p_creator)) c
        WHERE (c->>'shared')::boolean AND EXISTS (SELECT 1 FROM jsonb_array_elements(p_dirs) d
            WHERE d->>'kind'=c->>'kind' AND d->>'dirname'=c->>'dirname')) THEN
        RAISE EXCEPTION 'DATA_CONTROL_MEDIA_DIRECTORY_SHARED';
    END IF;
    IF EXISTS (SELECT 1 FROM jsonb_array_elements(p_dirs) d WHERE NOT EXISTS (
        SELECT 1 FROM data_control.media_files f WHERE f.run_id=p_run
        AND (p_creator IS NULL OR f.creator_run_id=p_creator)
        AND f.kind=d->>'kind' AND f.dirname=d->>'dirname')) THEN
        RAISE EXCEPTION 'DATA_CONTROL_MEDIA_CLEANUP_OWNER_INVALID';
    END IF;
    UPDATE data_control.media_files f SET cleaned=true WHERE f.run_id=p_run
        AND (p_creator IS NULL OR f.creator_run_id=p_creator)
        AND EXISTS (SELECT 1 FROM jsonb_array_elements(p_dirs) d
                    WHERE f.kind=d->>'kind' AND f.dirname=d->>'dirname');
    RETURN p_run;
END $$;

CREATE OR REPLACE FUNCTION data_control.guard_singleton_write() RETURNS trigger
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF EXISTS (SELECT 1 FROM data_control.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'DATA_CONTROL_GLOBAL_WRITE_UNSUPPORTED: cannot write % during a test', TG_TABLE_NAME;
    END IF;
    RETURN NULL;
END $$;

CREATE OR REPLACE TRIGGER data_control_singleton_guard BEFORE INSERT OR UPDATE OR DELETE ON public.core
FOR EACH STATEMENT EXECUTE FUNCTION data_control.guard_singleton_write();

DO $$
DECLARE t record;
BEGIN
    FOR t IN SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='r'
        AND c.relname NOT IN ('core','migration','migration_lock')
    LOOP
        IF NOT EXISTS (SELECT 1 FROM pg_attribute WHERE attrelid=format('public.%I',t.relname)::regclass
                       AND attname='id' AND atttypid='bigint'::regtype AND NOT attisdropped) THEN
            RAISE EXCEPTION 'DATA_CONTROL_UNSUPPORTED_PRIMARY_KEY: %', t.relname;
        END IF;
        EXECUTE format('CREATE OR REPLACE TRIGGER data_control_capture AFTER INSERT OR DELETE ON public.%I
                        FOR EACH ROW EXECUTE FUNCTION data_control.track_row()', t.relname);
        EXECUTE format('CREATE OR REPLACE TRIGGER data_control_cleanup_guard BEFORE UPDATE OR DELETE ON public.%I
                        FOR EACH ROW EXECUTE FUNCTION data_control.track_row()', t.relname);
    END LOOP;
END $$;

CREATE OR REPLACE FUNCTION data_control.triggers_ready() RETURNS boolean
LANGUAGE sql STABLE SET search_path = pg_catalog, data_control AS $$
    SELECT NOT EXISTS (
        SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
        WHERE n.nspname='public' AND c.relkind='r'
        AND c.relname NOT IN ('core','migration','migration_lock')
        AND (NOT EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid
            AND t.tgname='data_control_capture' AND t.tgenabled='O' AND t.tgtype=13
            AND t.tgfoid='data_control.track_row()'::regprocedure)
        OR NOT EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid=c.oid
            AND t.tgname='data_control_cleanup_guard' AND t.tgenabled='O' AND t.tgtype=27
            AND t.tgfoid='data_control.track_row()'::regprocedure)))
    AND EXISTS (SELECT 1 FROM pg_trigger t WHERE t.tgrelid='public.core'::regclass
        AND t.tgname='data_control_singleton_guard' AND t.tgenabled='O' AND t.tgtype=30
        AND t.tgfoid='data_control.guard_singleton_write()'::regprocedure)
    AND (SELECT count(*) FROM pg_trigger t WHERE t.tgrelid IN ('public.user_account'::regclass,'public.project'::regclass)
        AND t.tgname='data_control_media' AND t.tgenabled='O' AND t.tgtype=29
        AND t.tgfoid='data_control.track_media()'::regprocedure)=2;
$$;

DROP FUNCTION IF EXISTS data_control.register_row(text,jsonb);
DROP FUNCTION IF EXISTS data_control.begin_browser_write(uuid,uuid);

-- 默认运行仍独占。带身份的运行之间可以并存。
CREATE OR REPLACE FUNCTION data_control.start_parallel_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM data_control.parallel_batch WHERE id=p_batch) THEN RETURN p_batch; END IF;
    IF EXISTS (SELECT 1 FROM data_control.parallel_batch)
       OR EXISTS (SELECT 1 FROM data_control.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'DATA_CONTROL_ALREADY_ACTIVE';
    END IF;
    INSERT INTO data_control.parallel_batch(id) VALUES(p_batch);
    RETURN p_batch;
END $$;

-- Seal a failed owner without claiming its residual rows/files were cleaned.
CREATE OR REPLACE FUNCTION data_control.quarantine_run(p_run uuid, p_reason text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM data_control.runs WHERE id=p_run FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'DATA_CONTROL_RUN_NOT_FOUND'; END IF;
    IF saved IS NOT NULL THEN RETURN saved; END IF;
    saved := jsonb_build_object('run_id',p_run,'status','DIRTY','reason',p_reason,
        'retained_resources',(SELECT count(*) FROM data_control.resources WHERE run_id=p_run AND NOT retired));
    UPDATE data_control.runs SET closed_at=clock_timestamp(),active_case_id=NULL,result=saved WHERE id=p_run;
    RETURN saved;
END $$;

-- Called only after the batch executor has finished; seal any crashed worker owners.
CREATE OR REPLACE FUNCTION data_control.finish_dirty_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE item record;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF NOT EXISTS (SELECT 1 FROM data_control.parallel_batch WHERE id=p_batch) THEN
        RAISE EXCEPTION 'DATA_CONTROL_BATCH_MISMATCH';
    END IF;
    FOR item IN SELECT id FROM data_control.runs WHERE closed_at IS NULL LOOP
        PERFORM data_control.quarantine_run(item.id,'Worker exited without confirmed cleanup');
    END LOOP;
    DELETE FROM data_control.parallel_batch WHERE id=p_batch;
    RETURN p_batch;
END $$;

CREATE OR REPLACE FUNCTION data_control.finish_parallel_batch(p_batch uuid) RETURNS uuid
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF EXISTS (SELECT 1 FROM data_control.runs WHERE closed_at IS NULL) THEN
        RAISE EXCEPTION 'DATA_CONTROL_ALREADY_ACTIVE';
    END IF;
    DELETE FROM data_control.parallel_batch WHERE id=p_batch;
    IF NOT FOUND THEN RAISE EXCEPTION 'DATA_CONTROL_BATCH_MISMATCH'; END IF;
    RETURN p_batch;
END $$;

CREATE OR REPLACE FUNCTION data_control.begin_run(p_run uuid, p_tagged boolean, p_batch uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF (p_batch IS NULL AND EXISTS (SELECT 1 FROM data_control.parallel_batch))
       OR (p_batch IS NOT NULL AND (NOT p_tagged OR NOT EXISTS
           (SELECT 1 FROM data_control.parallel_batch WHERE id=p_batch))) THEN
        RAISE EXCEPTION 'DATA_CONTROL_BATCH_MISMATCH';
    END IF;
    IF EXISTS (SELECT 1 FROM data_control.runs r WHERE r.closed_at IS NULL AND r.id<>p_run
               AND (NOT p_tagged OR NOT r.tagged)) THEN RAISE EXCEPTION 'DATA_CONTROL_ALREADY_ACTIVE'; END IF;
    IF EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run AND closed_at IS NOT NULL) THEN
        RAISE EXCEPTION 'DATA_CONTROL_RUN_ALREADY_CLOSED';
    END IF;
    IF EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run AND tagged<>p_tagged) THEN
        RAISE EXCEPTION 'DATA_CONTROL_MODE_MISMATCH';
    END IF;
    IF NOT data_control.triggers_ready() THEN
        RAISE EXCEPTION 'DATA_CONTROL_TABLE_NOT_INSTRUMENTED';
    END IF;
    INSERT INTO data_control.runs(id, tagged) VALUES(p_run, p_tagged) ON CONFLICT DO NOTHING;
    RETURN jsonb_build_object('run_id', p_run, 'status', 'ACTIVE', 'tagged', p_tagged);
END $$;

CREATE OR REPLACE FUNCTION data_control.begin_run(p_run uuid, p_tagged boolean) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, data_control AS $$
    SELECT data_control.begin_run(p_run, p_tagged, NULL::uuid);
$$;

CREATE OR REPLACE FUNCTION data_control.start_run(p_run uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, data_control AS $$
    SELECT data_control.begin_run(p_run, false);
$$;

CREATE OR REPLACE FUNCTION data_control.start_tagged_run(p_run uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, data_control AS $$
    SELECT data_control.begin_run(p_run, true);
$$;

CREATE OR REPLACE FUNCTION data_control.start_tagged_run(p_run uuid, p_batch uuid) RETURNS jsonb
LANGUAGE sql SET search_path = pg_catalog, data_control AS $$
    SELECT data_control.begin_run(p_run, true, p_batch);
$$;

-- 在活跃运行中登记当前用例。已有其他活跃用例时拒绝切换。
CREATE OR REPLACE FUNCTION data_control.enter_case(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    UPDATE data_control.runs SET active_case_id=p_creator
    WHERE id=p_run AND closed_at IS NULL AND p_creator<>p_run
      AND (active_case_id IS NULL OR active_case_id=p_creator)
      AND NOT EXISTS (SELECT 1 FROM data_control.case_results WHERE run_id=p_run AND creator_run_id=p_creator);
    IF NOT FOUND THEN RAISE EXCEPTION 'DATA_CONTROL_CASE_CONFLICT'; END IF;
    RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,'status','ACTIVE');
END $$;

-- 核对身份并在同一事务内执行调用方冻结的 SQL。
CREATE OR REPLACE FUNCTION data_control.apply_setup(p_run uuid, p_creator uuid, p_sql text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, public AS $$
DECLARE
    previous_run text := coalesce(current_setting('data_control.write_run', true), '');
    previous_creator text := coalesce(current_setting('data_control.write_creator', true), '');
BEGIN
    PERFORM pg_advisory_xact_lock_shared(514326901);
    IF NOT EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run AND closed_at IS NULL
                   AND coalesce(active_case_id,id)=p_creator) THEN
        RAISE EXCEPTION 'DATA_CONTROL_CREATOR_NOT_ACTIVE';
    END IF;
    PERFORM set_config('data_control.write_run', p_run::text, true);
    PERFORM set_config('data_control.write_creator', p_creator::text, true);
    EXECUTE p_sql;
    PERFORM set_config('data_control.write_run', previous_run, true);
    PERFORM set_config('data_control.write_creator', previous_creator, true);
    RETURN jsonb_build_object('run_id',p_run,'creator_run_id',p_creator,'executed',true,'method','data_control');
END $$;

-- 所有候选写入在异常子事务中回滚；序列和外部副作用不在此保证内。
CREATE OR REPLACE FUNCTION data_control.dry_run_setup(p_run uuid, p_creator uuid, p_sql text) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    before_rows bigint;
    added_rows bigint;
    completed boolean := false;
    state text; relation_name text; column_name text; constraint_name text;
BEGIN
    -- Prevent cleanup from changing the baseline; shared writers still follow case lifecycle ordering.
    PERFORM pg_advisory_xact_lock_shared(514326901);
    SELECT count(*) INTO before_rows FROM data_control.resources
        WHERE run_id=p_run AND creator_run_id=p_creator AND NOT retired;
    BEGIN
        PERFORM data_control.apply_setup(p_run,p_creator,p_sql);
        SET CONSTRAINTS ALL IMMEDIATE;
        SELECT count(*)-before_rows INTO added_rows FROM data_control.resources
            WHERE run_id=p_run AND creator_run_id=p_creator AND NOT retired;
        completed := true;
        RAISE EXCEPTION USING ERRCODE='ZDR01', MESSAGE='DATA_CONTROL_PREFLIGHT_ROLLBACK';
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
CREATE OR REPLACE FUNCTION data_control.confirm_attachment_cleanup(p_run uuid, p_creator uuid, p_dirs jsonb)
RETURNS uuid LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    IF NOT EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run
                   AND (closed_at IS NULL OR result->>'status'='DIRTY'))
       OR jsonb_typeof(p_dirs) IS DISTINCT FROM 'array' THEN
        RAISE EXCEPTION 'DATA_CONTROL_FILE_CLEANUP_OWNER_INVALID';
    END IF;
    IF EXISTS (SELECT 1 FROM public.attachment a
        WHERE a.dirname IN (SELECT jsonb_array_elements_text(p_dirs))
        AND NOT EXISTS (SELECT 1 FROM data_control.resources r
            WHERE r.run_id=p_run AND r.table_name='attachment' AND r.row_id=a.id
            AND (p_creator IS NULL OR r.creator_run_id=p_creator))) THEN
        RAISE EXCEPTION 'DATA_CONTROL_FILE_DIRECTORY_SHARED';
    END IF;
    UPDATE data_control.resources SET details=details || '{"files_cleaned":true}'::jsonb
    WHERE run_id=p_run AND table_name='attachment'
      AND (p_creator IS NULL OR creator_run_id=p_creator)
      AND details->>'dirname' IN (SELECT jsonb_array_elements_text(p_dirs));
    RETURN p_run;
END $$;

-- 清理指定创建者登记的业务行。p_creator 为 NULL 时清理整次运行。
CREATE OR REPLACE FUNCTION data_control.cleanup_resources(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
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
    IF EXISTS (SELECT 1 FROM data_control.resources WHERE run_id=p_run AND table_name='attachment'
               AND (p_creator IS NULL OR creator_run_id=p_creator)
               AND NOT coalesce((details->>'files_cleaned')::boolean,false)) THEN
        RAISE EXCEPTION 'DATA_CONTROL_FILE_CLEANUP_UNSUPPORTED: attachment paths retained in resources';
    END IF;
    IF EXISTS (SELECT 1 FROM data_control.media_files WHERE run_id=p_run
               AND (p_creator IS NULL OR creator_run_id=p_creator) AND NOT cleaned) THEN
        RAISE EXCEPTION 'DATA_CONTROL_FILE_CLEANUP_UNSUPPORTED: media directories retained in registry';
    END IF;
    -- 统计登记总数、各表登记数及清理开始时仍存在的登记行数。
    SELECT count(*) INTO registered FROM data_control.resources WHERE run_id=p_run
    AND (p_creator IS NULL OR creator_run_id=p_creator);
    SELECT coalesce(jsonb_object_agg(table_name, total), '{}'::jsonb) INTO table_counts FROM (
        SELECT table_name, count(*) AS total FROM data_control.resources WHERE run_id=p_run
        AND (p_creator IS NULL OR creator_run_id=p_creator) GROUP BY table_name
    ) counts;
    FOR t IN SELECT DISTINCT table_name FROM data_control.resources WHERE run_id=p_run
             AND (p_creator IS NULL OR creator_run_id=p_creator) LOOP
        EXECUTE format('SELECT count(*) FROM public.%I t JOIN data_control.resources r
                        ON r.row_id=t.id WHERE r.run_id=$1 AND r.table_name=$2 AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            INTO n USING p_run, t.table_name, p_creator;
        present := present + n;
    END LOOP;
    PERFORM set_config('data_control.cleaning_run', p_run::text, true);
    PERFORM set_config('data_control.cleaning_creator', coalesce(p_creator::text,''), true);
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
        SELECT r.table_name, max(d.level) AS level FROM data_control.resources r
        JOIN pg_class c ON c.oid=format('public.%I',r.table_name)::regclass
        JOIN depth d ON d.relid=c.oid WHERE r.run_id=p_run
        AND (p_creator IS NULL OR r.creator_run_id=p_creator)
        GROUP BY r.table_name ORDER BY max(d.level) DESC, r.table_name
    LOOP
        -- 按运行 ID、表名和行 ID 删除。指定创建者时同时按创建者过滤。
        EXECUTE format('DELETE FROM public.%I t USING data_control.resources r
                         WHERE r.run_id=$1 AND r.table_name=$2 AND t.id=r.row_id AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            USING p_run, t.table_name, p_creator;
    END LOOP;
    FOR t IN SELECT DISTINCT table_name FROM data_control.resources WHERE run_id=p_run
             AND (p_creator IS NULL OR creator_run_id=p_creator) LOOP
        EXECUTE format('SELECT count(*) FROM public.%I t JOIN data_control.resources r
                        ON r.row_id=t.id WHERE r.run_id=$1 AND r.table_name=$2 AND NOT r.retired
                        AND ($3 IS NULL OR r.creator_run_id=$3)', t.table_name)
            INTO n USING p_run, t.table_name, p_creator;
        remaining := remaining + n;
    END LOOP;
    IF remaining <> 0 THEN RAISE EXCEPTION 'DATA_CONTROL_RESIDUE'; END IF;
    UPDATE data_control.resources SET retired=true WHERE run_id=p_run
        AND (p_creator IS NULL OR creator_run_id=p_creator);
    PERFORM set_config('data_control.cleaning_run', '', true);
    PERFORM set_config('data_control.cleaning_creator', '', true);
    -- deleted 取清理前存在的登记行数，already_absent 取清理前已不存在的登记行数。
    RETURN jsonb_build_object('run_id', p_run, 'status', 'CLEAN', 'registered', registered,
        'deleted', present, 'already_absent', registered-present, 'remaining', remaining,
        'verification_scope','registered_rows_only','tables', table_counts);
END $$;

-- 用例级清理结果按父运行保存，供浏览器收尾或响应丢失后的重试复用。
CREATE OR REPLACE FUNCTION data_control.finish_case(p_run uuid, p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM data_control.case_results WHERE run_id=p_run AND creator_run_id=p_creator;
    IF FOUND THEN RETURN saved; END IF;
    IF NOT EXISTS (SELECT 1 FROM data_control.runs WHERE id=p_run AND closed_at IS NULL
                   AND tagged AND active_case_id=p_creator) THEN
        RAISE EXCEPTION 'DATA_CONTROL_CREATOR_NOT_ACTIVE';
    END IF;
    saved := data_control.cleanup_resources(p_run,p_creator) || jsonb_build_object('creator_run_id',p_creator);
    INSERT INTO data_control.case_results(run_id,creator_run_id,result) VALUES(p_run,p_creator,saved);
    UPDATE data_control.runs SET active_case_id=NULL WHERE id=p_run;
    RETURN saved;
END $$;

-- 清理指定创建者的登记范围。若该创建者是当前用例，清理成功后清除用例标识。
CREATE OR REPLACE FUNCTION data_control.cleanup_creator(p_creator uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    owner uuid;
    creator uuid;
    summary jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    BEGIN
        SELECT id, active_case_id INTO STRICT owner, creator FROM data_control.runs WHERE closed_at IS NULL
        AND NOT tagged;
    EXCEPTION WHEN no_data_found OR too_many_rows THEN
        RAISE EXCEPTION 'DATA_CONTROL_CREATOR_NOT_ACTIVE';
    END;
    IF p_creator IS NULL OR (creator IS NOT NULL AND creator<>p_creator) THEN
        RAISE EXCEPTION 'DATA_CONTROL_CREATOR_NOT_ACTIVE';
    END IF;
    summary := data_control.cleanup_resources(owner,p_creator);
    UPDATE data_control.runs SET active_case_id=NULL WHERE id=owner AND active_case_id=p_creator;
    RETURN summary || jsonb_build_object('creator_run_id',p_creator);
END $$;

-- 清理整次运行并保存结果。重复调用时直接返回已保存的结果。
CREATE OR REPLACE FUNCTION data_control.finish_run(p_run uuid) RETURNS jsonb
LANGUAGE plpgsql SET search_path = pg_catalog, data_control AS $$
DECLARE
    saved jsonb;
BEGIN
    PERFORM pg_advisory_xact_lock(514326901);
    SELECT result INTO saved FROM data_control.runs WHERE id=p_run FOR UPDATE;
    IF NOT FOUND THEN RAISE EXCEPTION 'DATA_CONTROL_RUN_NOT_FOUND'; END IF;
    IF saved IS NOT NULL THEN RETURN saved; END IF;
    saved := data_control.cleanup_resources(p_run,NULL);
    UPDATE data_control.runs SET closed_at=clock_timestamp(), result=saved, active_case_id=NULL WHERE id=p_run;
    RETURN saved;
END $$;
COMMIT;
