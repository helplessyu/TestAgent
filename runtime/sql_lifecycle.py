"""Transaction-local SQL pair execution using the existing ownership entry point."""
from uuid import UUID
import json

from contracts.data_plan import sql_literal
from exceptions import IntegrationError
from runtime.ui_cleanup import ui_cleanup_sql


def lifecycle_result(response, context):
    """Verify the shared apply_setup envelope before trusting transaction results."""
    try:
        result = json.loads(response)
    except (ValueError, TypeError):
        raise IntegrationError('Data Control', 'INVALID_SQL_LIFECYCLE_RESULT') from None
    execution = result.get('execution', {}) if isinstance(result, dict) else {}
    if (not isinstance(execution, dict) or execution.get('executed') is not True
            or execution.get('run_id') != str(UUID(context.lease_id or context.run_id))
            or execution.get('creator_run_id') != str(UUID(context.run_id))
            or not isinstance(result.get('lifecycle'), dict)):
        raise IntegrationError('Data Control', 'INVALID_SQL_LIFECYCLE_RESULT')
    return result['lifecycle']


def _identity(context):
    return str(UUID(context.lease_id or context.run_id)), str(UUID(context.run_id))


def _tag_setup(owner, creator):
    return """UPDATE data_control.resources SET details=details || jsonb_build_object('origin','setup')
        WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT retired;""" % (
            sql_literal(owner), sql_literal(creator))


def _setup_tables(owner, creator):
    return """(SELECT coalesce(jsonb_agg(table_name ORDER BY table_name),'[]'::jsonb)
        FROM (SELECT DISTINCT table_name FROM data_control.resources WHERE run_id=%s::uuid
        AND creator_run_id=%s::uuid AND NOT retired AND details->>'origin'='setup') names)""" % (
            sql_literal(owner), sql_literal(creator))


def _cleanup(sql, owner, creator, *, verify_files):
    guard = """
        IF EXISTS (SELECT 1 FROM data_control.resources
            WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND details ? 'dirname'
            AND NOT coalesce((details->>'files_cleaned')::boolean,false))
           OR EXISTS (SELECT 1 FROM data_control.media_files
            WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT cleaned) THEN
            RAISE EXCEPTION 'DATA_CONTROL_FILE_CLEANUP_NOT_CONFIRMED';
        END IF;
    """ % (sql_literal(owner), sql_literal(creator), sql_literal(owner), sql_literal(creator)) if verify_files else ''
    return guard + """
        PERFORM set_config('data_control.cleaning_run',%s,true);
        PERFORM set_config('data_control.cleaning_creator',%s,true);
        %s
        EXECUTE %s;
        SET CONSTRAINTS ALL IMMEDIATE;
        FOR t IN SELECT DISTINCT table_name FROM data_control.resources
            WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT retired LOOP
            EXECUTE format('SELECT count(*) FROM public.%%I b JOIN data_control.resources r ON b.id=r.row_id
                WHERE r.run_id=$1 AND r.creator_run_id=$2 AND r.table_name=$3 AND NOT r.retired',t.table_name)
                INTO n USING %s::uuid,%s::uuid,t.table_name;
            IF n<>0 THEN
                RAISE EXCEPTION 'TEARDOWN_RESIDUE' USING ERRCODE='23514', TABLE=t.table_name, CONSTRAINT='teardown_residue';
            END IF;
        END LOOP;
        UPDATE data_control.resources SET retired=true WHERE run_id=%s::uuid AND creator_run_id=%s::uuid;
        PERFORM set_config('data_control.cleaning_run',previous_run,true);
        PERFORM set_config('data_control.cleaning_creator',previous_creator,true);
    """ % (sql_literal(owner), sql_literal(creator), ui_cleanup_sql(owner, creator), sql_literal(sql),
           sql_literal(owner), sql_literal(creator), sql_literal(owner), sql_literal(creator),
           sql_literal(owner), sql_literal(creator))


