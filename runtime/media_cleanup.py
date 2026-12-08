"""Reclaim registered avatar/background history, never sweep a storage root."""
import json
from uuid import UUID

from contracts.data_plan import sql_literal
from runtime.file_storage import DIRECTORY_NAME, directory_target, remove_directories, remove_container_directories

STORAGE = {'avatar': ('E2E_USER_AVATAR_ROOT', '/app/public/user-avatars'),
           'background': ('E2E_PROJECT_BACKGROUND_ROOT', '/app/public/project-background-images')}


def cleanup_media(environment, settings, run_id, creator_id=None):
    owner = str(UUID(run_id))
    creator = "'%s'::uuid" % UUID(creator_id) if creator_id else 'NULL::uuid'
    rows = json.loads(environment.query(
        f"SELECT data_control.media_cleanup_candidates('{owner}'::uuid,{creator})::text;"))
    if not rows:
        return
    local, remote = [], []
    for row in rows:
        kind, name = row['kind'], row['dirname']
        if kind not in STORAGE or row['shared'] is not False or not isinstance(name, str) or not DIRECTORY_NAME.fullmatch(name):
            raise ValueError('图片目录归属或路径未通过核验')
        setting, container_root = STORAGE[kind]
        if settings.get(setting):
            local.append(directory_target(settings[setting], name))
        elif settings.get('E2E_FILE_STORAGE_CONTAINER'):
            remote.append({'root': container_root, 'dirname': name})
        else:
            raise ValueError('图片存储未配置映射或明确的应用容器：' + setting)
    if remote:
        remove_container_directories(settings['E2E_FILE_STORAGE_CONTAINER'], remote)
    remove_directories(local)
    names = sql_literal(json.dumps([{'kind': r['kind'], 'dirname': r['dirname']} for r in rows]))
    result = environment.query(f"SELECT data_control.confirm_media_cleanup('{owner}'::uuid,{creator},{names}::jsonb)::text;")
    if result != owner:
        raise RuntimeError('MEDIA_CLEANUP_NOT_VERIFIED')
