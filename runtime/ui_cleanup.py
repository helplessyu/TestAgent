"""Transaction-local cleanup of UI inserts, never automatic deletion of setup rows."""
from contracts.data_plan import sql_literal


def _unlink_sql(child_origin):
    return ("""UPDATE public.%I child SET %I=NULL
        WHERE EXISTS (SELECT 1 FROM data_control.resources own WHERE own.run_id=$1
            AND own.creator_run_id=$2 AND own.table_name=$3 AND own.row_id=child.id AND NOT own.retired
            AND """ + child_origin + """)
        AND EXISTS (SELECT 1 FROM public.%I parent JOIN data_control.resources r ON r.row_id=parent.id
            WHERE r.run_id=$1 AND r.creator_run_id=$2 AND r.table_name=$4 AND NOT r.retired
            AND coalesce(r.details->>'origin','')<>'setup' AND child.%I=parent.%I)""")


def ui_cleanup_sql(owner, creator):
    scope = "r.run_id=$1 AND r.creator_run_id=$2 AND r.table_name=$3 AND NOT r.retired"
    count = "SELECT count(*) FROM public.%I b JOIN data_control.resources r ON r.row_id=b.id WHERE " + scope
    count_ui = count + " AND coalesce(r.details->>'origin','')<>'setup'"
    count_setup = count + " AND r.details->>'origin'='setup'"
    delete = ("DELETE FROM public.%I b USING data_control.resources r WHERE b.id=r.row_id AND "
              + scope + " AND coalesce(r.details->>'origin','')<>'setup' %s")
    unlink_setup = _unlink_sql("own.details->>'origin'='setup'")
    unlink_ui = _unlink_sql("coalesce(own.details->>'origin','')<>'setup'")
    body = """
    DECLARE
        ui_owner uuid := @OWNER@::uuid; ui_creator uuid := @CREATOR@::uuid;
        t record; fk record; n bigint; remaining bigint; previous_count bigint;
        unlinked bigint; unlinked_total bigint; unlink_phase integer;
        setup_before bigint := 0; setup_after bigint := 0; blockers text;
    BEGIN
        FOR t IN SELECT DISTINCT table_name FROM data_control.resources
            WHERE run_id=ui_owner AND creator_run_id=ui_creator AND NOT retired LOOP
            IF coalesce(data_control.platform_policy()->'protected_tables' ? t.table_name,false) OR NOT EXISTS (
                SELECT 1 FROM pg_class c JOIN pg_namespace ns ON ns.oid=c.relnamespace
                JOIN pg_attribute a ON a.attrelid=c.oid AND a.attname='id' AND NOT a.attisdropped
                WHERE ns.nspname='public' AND c.relname=t.table_name AND c.relkind='r'
                AND a.atttypid='bigint'::regtype) THEN
                RAISE EXCEPTION 'UI_CLEANUP_UNSUPPORTED_TABLE';
            END IF;
            EXECUTE format(@COUNT_SETUP@,t.table_name) INTO n USING ui_owner,ui_creator,t.table_name;
            setup_before := setup_before+n;
        END LOOP;

        LOOP
            remaining := 0;
            FOR t IN SELECT DISTINCT table_name FROM data_control.resources
                WHERE run_id=ui_owner AND creator_run_id=ui_creator AND NOT retired
                AND coalesce(details->>'origin','')<>'setup' LOOP
                EXECUTE format(@COUNT_UI@,t.table_name) INTO n USING ui_owner,ui_creator,t.table_name;
                remaining := remaining+n;
            END LOOP;
            EXIT WHEN remaining=0;
            IF previous_count IS NOT NULL AND remaining>=previous_count THEN
                -- Delete leaves first; only break verified nullable physical references when stalled.
                -- Prefer setup->UI links before UI<->UI cycles, skipping columns guarded by CHECK rules.
                unlinked_total := 0;
                FOR unlink_phase IN 1..2 LOOP
                    EXIT WHEN unlink_phase=2 AND unlinked_total>0;
                    FOR fk IN
                        SELECT child.relname AS child_table,parent.relname AS parent_table,
                               ca.attname AS child_column,pa.attname AS parent_column
                        FROM pg_constraint f JOIN pg_class child ON child.oid=f.conrelid
                        JOIN pg_namespace cn ON cn.oid=child.relnamespace
                        JOIN pg_class parent ON parent.oid=f.confrelid
                        JOIN pg_namespace pn ON pn.oid=parent.relnamespace
                        JOIN pg_attribute ca ON ca.attrelid=child.oid AND ca.attnum=f.conkey[1]
                        JOIN pg_attribute pa ON pa.attrelid=parent.oid AND pa.attnum=f.confkey[1]
                        WHERE f.contype='f' AND cn.nspname='public' AND pn.nspname='public'
                        AND cardinality(f.conkey)=1 AND cardinality(f.confkey)=1 AND NOT ca.attnotnull
                        AND EXISTS (SELECT 1 FROM data_control.resources r WHERE r.run_id=ui_owner
                            AND r.creator_run_id=ui_creator AND NOT r.retired AND r.table_name=child.relname
                            AND ((unlink_phase=1 AND r.details->>'origin'='setup')
                                 OR (unlink_phase=2 AND coalesce(r.details->>'origin','')<>'setup')))
                        AND EXISTS (SELECT 1 FROM data_control.resources r WHERE r.run_id=ui_owner
                            AND r.creator_run_id=ui_creator AND NOT r.retired AND r.table_name=parent.relname
                            AND coalesce(r.details->>'origin','')<>'setup')
                        ORDER BY child.relname,ca.attname,parent.relname
                    LOOP
                        BEGIN
                            EXECUTE format(CASE WHEN unlink_phase=1 THEN @UNLINK_SETUP@ ELSE @UNLINK_UI@ END,
                                           fk.child_table,fk.child_column,fk.parent_table,
                                           fk.child_column,fk.parent_column)
                                USING ui_owner,ui_creator,fk.child_table,fk.parent_table;
                            GET DIAGNOSTICS unlinked = ROW_COUNT;
                            unlinked_total := unlinked_total+unlinked;
                        EXCEPTION WHEN check_violation THEN
                            NULL;
                        END;
                    END LOOP;
                END LOOP;
                IF unlinked_total=0 THEN
                    RAISE EXCEPTION 'UI_CLEANUP_DEPENDENCY_BLOCKED' USING ERRCODE='23514';
                END IF;
            END IF;
            previous_count := remaining;
            FOR t IN SELECT DISTINCT table_name FROM data_control.resources
                WHERE run_id=ui_owner AND creator_run_id=ui_creator AND NOT retired
                AND coalesce(details->>'origin','')<>'setup' ORDER BY table_name LOOP
                -- Do not rely on CASCADE: delete only rows with no referencing child rows.
                -- This also prevents deletion of setup or foreign-owner children by cascade.
                SELECT coalesce(string_agg(format(
                    ' AND NOT EXISTS (SELECT 1 FROM %I.%I incoming WHERE %s)',ns.nspname,c.relname,
                    (SELECT string_agg(format('incoming.%I=b.%I',ca.attname,pa.attname),' AND ')
                     FROM unnest(f.conkey,f.confkey) AS keys(child_key,parent_key)
                     JOIN pg_attribute ca ON ca.attrelid=f.conrelid AND ca.attnum=keys.child_key
                     JOIN pg_attribute pa ON pa.attrelid=f.confrelid AND pa.attnum=keys.parent_key)),''),'')
                    INTO blockers FROM pg_constraint f JOIN pg_class c ON c.oid=f.conrelid
                    JOIN pg_namespace ns ON ns.oid=c.relnamespace
                    WHERE f.contype='f' AND f.confrelid=format('public.%I',t.table_name)::regclass;
                EXECUTE format(@DELETE@,t.table_name,blockers) USING ui_owner,ui_creator,t.table_name;
            END LOOP;
        END LOOP;

        FOR t IN SELECT DISTINCT table_name FROM data_control.resources
            WHERE run_id=ui_owner AND creator_run_id=ui_creator AND details->>'origin'='setup' LOOP
            EXECUTE format(@COUNT_SETUP@,t.table_name) INTO n USING ui_owner,ui_creator,t.table_name;
            setup_after := setup_after+n;
        END LOOP;
        IF setup_after<>setup_before THEN
            RAISE EXCEPTION 'UI_CLEANUP_CHANGED_SETUP_ROWS' USING ERRCODE='23514';
        END IF;
    END;
    """
    for key, value in {'OWNER': owner, 'CREATOR': creator, 'COUNT_SETUP': count_setup,
                       'COUNT_UI': count_ui, 'UNLINK_SETUP': unlink_setup,
                       'UNLINK_UI': unlink_ui, 'DELETE': delete}.items():
        body = body.replace('@' + key + '@', sql_literal(value))
    return body
