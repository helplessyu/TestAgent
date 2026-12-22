"""模块间传递的数据；不在这里定义业务判断规则。"""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Tuple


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
class RunContext:
    """
    本次执行的身份和存储位置：本轮运行编号、用例编号、截图目录
    """
    run_id: str
    case_id: str
    evidence_dir: Path
    source_hash: Optional[str] = None
    lease_id: Optional[str] = None
    group_member: bool = False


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
