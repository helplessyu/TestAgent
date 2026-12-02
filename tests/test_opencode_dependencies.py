import json
import shutil
import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from config import OpenCodeConfig
from exceptions import IntegrationError
from tools import opencode_dependencies as dependencies
from tools.opencode_process import OpenCodeProcess


def installed(directory, version):
    directory.mkdir(parents=True, exist_ok=True)
    manifest = {'dependencies': {'@opencode-ai/plugin': version}}
    lock = {'lockfileVersion': 3, 'packages': {
        '': manifest, 'node_modules/@opencode-ai/plugin': {'version': version},
        'node_modules/zod': {'version': '4.1.8'}}}
    (directory / 'package.json').write_text(json.dumps(manifest), encoding='utf-8')
    (directory / 'package-lock.json').write_text(json.dumps(lock), encoding='utf-8')
    for name, value in (('@opencode-ai/plugin', version), ('zod', '4.1.8')):
        package = directory / 'node_modules' / name
        package.mkdir(parents=True)
        (package / 'package.json').write_text(json.dumps({'version': value}), encoding='utf-8')
    plugin = directory / 'node_modules/@opencode-ai/plugin/dist'
    plugin.mkdir()
    (plugin / 'index.js').write_text('export * from "./tool.js";', encoding='utf-8')
    (plugin / 'tool.js').write_text('export const tool = x => x;', encoding='utf-8')


