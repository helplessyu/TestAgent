"""Generate bounded case fixtures; never accept a host file path from the agent."""
import hashlib
import json
import re
import struct
from pathlib import Path
from uuid import uuid4
import zlib

from runtime.state_store import write_json

MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_CASE_BYTES = 32 * 1024 * 1024
MAX_FILES = 16


def _fixture(spec):
    if not isinstance(spec, dict) or set(spec) not in (
            {'filename', 'text'}, {'filename', 'builtin'}, {'filename', 'size_bytes'}):
        raise ValueError('夹具需要 filename 和 text/builtin/size_bytes 中的一项；不接受文件路径')
    name = spec['filename']
    if (not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}', name)
            or '.' not in name or name.endswith('.') or name.lower() == 'manifest.json'
            or name.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL',
                                            *('COM%d' % n for n in range(10)),
                                            *('LPT%d' % n for n in range(10))}):
        raise ValueError('夹具文件名必须带扩展名且不能包含路径或保留名称')
    if 'text' in spec:
        text = spec['text']
        if not isinstance(text, str) or len(text) > 6000:
            raise ValueError('文本夹具最多 6000 UTF-8 字节')
        try:
            data = text.encode('utf-8')
        except UnicodeEncodeError:
            raise ValueError('文本夹具必须是有效 UTF-8') from None
        if len(data) > 6000:
            raise ValueError('文本夹具最多 6000 UTF-8 字节')
    elif 'size_bytes' in spec:
        size = spec['size_bytes']
        if type(size) is not int or not 0 <= size <= MAX_FILE_BYTES:
            raise ValueError('填充夹具大小必须为 0 到 8 MiB 的整数')
        data = b'\0' * size
    elif spec['builtin'] == 'empty':
        data = b''
    elif spec['builtin'] == 'png':
        def chunk(kind, payload):
            return struct.pack('!I', len(payload)) + kind + payload + struct.pack('!I', zlib.crc32(kind + payload))
        data = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('!2I5B', 1, 1, 8, 6, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(b'\0\xff\0\0\xff')) + chunk(b'IEND', b''))
    else:
        raise ValueError('内置夹具仅支持 empty/png')
    return name, data


def _confined(path, parent):
    if (path.is_symlink() or getattr(path, 'is_junction', lambda: False)()
            or path.resolve().parent != parent):
        raise ValueError('上传目录及文件必须属于本用例，且不能是链接')


def create_upload(evidence_dir, declaration):
    try:
        spec = json.loads(declaration)
    except (ValueError, RecursionError):
        raise ValueError('upload 第三个参数必须是夹具 JSON 声明，不能是宿主路径') from None
    name, data = _fixture(spec)
    root = Path(evidence_dir).resolve()
    directory = root / 'uploads'
    _confined(directory, root)
    directory.mkdir(exist_ok=True)
    entries = list(directory.iterdir())
    total = 0
    for entry in entries:
        _confined(entry, directory)
        if not entry.is_dir():
            raise ValueError('上传目录只能包含宿主生成的夹具目录')
        for item in entry.iterdir():
            _confined(item, entry)
            if not item.is_file():
                raise ValueError('夹具目录不能包含子目录')
            if item.name != 'manifest.json':
                total += item.stat().st_size
    if len(entries) >= MAX_FILES or total + len(data) > MAX_CASE_BYTES:
        raise ValueError('本用例上传夹具超过 16 文件或 32 MiB 总量')
    target = directory / uuid4().hex
    target.mkdir()
    path = target / name
    with path.open('xb') as stream:
        stream.write(data)
    manifest = target / 'manifest.json'
    record = {'filename': path.name, 'extension': path.suffix.lower(), 'bytes': len(data),
              'sha256': hashlib.sha256(data).hexdigest(), 'file_ref': str(path), 'status': 'prepared'}
    write_json(record, manifest)
    return path, manifest, record


def select_upload(browser, selector, path, manifest, record):
    _confined(path.parent.parent, path.parent.parent.parent)
    _confined(path.parent, path.parent.parent)
    _confined(path, path.parent)
    record = {**record, 'selector': selector, 'status': 'attempted'}
    write_json(record, manifest)
    try:
        browser.command('upload', selector, str(path))
    except Exception as error:
        write_json({**record, 'status': 'failed', 'error_type': type(error).__name__}, manifest)
        raise
    record['status'] = 'selected'
    write_json(record, manifest)
    return {'output': json.dumps({k: v for k, v in record.items() if k != 'selector'}, ensure_ascii=False), 'truncated': False,
            'file_ref': str(path), 'evidence_ref': str(manifest)}
