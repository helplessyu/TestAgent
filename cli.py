"""Separate command contracts for preprocessing, resource service and stage④."""
import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Optional, Sequence, Union
from uuid import uuid4

from config import load_config


@dataclass(frozen=True)
class PreprocessOptions:
    source: Path
    output: Path
    limit: Optional[int] = None
    runtime: Optional[Path] = None
    conflict_report: bool = False
    command: str = 'preprocess'
    resume: bool = False
    max_group_size: Optional[int] = None


@dataclass(frozen=True)
class ServeOptions:
    source: Path
    state_dir: Path
    runtime: Optional[Path] = None
    port: int = 8765
    command: str = 'serve'


@dataclass(frozen=True)
class ExecuteOptions:
    source: Path
    output: Path
    runtime: Optional[Path] = None
    workers: int = 1
    headed: bool = False
    command: str = 'execute'


def parse_options(argv: Optional[Sequence[str]] = None) -> Union[PreprocessOptions, ServeOptions, ExecuteOptions]:
    config = load_config()
    parser = argparse.ArgumentParser(description='E2E: preprocess → serve → execute')
    commands = parser.add_subparsers(dest='command', required=True)
    preprocess = commands.add_parser('preprocess', help='顺序分析文档，生成并校验私有计划')
    preprocess.add_argument('source', type=Path, nargs='?', default=config.scenarios_dir)
    preprocess.add_argument('--output', type=Path, help='预处理产物目录')
    preprocess.add_argument('--resume', action='store_true', help='从指定输出目录的计划断点继续')
    preprocess.add_argument('--max-group-size', type=int, help='每个共享造数组的文档上限，运行中可修改输出目录的 max-group-size.txt')
    preprocess.add_argument('--limit', type=int, help='最多包含的用例数')
    preprocess.add_argument('--conflict-report', action='store_true', help='输出冲突报告后结束，不申请资源或执行④')
    serve = commands.add_parser('serve', help='私有持有SQL，提供资源申请与清理接口')
    serve.add_argument('source', type=Path, help='preprocess-plan.json')
    serve.add_argument('--port', type=int, default=8765)
    serve.add_argument('--state-dir', type=Path)
    execute = commands.add_parser('execute', help='申请资源并复用现有浏览器核心执行④')
    execute.add_argument('source', type=Path, help='资源服务私有 connection.json')
    execute.add_argument('--output', type=Path)
    execute.add_argument('--workers', type=int, default=1)
    execute.add_argument('--headed', action='store_true')
    for command in (preprocess, serve, execute):
        command.add_argument('--runtime', type=Path)
    args = parser.parse_args(argv)
    source = args.source.resolve()
    if args.command == 'preprocess':
        if not source.exists() or source.is_dir() and not any(source.rglob('*.md')):
            parser.error('场景路径不存在或目录中没有Markdown文件')
        if args.max_group_size is not None and args.max_group_size < 1:
            parser.error('--max-group-size 必须为正整数')
        if args.limit is not None and args.limit <= 0:
            parser.error('--limit 必须大于零')
        if args.output is not None and (args.output.suffix.lower() == '.json' or args.output.is_file()):
            parser.error('preprocess --output 应传目录路径，不能传JSON文件路径')
        if args.resume and (not args.output or not (args.output / 'preprocess-plan.json').is_file()):
            parser.error('--resume 需要 --output 指向已有预处理计划的目录')
        output = (args.output or config.artifacts_dir / str(uuid4())) / 'preprocess-plan.json'
        return PreprocessOptions(source, output.resolve(), args.limit, args.runtime, args.conflict_report,
                                 resume=args.resume, max_group_size=args.max_group_size)
    if not source.is_file():
        parser.error('计划或连接文件不存在')
    if args.command == 'serve':
        if not 0 <= args.port <= 65535:
            parser.error('--port 必须在0至65535之间')
        return ServeOptions(source, (args.state_dir or source.parent / 'resource-service').resolve(), args.runtime, args.port)
    if args.workers < 1:
        parser.error('workers必须为正数')
    output = args.output or config.artifacts_dir / str(uuid4()) / 'report.json'
    return ExecuteOptions(source, output.resolve(), args.runtime, args.workers, args.headed)
