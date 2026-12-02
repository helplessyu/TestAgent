"""命令行参数、输入路径检查及产物路径生成。"""

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence
from uuid import uuid4

from config import load_config


@dataclass(frozen=True)
class RunOptions:
    source: Path
    output: Path
    limit: Optional[int] = None
    runtime: Optional[Path] = None
    debug: bool = True  # DEBUG_TRACE: 交付时 --no-debug 关闭。
    browser_backend: str = "agent-browser"
    headed: bool = False
    plan_only: bool = False
    workers: int = 1
    worker_accounts: Path = Path('.runs/worker-accounts.json')
    resume: Optional[Path] = None

    def evidence_dir(self) -> Path:
        return self.output.parent / "evidence" / str(uuid4())


def parse_options(argv: Optional[Sequence[str]] = None) -> RunOptions:
    config = load_config()
    parser = argparse.ArgumentParser(description="读取场景 Markdown，评估、准备数据、执行网页测试并清理")
    parser.add_argument(
        "source", type=Path, nargs="?", default=config.scenarios_dir,
        help="单个场景 Markdown 或场景目录（默认：项目 data 目录，递归读取）",
    )
    parser.add_argument("--output", type=Path, help="JSON 报告或场景计划路径")
    parser.add_argument('--resume', type=Path, help='沿用已结束用例的 PASS/FAIL；先清理旧归属，再重跑未完成用例')
    parser.add_argument('--plan-only', action='store_true', help='分析单份 Markdown 并输出场景计划')
    parser.add_argument("--limit", type=int, help="本轮最多处理的用例数，用于小批量联调")
    parser.add_argument("--runtime", type=Path, help="直接测试配置（可选；默认读取 .env 的 E2E_*）")
    parser.add_argument("--debug", action=argparse.BooleanOptionalAction, default=True,
                        help="DEBUG_TRACE：详细调试默认开启；--no-debug 关闭 Prompt、模型及工具轨迹")  # DEBUG_TRACE
    parser.add_argument("--browser-backend", choices=("testerarmy", "agent-browser"),
                        default="agent-browser", help="测试执行后端（默认 OpenCode＋现成 agent-browser skill）")
    parser.add_argument("--headed", "--head", action="store_true",
                        help="Show browser windows while the agent runs")
    parser.add_argument('--workers', type=int, default=1, help='同时执行的 Markdown 文档数量，默认 1')
    parser.add_argument('--worker-accounts', type=Path, default=Path('.runs/worker-accounts.json'),
                        help='独立测试账号及专属项目配置，默认 .runs/worker-accounts.json')
    args = parser.parse_args(argv)
    if args.resume and args.plan_only:
        parser.error('--resume 不能与 --plan-only 一起使用')
    if args.resume and not args.resume.resolve().with_suffix('.checkpoints').is_dir():
        parser.error('--resume 对应的断点目录不存在')
    if args.workers < 1:
        parser.error('--workers 必须大于零')
    if args.workers > 1 and (args.plan_only or args.browser_backend != 'agent-browser'):
        parser.error('--workers 大于 1 需要使用 agent-browser 执行场景')
    if not args.source.exists():
        parser.error("输入路径不存在")
    if args.plan_only and (not args.source.is_file() or args.source.suffix.lower() != '.md'):
        parser.error('--plan-only 需要指定一份 Markdown 文件')
    if args.plan_only and args.output is not None and args.output.suffix != '.json':
        parser.error('--plan-only 的输出路径必须以 .json 结尾')
    if args.limit is not None and args.limit <= 0:
        parser.error("--limit 必须大于零")
    if args.source.is_dir() and not any(args.source.rglob("*.md")):
        parser.error("输入目录中没有 Markdown 文件")
    filename = 'scenario-plan.json' if args.plan_only else 'report.json'
    output = (args.output or args.resume or config.artifacts_dir / str(uuid4()) / filename).resolve()
    return RunOptions(args.source, output, args.limit, args.runtime, args.debug,
                      args.browser_backend, args.headed,
                      args.plan_only, args.workers, args.worker_accounts,
                      args.resume.resolve() if args.resume else None)