class DependencyTests(unittest.TestCase):
    def setUp(self):
        self.temporary = TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.addCleanup(patch.stopall)
        patch.object(dependencies, 'CACHE_ROOT', self.root / 'cache').start()
        patch.object(dependencies, 'PROJECT_DEPENDENCIES', self.root / 'project/.opencode').start()
        self.version = patch.object(dependencies, '_version', return_value='1.19.5').start()
        self.installs = []

        def install(directory, version, timeout):
            self.installs.append(version)
            time.sleep(0.05)
            installed(directory, version)
        patch.object(dependencies, '_install', side_effect=install).start()

    def prepare(self, name):
        directory = self.root / name
        (directory / '.opencode/tools').mkdir(parents=True)
        (directory / '.opencode/tools/case.ts').write_text(name, encoding='utf-8')
        return directory, dependencies.prepare_dependencies(directory, sys.executable)

    def test_hot_cases_reuse_dependencies_but_keep_tools_and_manifests_local(self):
        first, one = self.prepare('one')
        second, two = self.prepare('two')
        self.assertEqual(self.installs, ['1.19.5'])
        self.assertFalse(one['cache_hit'])
        self.assertTrue(two['cache_hit'])
        for directory in (first, second):
            self.assertEqual(json.loads((directory / '.opencode/package.json').read_text())['dependencies'],
                             {'@opencode-ai/plugin': '1.19.5'})
            self.assertTrue((directory / '.opencode/node_modules/zod/package.json').is_file())
        (first / '.opencode/package.json').write_text('{}', encoding='utf-8')
        self.assertIn('@opencode-ai/plugin', (second / '.opencode/package.json').read_text())
        self.assertEqual((second / '.opencode/tools/case.ts').read_text(), 'two')

    def test_three_concurrent_initializers_install_once(self):
        with ThreadPoolExecutor(max_workers=3) as pool:
            results = list(pool.map(self.prepare, ('one', 'two', 'three')))
        self.assertEqual(self.installs, ['1.19.5'])
        self.assertEqual(sum(not result['cache_hit'] for _, result in results), 1)

    def test_new_version_gets_distinct_dependency_tree(self):
        first, _ = self.prepare('one')
        self.version.return_value = '1.20.0'
        second, _ = self.prepare('two')
        for directory, version in ((first, '1.19.5'), (second, '1.20.0')):
            value = json.loads((directory / '.opencode/node_modules/@opencode-ai/plugin/package.json').read_text())
            self.assertEqual(value['version'], version)
        self.assertEqual(self.installs, ['1.19.5', '1.20.0'])

    def test_missing_transitive_package_rebuilds_cache_before_reuse(self):
        _, info = self.prepare('one')
        (Path(info['cache_directory']) / 'node_modules/zod/package.json').unlink()
        _, result = self.prepare('two')
        self.assertFalse(result['cache_hit'])
        self.assertEqual(self.installs, ['1.19.5', '1.19.5'])

    def test_changed_lockfile_is_not_accepted_as_a_ready_cache(self):
        _, info = self.prepare('one')
        lock = Path(info['cache_directory']) / 'package-lock.json'
        lock.write_text('{}', encoding='utf-8')
        self.prepare('two')
        self.assertEqual(self.installs, ['1.19.5', '1.19.5'])

    def test_existing_project_install_can_seed_cache_without_reinstalling(self):
        installed(dependencies.PROJECT_DEPENDENCIES, '1.19.5')
        directory, _ = self.prepare('one')
        self.assertEqual(self.installs, [])
        self.assertTrue((directory / '.opencode/node_modules/zod/package.json').is_file())

    def test_failed_install_is_not_published_and_next_attempt_recovers(self):
        with patch.object(dependencies, '_install', side_effect=OSError('interrupted')):
            with self.assertRaisesRegex(IntegrationError, 'DEPENDENCY_PREPARATION_FAILED'):
                self.prepare('one')
        _, result = self.prepare('two')
        self.assertFalse(result['cache_hit'])
        self.assertEqual(self.installs, ['1.19.5'])

    def test_link_failure_copies_dependencies(self):
        with patch.object(dependencies, '_link', side_effect=OSError('link unavailable')):
            directory, info = self.prepare('one')
        self.assertEqual(info['strategy'], 'copy')
        self.assertFalse((directory / '.opencode/node_modules').is_symlink())
        self.assertTrue((directory / '.opencode/node_modules/zod/package.json').is_file())

    def test_link_timeout_does_not_start_copy_fallback(self):
        with patch.object(dependencies, '_link', side_effect=TimeoutError('phase expired')):
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                self.prepare('expired')
        self.assertFalse((self.root / 'expired/.opencode/node_modules').exists())

    def test_removing_case_directory_does_not_remove_shared_dependencies(self):
        directory, info = self.prepare('one')
        shutil.rmtree(directory)
        self.assertTrue((Path(info['cache_directory']) / 'node_modules/zod/package.json').is_file())

    def test_busy_cache_lock_obeys_phase_budget(self):
        _, info = self.prepare('one')
        lock = Path(info['cache_directory']).with_suffix('.lock')
        with dependencies._cache_lock(lock, time.monotonic() + 5):
            started = time.monotonic()
            with self.assertRaisesRegex(IntegrationError, 'TIMEOUT_OR_CANCELLED'):
                dependencies.prepare_dependencies(self.root / 'blocked', sys.executable, timeout=0.05)
            self.assertLess(time.monotonic() - started, 0.5)

    def test_repeated_ui_phases_reuse_the_same_staged_dependencies(self):
        directory, one = self.prepare('one')
        two = dependencies.prepare_dependencies(directory, sys.executable)
        self.assertEqual(self.installs, ['1.19.5'])
        self.assertEqual(one['cache_directory'], two['cache_directory'])
        self.assertTrue(two['cache_hit'])

    def test_common_agent_launch_has_dependencies_before_child_starts(self):
        process = OpenCodeProcess()
        process.config = OpenCodeConfig(timeout=10)
        directory = self.root / 'agent'
        directory.mkdir()
        script = ('import json,pathlib;print(json.loads(pathlib.Path('
                  '".opencode/node_modules/@opencode-ai/plugin/package.json").read_text())["version"])')
        with patch.object(process, '_command', return_value=[sys.executable, '-c', script]):
            stdout, _, code = process._execute('case input', directory, {'*': 'deny'}, {})
        self.assertEqual(code, 0)
        self.assertEqual(stdout.strip(), '1.19.5')
        self.assertTrue((directory / 'dependency-runtime.json').is_file())


if __name__ == '__main__':
    unittest.main()
