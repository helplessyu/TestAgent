"""Durable complete-case prefixes; interrupted cases are cleaned and restarted."""
import hashlib
import json
import os
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from pathlib import Path
from uuid import UUID, uuid4

from parsers.markdown_parser import read_scenario
from runtime.state_store import write_json
from schemas import Assessment, BrowserResult, CaseResult, RunContext
from tools.data_control import DataControl
from tools.direct_environment import DirectEnvironment


def checkpoint_directory(options):
    return Path(options.resume or options.output).resolve().with_suffix('.checkpoints')


@contextmanager
def checkpoint_lock(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a+b') as stream:
        stream.seek(0, os.SEEK_END)
        if stream.tell() == 0:
            stream.write(b'0')
            stream.flush()
        stream.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise RuntimeError('断点仍被运行中的任务占用，不能恢复') from None
        try:
            yield
        finally:
            if os.name == 'nt':
                stream.seek(0)
                msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(stream, fcntl.LOCK_UN)


def database_identity(environment):
    value = json.loads(environment.query('SELECT data_control.parallel_identity()::text;'))
    return {key: value[key] for key in ('installation', 'database_oid')}


def start_batch_checkpoint(options, batch_id, environment):
    path = checkpoint_directory(options) / 'batch.json'
    if path.exists():
        previous = json.loads(path.read_text(encoding='utf-8'))
        if not options.resume or not previous.get('recovered'):
            raise ValueError('批次断点已存在，请先使用 --resume 恢复，或指定新的 --output')
    write_json({'id': batch_id, 'database': database_identity(environment)}, path)


class CaseCheckpoint:
    def __init__(self, document, options):
        self.document, self.options = document, options
        name = hashlib.sha256(str(Path(document.source_path).resolve()).encode()).hexdigest()
        self.path = checkpoint_directory(options) / (name + '.json')

    def __enter__(self):
        self.guard = checkpoint_lock(self.path.with_suffix('.lock'))
        self.guard.__enter__()
        try:
            if self.path.exists():
                if not self.options.resume:
                    raise ValueError('断点已存在，请使用 --resume 或指定新的 --output')
                self.data = json.loads(self.path.read_text(encoding='utf-8'))
                if self.data['source_hash'] != self.document.source_hash:
                    raise ValueError('原文已变化，不能沿用旧断点')
                ids = [item['case']['case_id'] for item in self.completed]
                if ids != [case.case_id for case in self.document.cases[:len(ids)]]:
                    raise ValueError('原文用例顺序与断点不一致')
            else:
                self.data = {'source_path': self.document.source_path, 'source_hash': self.document.source_hash,
                             'completed': [], 'pending': None, 'owners': {}}
                self.save()
            return self
        except BaseException:
            self.guard.__exit__(None, None, None)
            raise

    def __exit__(self, *args):
        return self.guard.__exit__(*args)

    @property
    def completed(self):
        return self.data['completed']

    @property
    def finished(self):
        return len(self.completed) == len(self.document.cases)

    def save(self):
        write_json(self.data, self.path)

    def track_owner(self, owner, directory):
        self.data['owners'][str(UUID(owner))] = str(Path(directory).resolve())
        self.save()

    def bind_scope(self, scope, environment=None):
        if environment is not None:
            self.data['database'] = database_identity(environment)
        scope.checkpoint = self
        self.track_owner(scope.record['run_id'], scope.record['artifacts_dir'])

    def begin(self, case, scope, directory):
        run_id = str(uuid4())
        owner = scope.lease_id or run_id
        if scope.lease_id is None:
            self.data['owners'][owner] = str(Path(directory).resolve())
        self.data['pending'] = {'case_id': case.case_id, 'run_id': run_id,
                                'owner': owner, 'artifacts_dir': str(Path(directory).resolve())}
        self.save()  # Intent must be durable before sandbox creation or browser actions.
        return run_id

    def commit(self, result, *, isolated=False):
        if result.status not in {'PASS', 'FAIL'}:
            return False
        if result.cleanup_status not in {'CLEAN', 'NOT_REQUIRED'} and not isolated:
            return False
        if result.case.case_id != self.document.cases[len(self.completed)].case_id:
            raise ValueError('只能按原文顺序提交已结束的用例断点')
        if isolated and self.data['pending'] is not None:
            self.data.setdefault('retained', []).append(self.data['pending'].copy())
        self.completed.append(asdict(result))
        self.data['pending'] = None
        self.save()
        return True

    def restored(self):
        for case, entry in zip(self.document.cases, self.completed):
            values = {key: value for key, value in entry.items() if key not in {'case', 'assessment', 'browser_result'}}
            browser = BrowserResult(**entry['browser_result']) if entry.get('browser_result') else None
            yield CaseResult(case, assessment=Assessment(**entry['assessment']), browser_result=browser, **values)


def recover_owner(environment, owner, directory, pending):
    owner = str(UUID(owner))
    saved = json.loads(environment.query("SELECT coalesce((SELECT json_build_object('status',result->>'status') "
                        f"FROM data_control.runs WHERE id='{owner}'::uuid),'{{}}'::json)::text;"))
    if not saved or saved.get('status') == 'CLEAN':
        return
    data_control = DataControl(environment, RunContext(owner, 'resume-cleanup', Path(directory)))
    data_control.quarantine('用例级断点恢复：封存中断运行后清理已登记资源')
    if pending and pending['owner'] == owner:
        root = Path(pending['artifacts_dir'])
        paths = [root / 'browser-state.json', *sorted(root.glob('opencode-*/browser-probe/browser-state.json'))]
        for path in paths:
            if not path.is_file():
                continue
            from tools.browser_evidence import AgentBrowserEvidence
            state = json.loads(path.read_text(encoding='utf-8'))
            if state.get('run_id') != pending['run_id']:
                raise ValueError('待恢复浏览器与用例归属不一致')
            browser = AgentBrowserEvidence(environment.ensure())
            browser.session, browser.started = state['session'], True
            browser.close()
    data_control._cleanup_files()
    result = json.loads(environment.query(f"SELECT data_control.cleanup_resources('{owner}'::uuid,NULL::uuid)::text;"))
    if result.get('status') != 'CLEAN' or result.get('remaining') != 0:
        raise RuntimeError('中断用例清理未通过，未启动重跑')


def recover_checkpoints(options):
    directory = checkpoint_directory(options)
    paths = sorted(path for path in directory.glob('*.json') if path.name != 'batch.json')
    batch_path = directory / 'batch.json'
    batch = json.loads(batch_path.read_text(encoding='utf-8')) if batch_path.exists() else None
    if not paths and batch is None:
        raise ValueError('没有可恢复的用例断点')
    with ExitStack() as stack:
        records = []
        for path in paths:
            stack.enter_context(checkpoint_lock(path.with_suffix('.lock')))
            data = json.loads(path.read_text(encoding='utf-8'))
            if read_scenario(Path(data['source_path'])).source_hash != data['source_hash']:
                raise ValueError('原文已变化，不能沿用旧断点')
            records.append((path, data))
        environment = DirectEnvironment(options.runtime)
        identity = database_identity(environment)
        if (batch and batch.get('database') != identity) or any(
                data.get('owners') and data.get('database') != identity for _, data in records):
            raise ValueError('断点与当前数据库身份不一致，未清理或重跑')
        owners = {owner for _, data in records for owner in data['owners']}
        active = set(json.loads(environment.query("SELECT coalesce(json_agg(id),'[]'::json)::text "
                                                  "FROM data_control.runs WHERE closed_at IS NULL;")))
        if not active <= owners:
            raise RuntimeError('存在不属于这些断点的活跃运行，未清理或重跑')
        lock = environment.resources.lock
        lock_value = None
        if lock.exists():
            value = json.loads(lock.read_text(encoding='utf-8'))
            if value.get('run_id') not in owners and (not batch or value.get('batch_id') != batch['id']):
                raise RuntimeError('应用锁不属于待恢复运行，未清理或重跑')
            lock_value = value
        for _, data in records:
            for owner, evidence in data['owners'].items():
                pending = next((item for item in [data['pending'], *data.get('retained', [])]
                                if item and item['owner'] == owner), None)
                recover_owner(environment, owner, evidence, pending)
        if batch:
            batches = json.loads(environment.query("SELECT coalesce(json_agg(id),'[]'::json)::text FROM data_control.parallel_batch;"))
            if batch['id'] in batches:
                environment.resources.parallel_batch(batch['id'], start=False)
        if lock_value is not None and lock.exists():
            if json.loads(lock.read_text(encoding='utf-8')) != lock_value:
                raise RuntimeError('应用锁归属已变化，未释放新的运行锁')
            lock.unlink()
        for path, data in records:
            data.update(owners={}, pending=None, retained=[], recovered=True)
            write_json(data, path)
        if batch:
            write_json({**batch, 'recovered': True}, batch_path)
