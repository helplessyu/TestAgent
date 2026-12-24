"""4gaBoards attachment fixtures and same-card cover backfills."""
import json
import re
import struct
from uuid import UUID
import zlib

from config import _settings
from runtime.file_storage import directory_target


IMAGE = {'width': 256, 'height': 160, 'thumbnailsExtension': 'png'}
FILES = {"'fixture.png'", "'fixture.txt'"}


def _image(row):
    value = row.get('image', 'null').removesuffix('::jsonb').removesuffix('::json')
    return json.loads(value[1:-1]) if value.startswith("'") and value.endswith("'") else None


def check_fixture(row):
    if row.get('filename') not in FILES:
        return
    if row.get('dirname') != 'gen_random_uuid' or not re.fullmatch('[1-9][0-9]*', row.get('id', '')):
        raise ValueError('附件样本要求明确正整数 id 和 dirname=gen_random_uuid()::text')
    if row['filename'] == "'fixture.png'":
        if _image(row) != IMAGE:
            raise ValueError('fixture.png 需要 image=' + json.dumps(IMAGE))
    elif row.get('image', 'null') != 'null':
        raise ValueError('fixture.txt 需要 image=NULL')


def check_cover(statement, inserted):
    match statement:
        case ('update', 'only', 'public', '.', 'card', 'set', 'cover_attachment_id', '=', attachment,
              'where', 'id', '=', card) if all(re.fullmatch('[1-9][0-9]*', i) for i in (card, attachment)):
            pass
        case _:
            raise ValueError('仅允许 UPDATE ONLY public.card SET cover_attachment_id=附件ID WHERE id=卡片ID')
    target = inserted.get(('card', card), {})
    source = inserted.get(('attachment', attachment), {})
    if (target.get('cover_attachment_id') != 'null' or source.get('card_id') != card
            or source.get('filename') != "'fixture.png'"):
        raise ValueError('只能给同批新建且封面为 NULL 的卡片回填本卡片图片附件')
    # The registered row is also the final SQL footprint used by ownership checks.
    target['cover_attachment_id'] = attachment


def _png(identity):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))

    color = bytes.fromhex(f'{int(identity) * 0x9e3779 & 0xffffff:06x}')
    header = struct.pack('>IIBBBBB', 256, 160, 8, 2, 0, 0, 0)
    pixels = (b'\0' + color * 256) * 160
    return b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', header) + chunk(b'IDAT', zlib.compress(pixels)) + chunk(b'IEND', b'')


def prepare_attachments(environment, run_id, writes):
    fixtures = {r['values']['id']: r['values']['filename'][1:-1] for r in writes
                if r['table'] == 'attachment' and r['values'].get('filename') in FILES}
    if not fixtures:
        return
    root = _settings().get('E2E_ATTACHMENT_ROOT')
    if not root:
        raise ValueError('附件样本需要配置 E2E_ATTACHMENT_ROOT')
    registered = json.loads(environment.query(
        "SELECT coalesce(json_object_agg(row_id::text,details),'{}'::json) FROM data_control.resources "
        f"WHERE run_id='{UUID(run_id)}'::uuid AND creator_run_id=run_id AND table_name='attachment' "
        "AND details->>'origin'='setup' AND NOT retired;"))
    for identity, filename in fixtures.items():
        row = registered.get(identity, {})
        if row.get('filename') != filename:
            raise ValueError('附件样本与本次造数登记不匹配')
        target = directory_target(root, str(UUID(row['dirname'])))
        target.mkdir()
        if filename == 'fixture.png':
            image = _png(identity)
            (target / filename).write_bytes(image)
            (target / 'thumbnails').mkdir()
            (target / 'thumbnails' / 'cover-256.png').write_bytes(image)
        else:
            (target / filename).write_text(identity, encoding='utf-8')
