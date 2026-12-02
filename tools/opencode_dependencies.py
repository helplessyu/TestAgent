"""Versioned tool dependencies; case tools and credentials never enter the cache."""
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import time
from contextlib import contextmanager
from pathlib import Path

from exceptions import IntegrationError
from runtime.state_store import write_json


PROJECT_DEPENDENCIES = Path(__file__).resolve().parents[1] / '.opencode'
CACHE_ROOT = Path(__file__).resolve().parents[1] / '.runs/opencode-dependencies'
PLUGIN = '@opencode-ai/plugin'
_VERSIONS = {}


def _run(command, **options):
    return subprocess.run(command, check=True, capture_output=True, text=True, encoding='utf-8', errors='replace',
                          creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
                          **options)


def _version(executable, modified, size, timeout):
    key = executable, modified, size
    if key in _VERSIONS:
        return _VERSIONS[key]
    value = _run([executable, '--version'], timeout=min(15, timeout)).stdout.strip()
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-[\w.-]+)?', value):
        raise ValueError('Invalid OpenCode version')
    _VERSIONS[key] = value
    return value


def _read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _valid_install(directory, version):
    try:
        manifest = _read(directory / 'package.json')
        packages = _read(directory / 'package-lock.json')['packages']
        if (manifest.get('dependencies') != {PLUGIN: version}
                or packages[''].get('dependencies') != {PLUGIN: version}
                or packages['node_modules/' + PLUGIN]['version'] != version):
            return False
        for name, package in packages.items():
            if not name or package.get('optional'):
                continue
            if _read(directory / name / 'package.json').get('version') != package['version']:
                return False
        return all((directory / 'node_modules' / PLUGIN / 'dist' / name).is_file()
                   for name in ('index.js', 'tool.js'))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return False


def _remaining(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise TimeoutError('OpenCode dependency preparation timed out')
    return remaining


@contextmanager
def _cache_lock(path, deadline):
    with path.open('a+b') as stream:
        # Windows permits locking beyond EOF; writing a sentinel before locking races with other owners.
        while True:
            _remaining(deadline)
            stream.seek(0)
            try:
                if os.name == 'nt':
                    import msvcrt
                    msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.monotonic() >= deadline:
                    raise TimeoutError('OpenCode dependency cache is busy') from None
                time.sleep(min(0.1, _remaining(deadline)))
        try:
            yield
        finally:
            stream.seek(0)
            if os.name == 'nt':
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def _install(directory, version, timeout):
    write_json({'dependencies': {PLUGIN: version}}, directory / 'package.json')
    npm = shutil.which('npm')
    if not npm:
        raise OSError('npm is required to initialize OpenCode dependencies')
    if os.name == 'nt':
        node = shutil.which('node')
        cli = Path(npm).parent / 'node_modules/npm/bin/npm-cli.js'
        if not node or not cli.is_file():
            raise OSError('Native npm entrypoint is unavailable')
        command = [node, str(cli)]
    else:
        command = [npm]
    _run([*command, 'install', '--ignore-scripts', '--no-audit', '--no-fund', '--package-lock=true'],
         cwd=directory, timeout=min(180, timeout))


def _link(source, target, timeout):
    if os.name == 'nt':
        node = shutil.which('node')
        if not node:
            raise OSError('Node is unavailable for directory junctions')
        _run([node, '-e', "require('fs').symlinkSync(process.argv[1], process.argv[2], 'junction')",
              str(source), str(target)], timeout=min(15, timeout))
    else:
        target.symlink_to(source, target_is_directory=True)


def prepare_dependencies(directory, executable, *, timeout=180):
    started = time.monotonic()
    try:
        return _prepare(Path(directory), executable, started, started + timeout)
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        raise IntegrationError('OpenCode', 'TIMEOUT_OR_CANCELLED') from error
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        raise IntegrationError('OpenCode', 'DEPENDENCY_PREPARATION_FAILED') from error


def _prepare(directory, executable, started, deadline):
    binary = Path(executable)
    stat = binary.stat()
    version = _version(str(binary), stat.st_mtime_ns, stat.st_size, _remaining(deadline))
    seed = PROJECT_DEPENDENCIES
    try:
        lock = _read(seed / 'package-lock.json')
        seed_hash = _digest(seed / 'package-lock.json') if lock['packages'][''][
            'dependencies'] == {PLUGIN: version} else ''
    except (OSError, ValueError, KeyError, TypeError):
        seed_hash = ''
    identity = '\n'.join((version, os.name, platform.machine(), seed_hash))
    key = version + '-' + hashlib.sha256(identity.encode()).hexdigest()[:16]
    CACHE_ROOT.mkdir(parents=True, exist_ok=True)
    cache = CACHE_ROOT / key
    with _cache_lock(CACHE_ROOT / (key + '.lock'), deadline):
        try:
            ready = _read(cache / 'ready.json')
            hit = (ready == {'version': version, 'lock_sha256': _digest(cache / 'package-lock.json')}
                   and _valid_install(cache, version))
        except (OSError, ValueError):
            hit = False
        if not hit:
            _remaining(deadline)
            if cache.exists():
                if cache.resolve().parent != CACHE_ROOT.resolve():
                    raise ValueError('Dependency cache escaped its root')
                shutil.rmtree(cache)
            cache.mkdir()
            if seed_hash and _valid_install(seed, version):
                for name in ('package.json', 'package-lock.json'):
                    shutil.copyfile(seed / name, cache / name)
                shutil.copytree(seed / 'node_modules', cache / 'node_modules')
            else:
                _install(cache, version, _remaining(deadline))
            if not _valid_install(cache, version):
                raise ValueError('Incomplete OpenCode dependencies')
            write_json({'version': version, 'lock_sha256': _digest(cache / 'package-lock.json')},
                       cache / 'ready.json')
        _remaining(deadline)
        local = directory / '.opencode'
        local.mkdir(parents=True, exist_ok=True)
        target = local / 'node_modules'
        strategy = 'junction' if os.name == 'nt' else 'symlink'
        if target.exists() or target.is_symlink():
            if target.resolve() != (cache / 'node_modules').resolve():
                if not _valid_install(local, version) or _digest(local / 'package-lock.json') != _digest(
                        cache / 'package-lock.json'):
                    raise ValueError('Conflicting case dependencies')
                strategy = 'copy'
        else:
            try:
                _link((cache / 'node_modules').resolve(), target.resolve(), _remaining(deadline))
            except (TimeoutError, subprocess.TimeoutExpired):
                raise
            except (OSError, subprocess.SubprocessError):
                if target.exists() or target.is_symlink():
                    raise
                shutil.copytree(cache / 'node_modules', target)
                strategy = 'copy'
        _remaining(deadline)
        for name in ('package.json', 'package-lock.json'):
            shutil.copyfile(cache / name, local / name)
        info = {'version': version, 'cache_directory': str(cache.resolve()), 'cache_hit': hit,
                'lock_sha256': _digest(cache / 'package-lock.json'), 'strategy': strategy,
                'duration_seconds': round(time.monotonic() - started, 3)}
        write_json(info, directory / 'dependency-runtime.json')
        return info
