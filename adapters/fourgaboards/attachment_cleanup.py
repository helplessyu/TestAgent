"""Remove 4gaBoards attachment directories from an explicitly mapped storage root."""
import json
from uuid import UUID

from contracts.data_plan import sql_literal
from runtime.file_storage import directory_target, remove_directories

def cleanup_attachments(environment, root, run_id, creator_id=None):
    owner = str(UUID(run_id))
    creator = "'%s'::uuid" % UUID(creator_id) if creator_id else 'NULL::uuid'
    rows = json.loads(environment.query(
        "SELECT coalesce(jsonb_agg(jsonb_build_object('dirname',r.details->>'dirname',"
        "'shared',EXISTS (SELECT 1 FROM public.attachment a WHERE a.dirname=r.details->>'dirname' "
        "AND NOT EXISTS (SELECT 1 FROM data_control.resources own WHERE own.run_id=r.run_id "
        "AND own.table_name='attachment' AND own.row_id=a.id "
        f"AND ({creator} IS NULL OR own.creator_run_id={creator}))))),'[]'::jsonb) "
        f"FROM data_control.resources r WHERE r.run_id='{owner}'::uuid AND r.table_name='attachment' "
        f"AND ({creator} IS NULL OR r.creator_run_id={creator}) "
        "AND NOT coalesce((r.details->>'files_cleaned')::boolean,false);"))
    if not rows:
        return
    targets = []
    # Validate the complete batch before removing anything. Never follow links.
    for row in rows:
        name = row['dirname']
        if row['shared'] is not False:
            raise ValueError('附件目录归属或路径未通过核验')
        targets.append(directory_target(root, name))
    remove_directories(targets)
    names = sql_literal(json.dumps([target.name for target in targets]))
    result = environment.query(
        f"SELECT data_control.confirm_attachment_cleanup('{owner}'::uuid,{creator},{names}::jsonb)::text;")
    if result != owner:
        raise RuntimeError('ATTACHMENT_CLEANUP_NOT_VERIFIED')