def lifecycle_query(setup_sql, teardown_sql, context, *, seal=False):
    owner, creator = _identity(context)
    # File proof is required for committed cleanup; preflight rolls all row changes back.
    cleanup = _cleanup(teardown_sql, owner, creator, verify_files=setup_sql is None)
    identity = "'run_id',%s,'creator_run_id',%s" % (sql_literal(owner), sql_literal(creator))
    if setup_sql is None:
        execution = 'BEGIN ' + cleanup + "result := jsonb_build_object(%s,'status','CLEAN','remaining',0);" % identity
        if seal:
            execution += ("UPDATE data_control.runs SET closed_at=clock_timestamp(),result=result_value,active_case_id=NULL "
                          "FROM (SELECT jsonb_build_object(%s,'status','CLEAN','remaining',0) result_value) finished "
                          "WHERE id=%s::uuid AND closed_at IS NULL; "
                          "IF NOT FOUND THEN RAISE EXCEPTION 'RUN_SEAL_NOT_CONFIRMED'; END IF;"
                          % (identity, sql_literal(owner)))
        execution += """
            EXCEPTION WHEN OTHERS THEN
                GET STACKED DIAGNOSTICS state=RETURNED_SQLSTATE, relation_name=TABLE_NAME,
                    column_name=COLUMN_NAME, constraint_name=CONSTRAINT_NAME;
                result := jsonb_build_object(%s,'status','DIRTY','cleanup_stopped',true,'rolled_back',true,
                    'sqlstate',state,'table',relation_name,'column',column_name,'constraint',constraint_name);
            END;
        """ % identity
    else:
        execution = """
        SELECT count(*) INTO baseline FROM data_control.resources
            WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT retired;
        BEGIN
            IF baseline<>0 THEN
                RAISE EXCEPTION 'ORIGIN_BASELINE_NOT_EMPTY' USING ERRCODE='23514';
            END IF;
            EXECUTE %s;
            SET CONSTRAINTS ALL IMMEDIATE;
            %s
            setup_tables := %s;
            SELECT count(*)-baseline INTO added FROM data_control.resources
                WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT retired;
            phase := 'teardown';
            %s
            completed := true;
            RAISE EXCEPTION USING ERRCODE='ZDR01', MESSAGE='SQL_PAIR_ROLLBACK';
        EXCEPTION
            WHEN SQLSTATE 'ZDR01' THEN
                IF NOT completed THEN RAISE; END IF;
                result := jsonb_build_object(%s,'ok',true,'rolled_back',true,'registered_rows',added,
                    'setup_tables',setup_tables);
            WHEN OTHERS THEN
                GET STACKED DIAGNOSTICS state=RETURNED_SQLSTATE, relation_name=TABLE_NAME,
                    column_name=COLUMN_NAME, constraint_name=CONSTRAINT_NAME;
                result := jsonb_build_object(%s,'ok',false,'rolled_back',true,'phase',phase,
                    'sqlstate',state,'table',relation_name,'column',column_name,'constraint',constraint_name);
        END;
        """ % (sql_literal(owner), sql_literal(creator), sql_literal(setup_sql), _tag_setup(owner, creator),
               _setup_tables(owner, creator),
               sql_literal(owner), sql_literal(creator), cleanup, identity, identity)
    body = """DECLARE t record; n bigint; baseline bigint; added bigint; result jsonb; setup_tables jsonb;
        completed boolean := false; phase text := 'setup';
        state text; relation_name text; column_name text; constraint_name text;
        previous_run text := coalesce(current_setting('data_control.cleaning_run',true),'');
        previous_creator text := coalesce(current_setting('data_control.cleaning_creator',true),'');
        BEGIN %s
        PERFORM set_config('data_control.lifecycle_result',result::text,true);
        END;""" % execution
    return _invocation(body, context)


def setup_query(sql, expected_rows, context, *, expected_tables=None):
    """Commit only if INSERT and the registered row count both succeed."""
    owner, creator = _identity(context)
    table_check = ("IF setup_tables IS DISTINCT FROM %s::jsonb THEN "
                   "RAISE EXCEPTION 'SETUP_TABLES_CHANGED' USING ERRCODE='23514'; END IF;"
                   % sql_literal(json.dumps(sorted(expected_tables)))) if expected_tables is not None else ''
    body = """DECLARE added bigint; result jsonb; state text; setup_tables jsonb; origin_ready boolean := false;
        BEGIN
            BEGIN
                IF EXISTS (SELECT 1 FROM data_control.resources WHERE run_id=%s::uuid
                    AND creator_run_id=%s::uuid AND NOT retired) THEN
                    RAISE EXCEPTION 'ORIGIN_BASELINE_NOT_EMPTY' USING ERRCODE='23514';
                END IF;
                origin_ready := true;
                EXECUTE %s;
                SET CONSTRAINTS ALL IMMEDIATE;
                %s
                setup_tables := %s;
                %s
                SELECT count(*) INTO added FROM data_control.resources
                    WHERE run_id=%s::uuid AND creator_run_id=%s::uuid AND NOT retired;
                IF added<>%s THEN RAISE EXCEPTION 'SETUP_ROW_COUNT_MISMATCH' USING ERRCODE='23514'; END IF;
                result := jsonb_build_object('ok',true,'registered_rows',added,'setup_tables',setup_tables);
            EXCEPTION WHEN OTHERS THEN
                GET STACKED DIAGNOSTICS state=RETURNED_SQLSTATE;
                result := jsonb_build_object('ok',false,'rolled_back',true,'sqlstate',state);
            END;
            result := result || jsonb_build_object('origin_protocol',CASE WHEN origin_ready THEN 1 ELSE 0 END);
            PERFORM set_config('data_control.lifecycle_result',result::text,true);
        END;""" % (sql_literal(owner), sql_literal(creator), sql_literal(sql), _tag_setup(owner, creator),
                   _setup_tables(owner, creator), table_check,
                   sql_literal(owner), sql_literal(creator), int(expected_rows))
    return _invocation(body, context)


def _invocation(body, context):
    owner, creator = _identity(context)
    block = 'DO ' + sql_literal(body) + ';'
    # The materialized gate takes the strongest lock before apply_setup's shared lock.
    # Quote the DO body as a string, so dollar tags inside model values cannot terminate it.
    return ("SELECT json_build_object('execution',result,'lifecycle',"
            "current_setting('data_control.lifecycle_result',true)::jsonb)::text FROM ("
            "WITH reserved AS MATERIALIZED (SELECT pg_advisory_xact_lock(514326901)),"
            " owned AS MATERIALIZED (SELECT data_control.apply_setup(%s::uuid,%s::uuid,%s) AS result FROM reserved)"
            " SELECT result FROM owned) invocation;" % (sql_literal(owner), sql_literal(creator), sql_literal(block)))
