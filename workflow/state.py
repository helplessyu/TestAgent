"""The eight agreed state groups, serialized as ordinary JSON values."""
from pathlib import Path
from typing import Any, Literal, Optional
from typing_extensions import TypedDict, NotRequired

DecisionValue = Literal['YES', 'NO', 'UNKNOWN']
TestStatus = Literal['PASS', 'FAIL']
CleanupStatus = Literal['NOT_RUN', 'NOT_REQUIRED', 'CLEAN', 'DIRTY']


class RunState(TypedDict):
    schema_version: int
    run_id: str
    metrics: NotRequired[dict]


class CaseState(TypedDict):
    case_id: str
    scenario_id: str
    name: str
    preconditions: str
    steps: str
    expected: str
    blocked_reason: NotRequired[Optional[str]]


class InputState(TypedDict):
    source_path: str
    source_hash: Optional[str]
    case_index: int
    case: Optional[CaseState]


class DecisionState(TypedDict):
    automation: DecisionValue
    needs_data: DecisionValue
    reason: str
    data_requirements: list[str]
    tool_support: Literal['UNKNOWN', 'SUPPORTED', 'UNSUPPORTED']
    tool_support_reason: str


class DataResult(TypedDict):
    status: Literal['READY', 'FAIL']
    summary: str
    setup_sql: Optional[str]
    teardown_sql: Optional[str]
    plan_ref: Optional[str]
    test_data: dict[str, Any]
    cleanup_ref: Optional[str]


class CheckResult(TypedDict):
    expectation_index: int
    status: TestStatus
    confirmed: NotRequired[bool]
    observed: str
    evidence_refs: list[str]
    method: str
    basis: str
    observation_ids: list[str]


class TestResult(TypedDict):
    status: TestStatus
    checks: list[CheckResult]
    actions_ref: Optional[str]
    cleanup_ref: Optional[str]
    summary: str


class CleanupResult(TypedDict):
    sql: CleanupStatus
    ui: CleanupStatus
    details_ref: Optional[str]


class Issue(TypedDict):
    stage: str
    code: str
    message: str


class FinalResult(TypedDict):
    status: TestStatus
    summary: str


class E2EState(TypedDict):
    run: RunState
    input: InputState
    decision: Optional[DecisionState]
    data_result: Optional[DataResult]
    test_result: Optional[TestResult]
    cleanup_result: CleanupResult
    issues: list[Issue]
    final_result: Optional[FinalResult]


def initial_state(source_path: Path, case_index: int, run_id: str) -> E2EState:
    return {
        'run': {'schema_version': 1, 'run_id': run_id},
        'input': {'source_path': str(Path(source_path).resolve()), 'source_hash': None,
                  'case_index': case_index, 'case': None},
        'decision': None, 'data_result': None, 'test_result': None,
        'cleanup_result': {'sql': 'NOT_RUN', 'ui': 'NOT_RUN', 'details_ref': None},
        'issues': [], 'final_result': None,
    }


def issue(state, stage, code, message):
    return [*state['issues'], {'stage': stage, 'code': code, 'message': message}]
