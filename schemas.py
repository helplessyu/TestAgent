"""模块间传递的数据；不在这里定义业务判断规则。"""

from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Tuple


class Decision(str, Enum):
    YES = "YES"
    NO = "NO"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class ScenarioCase:
    case_id: str
    scenario_id: str
    name: str
    preconditions: str
    steps: str
    expected: str
    blocked_reason: Optional[str] = None


@dataclass(frozen=True)
class ScenarioDocument:
    source_path: str
    source_hash: str
    scenario_id: str
    title: str
    cases: Tuple[ScenarioCase, ...]


@dataclass(frozen=True)
class Assessment:
    """
    对某条用例的评估: 能否自动执行？是否需要数据库造数？
    """
    automation: Decision = Decision.UNKNOWN
    needs_db_data: Decision = Decision.UNKNOWN
    reason: str = ""
    data_requirements: str = ""
    model: Optional[str] = None
    usage: Optional[dict] = None


@dataclass(frozen=True)
class RunContext:
    """
    本次执行的身份和存储位置：本轮运行编号、用例编号、截图目录
    """
    run_id: str
    case_id: str
    evidence_dir: Path
    source_hash: Optional[str] = None
    lease_id: Optional[str] = None
    resource_plan: Optional[dict] = None


@dataclass(frozen=True)
class PreparedData:
    # 由 Chat2DB 适配器解释的引用；不把令牌或 SQL 放入公共报告。
    reference: str


@dataclass(frozen=True)
class BrowserResult:
    status: str
    observation: str = ""
    evidence: Tuple[str, ...] = ()
    checks: Tuple[dict, ...] = ()


@dataclass
class CaseResult:
    case: ScenarioCase
    run_id: str
    assessment: Assessment
    route: str = "PENDING"
    status: str = "FAIL"
    cleanup_status: str = "NOT_REQUIRED"
    browser_result: Optional[BrowserResult] = None
    error: Optional[str] = None
    cleanup_error: Optional[str] = None
    data_plan: Optional[dict] = None
    graph_state: Optional[dict] = None
    metrics: Optional[dict] = None
