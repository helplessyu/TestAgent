"""Validated directory removal on the host or in explicit container mounts."""
import json
import re
import shutil
import subprocess
from pathlib import Path

DIRECTORY_NAME = re.compile(r'[A-Za-z0-9_-]+')


def directory_target(root, name):
    source = Path(root)
    if source.is_symlink() or getattr(source, 'is_junction', lambda: False)():
        raise ValueError('存储根目录不能是链接')
    storage = source.resolve(strict=True)
    if not storage.is_dir() or storage.parent == storage or not isinstance(name, str) or not DIRECTORY_NAME.fullmatch(name):
        raise ValueError('文件目录归属或路径未通过核验')
    target = storage / name
    def inspect(path):
        if path.is_symlink() or getattr(path, 'is_junction', lambda: False)():
            raise ValueError('文件目录不能包含链接')
        if path.is_dir():
            for item in path.iterdir():
                inspect(item)
    inspect(target)
    if target.resolve().parent != storage or (target.exists() and not target.is_dir()):
        raise ValueError('文件目标必须是专用存储根下的目录')
    return target


def remove_directories(targets):
    for target in dict.fromkeys(targets):
        # Recheck after validation of the complete batch.
        directory_target(target.parent, target.name)
        if target.exists():
            shutil.rmtree(target)
        if target.exists():
            raise RuntimeError('OWNED_FILES_REMAIN')


def remove_container_directories(container, targets):
    if not isinstance(container, str) or not DIRECTORY_NAME.fullmatch(container):
        raise ValueError('应用存储容器名称无效')
    result = subprocess.run(['docker', 'inspect', container, '--format', '{{json .Mounts}}'],
                            check=True, capture_output=True, text=True, timeout=15)
    mounts = json.loads(result.stdout)
    if any(not any(m.get('Destination') == item['root'] and m.get('RW') is True for m in mounts) for item in targets):
        raise ValueError('图片存储必须是应用容器明确挂载的专用目录')
    script = Path(__file__).with_name('remove_media_dirs.js').read_text(encoding='utf-8')
    result = subprocess.run(['docker', 'exec', '-i', container, 'node', '-e', script],
                            input=json.dumps(targets), check=True, capture_output=True, text=True, timeout=30)
    if json.loads(result.stdout) != targets:
        raise RuntimeError('MEDIA_FILES_REMOVAL_NOT_VERIFIED')
