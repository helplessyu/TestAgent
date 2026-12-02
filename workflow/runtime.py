"""Private per-run dependencies and resource handles; never serialized into State."""
import json
from dataclasses import dataclass

from contracts.data_plan import plan_hash
from runtime.state_store import JsonRunStore
from schemas import RunContext


@dataclass
class RunServices:
    assessor: object
    data_agent: object
    browser: object
    store: JsonRunStore
    run_id: str
    expected_source_hash: str = None
    trace: object = None  # DEBUG_TRACE: 私有句柄，不序列化到 State。
    scope: object = None
    resource_plan: dict | None = None

    def __post_init__(self):
        self.context = None
        self.case = None
        self.prepared = None
        self.frozen_pair = None
        self.setup_attempted = False
        self.browser_attempted = False
        self.cleaned = False
        self.record = {'schema_version': 1, 'run_id': self.run_id, 'source_hash': None,
                       'case_id': None, 'setup_attempted': False, 'browser_attempted': False,
                       'plan_ref': None, 'cleanup': None}
        self.store.create_record(self.record)

    def bind_input(self, selected, source_hash):
        self.case = selected
        self.context = RunContext(self.run_id, selected.case_id, self.store.directory, source_hash,
                                  self.scope.lease_id if self.scope else None,
                                  self.resource_plan)
        self.record.update(case_id=selected.case_id, source_hash=source_hash)
        self.persist()
        if self.scope is not None:
            self.scope.open_case(self.context)

    def persist(self):
        self.store.write('run-record.json', self.record)

    def register_setup(self, frozen):
        self.record.update(setup_attempted=True, plan_ref=str(self.store.path('data-plan.json')),
                           frozen_plan_hash=plan_hash(frozen))
        self.persist()  # No external write if intent persistence fails.
        self.setup_attempted = True

    def register_browser(self):
        self.record['browser_attempted'] = True
        self.persist()
        self.browser_attempted = True

    def browser_stopped(self):
        path = self.store.path('planning-browser.json')
        if path.is_file():
            record = json.loads(path.read_text(encoding='utf-8'))
            if record.get('run_id') != self.run_id or record.get('worker_stopped') is not True:
                return False
        if not self.browser_attempted:
            return True
        stop = getattr(self.browser, 'stop', None)
        return callable(stop) and stop(self.context) is True

    def ui_cleanup(self):
        if not self.browser_attempted:
            return 'NOT_REQUIRED'
        path = self.store.path('browser-cleanup.json')
        if not path.is_file():
            return 'DIRTY'
        data = json.loads(path.read_text(encoding='utf-8'))
        if data.get('run_id') != self.run_id or data.get('case_id') != self.context.case_id:
            return 'DIRTY'
        return data.get('cleanup_status') if data.get('cleanup_status') in {'CLEAN', 'NOT_REQUIRED'} else 'DIRTY'
