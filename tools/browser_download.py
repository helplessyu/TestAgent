"""Case-confined browser downloads and bounded, read-only evidence summaries."""
import csv
import codecs
import gzip
import hashlib
import io
import json
from pathlib import Path
import tarfile
import time
from uuid import uuid4
import zipfile

from runtime.state_store import write_json

MAX_SCAN_BYTES = 8 * 1024 * 1024
MAX_ENTRIES = 1000


class DownloadTimeoutError(RuntimeError):
    """Host-authored download state safe to retain alongside budget hints."""


def download_directory(evidence_dir):
    root = Path(evidence_dir).resolve()
    directory = root / 'downloads'
    if directory.is_symlink() or getattr(directory, 'is_junction', lambda: False)() or directory.resolve().parent != root:
        raise ValueError('下载目录必须属于当前用例证据目录，且不能是链接')
    directory.mkdir(exist_ok=True)
    return directory


class _ScanLimit(Exception):
    pass


class _LimitedReader:
    def __init__(self, stream):
        self.stream, self.remaining = stream, MAX_SCAN_BYTES

    def read(self, size=-1):
        data = self.stream.read(min(size, self.remaining + 1) if size >= 0 else self.remaining + 1)
        self.remaining -= len(data)
        if self.remaining < 0:
            raise _ScanLimit()
        return data


def _summarize(path):
    size = path.stat().st_size
    extension = '.tar.gz' if path.name.lower().endswith('.tar.gz') else path.suffix.lower()
    with path.open('rb') as stream:
        raw = stream.read(MAX_SCAN_BYTES + 1)
    complete = size <= MAX_SCAN_BYTES
    value = {'filename': path.name, 'extension': extension, 'bytes': size,
             'sha256': hashlib.sha256(raw).hexdigest() if complete else None,
             'hash_status': 'complete' if complete else 'scan_limit', 'preview_status': 'not_supported'}
    archive_format = ('zip' if raw.startswith((b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08')) or extension == '.zip' else
                      'tar.gz' if raw.startswith(b'\x1f\x8b') or extension in {'.tgz', '.tar.gz'} else None)
    if archive_format:
        value.update(format=archive_format, entries=[], entries_truncated=False)
        if not complete:
            value.update(preview_status='scan_limit', entries_truncated=True)
            return value
        def add(name):
            if len(value['entries']) >= MAX_ENTRIES or sum(len(n) for n in value['entries']) + len(name) > 6000:
                raise _ScanLimit()
            value['entries'].append(name)
        try:
            if archive_format == 'zip':
                with zipfile.ZipFile(path) as archive:
                    for item in archive.infolist():
                        add(item.filename)
            else:
                with gzip.open(path, 'rb') as stream, tarfile.open(fileobj=_LimitedReader(stream), mode='r|') as archive:
                    for item in archive:
                        add(item.name)
            value['preview_status'] = 'complete'
        except _ScanLimit:
            value.update(preview_status='scan_limit', entries_truncated=True)
        except (OSError, EOFError, tarfile.TarError, zipfile.BadZipFile):
            value['preview_status'] = 'invalid_archive'
        return value
    value['format'] = extension.lstrip('.') if extension in {'.csv', '.json', '.txt'} else 'binary'
    if extension not in {'.csv', '.json', '.txt'}:
        return value
    try:
        text = codecs.getincrementaldecoder('utf-8-sig')().decode(raw[:MAX_SCAN_BYTES], final=complete)
    except UnicodeDecodeError:
        value['preview_status'] = 'unsupported_encoding'
        return value
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    value.update(preview=text[:6000], preview_status='complete' if complete else 'scan_limit',
                 preview_truncated=len(text) > 6000 or not complete,
                 line_count=text.count('\n') + int(bool(text) and not text.endswith('\n')) if complete else None)
    if extension == '.csv' and complete:
        previous_limit = csv.field_size_limit()
        try:
            csv.field_size_limit(MAX_SCAN_BYTES)
            rows = csv.reader(io.StringIO(text, newline=''), strict=True)
            header = next(rows, None)
            value.update(csv_header=header, csv_data_rows=sum(1 for _ in rows))
        except csv.Error:
            value['preview_status'] = 'invalid_csv'
        finally:
            csv.field_size_limit(previous_limit)
    return value


def capture_download(browser, selector, evidence_dir, budget):
    directory = download_directory(evidence_dir)
    if Path(browser.download_directory).resolve() != directory:
        raise ValueError('浏览器必须在启动时使用当前用例下载目录')
    before = set(directory.iterdir())
    deadline = time.monotonic() + browser.command_timeout
    if browser.deadline is not None:
        deadline = min(deadline, browser.deadline)
    if time.monotonic() >= deadline:
        raise DownloadTimeoutError('下载时间预算已耗尽')
    # Native download canonicalizes paths to a Windows verbatim path rejected by Chrome.
    # Use the native click with the host's preconfigured download directory instead.
    browser.command('click', selector)
    while True:
        if (directory.is_symlink() or getattr(directory, 'is_junction', lambda: False)()
                or directory.resolve().parent != Path(evidence_dir).resolve()):
            raise ValueError('下载目录归属已改变')
        files = []
        for path in set(directory.iterdir()) - before:
            if path.is_symlink() or getattr(path, 'is_junction', lambda: False)() or path.resolve().parent != directory:
                raise ValueError('下载文件不能是链接或位于用例目录之外')
            if path.is_file() and path.suffix.lower() not in {'.crdownload', '.tmp'}:
                files.append(path)
        if len(files) > 1:
            raise ValueError('一次操作产生多份下载，无法唯一确认产物')
        if files:
            path = files[0]
            break
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise DownloadTimeoutError('未观察到完成的下载；触发动作已执行，请依据当前现场记录结果')
        time.sleep(min(.05, remaining))
    value = _summarize(path)
    evidence = directory / ('download-' + uuid4().hex + '.json')
    write_json({'command': ['download', selector], 'file_ref': str(path), **value}, evidence)
    public = {**value}
    if 'entries' in public:
        public['entries'] = list(public['entries'])
    maximum = min(budget, 6000)
    truncated = bool(value.get('preview_truncated') or value.get('entries_truncated'))
    output = json.dumps(public, ensure_ascii=False)
    while len(output) > maximum:
        truncated = True
        if public.get('preview'):
            public['preview'] = public['preview'][:max(0, len(public['preview']) - (len(output) - maximum))]
            public['preview_truncated'] = True
        elif public.get('entries'):
            public['entries'].pop()
            public['entries_truncated'] = True
        elif public.get('csv_header'):
            public.pop('csv_header')
            public['csv_header_truncated'] = True
        else:
            raise ValueError('文件元数据超过观察预算，完整内容已留证')
        output = json.dumps(public, ensure_ascii=False)
    return {'output': output, 'truncated': truncated, 'file_ref': str(path), 'evidence_ref': str(evidence)}
