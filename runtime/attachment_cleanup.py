"""Remove owned attachment directories from an explicitly mapped storage root."""
import json
import re
import shutil
from pathlib import Path
from uuid import UUID

from contracts.data_plan import sql_literal

ATTACHMENT_DIRNAME_PATTERN = re.compile(r'[A-Za-z0-9_-]+')


def cleanup_attachments(environment, root, run_id, creator_id=None):
    owner = str(UUID(run_id))
    creator = "'%s'::uuid" % UUID(creator_id) if creator_id else 'NULL::uuid'
    rows = json.loads(environment.query(
        "SELECT coalesce(jsonb_agg(jsonb_build_object('dirname',r.details->>'dirname',"
        "'shared',EXISTS (SELECT 1 FROM public.attachment a WHERE a.dirname=r.details->>'dirname' "
        "AND NOT EXISTS (SELECT 1 FROM e2e_rope.resources own WHERE own.run_id=r.run_id "
        "AND own.table_name='attachment' AND own.row_id=a.id "
        f"AND ({creator} IS NULL OR own.creator_run_id={creator}))))),'[]'::jsonb) "
        f"FROM e2e_rope.resources r WHERE r.run_id='{owner}'::uuid AND r.table_name='attachment' "
        f"AND ({creator} IS NULL OR r.creator_run_id={creator}) "
        "AND NOT coalesce((r.details->>'files_cleaned')::boolean,false);"))
    if not rows:
        return
    storage = Path(root).resolve(strict=True)
    if not storage.is_dir() or storage.parent == storage:
        raise ValueError('附件根目录必须是明确映射的专用存储目录')
    targets = []
    # Validate the complete batch before removing anything. Never follow links.
    for row in rows:
        name = row['dirname']
        if row['shared'] is not False or not isinstance(name, str) or not ATTACHMENT_DIRNAME_PATTERN.fullmatch(name):
            raise ValueError('附件目录归属或路径未通过核验')
        target = storage / name
        if target.is_symlink() or target.resolve().parent != storage:
            raise ValueError('附件目录不能链接到其他路径')
        if target.exists() and (not target.is_dir() or any(
                item.is_symlink() or getattr(item, 'is_junction', lambda: False)()
                for item in [target, *target.rglob('*')])):
            raise ValueError('附件目录包含链接或不是目录')
        targets.append(target)
    for target in dict.fromkeys(targets):
        if target.exists():
            shutil.rmtree(target)
        if target.exists():
            raise RuntimeError('ATTACHMENT_FILES_REMAIN')
    names = sql_literal(json.dumps([target.name for target in targets]))
    result = environment.query(
        f"SELECT e2e_rope.confirm_attachment_cleanup('{owner}'::uuid,{creator},{names}::jsonb)::text;")
    if result != owner:
        raise RuntimeError('ATTACHMENT_CLEANUP_NOT_VERIFIED')
