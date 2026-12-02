"""扫描输入文件，逐个解析场景，记录跳过原因和输入错误。"""

import re
from dataclasses import replace
from pathlib import Path
from typing import Iterator

from parsers.markdown_parser import read_scenario, read_scenario_prefix
from schemas import ScenarioDocument


class ScenarioSource:
    def __init__(self, source: Path, limit=None):
        self.source = Path(source)
        self.input_errors = []
        self.skipped_files = []
        self.limit = limit

    def __iter__(self) -> Iterator[ScenarioDocument]:
        remaining = self.limit
        for path in self.paths():
            if remaining is not None and remaining <= 0:
                break
            try:
                if self.source.is_dir() and not re.search(
                    r"^##\s+用例列表\s*$", path.read_text(encoding="utf-8-sig"), re.MULTILINE
                ):
                    self.skipped_files.append({
                        "source": str(path.resolve()),
                        "reason": "没有用例列表章节，按非场景文档跳过",
                    })
                    continue
                document = read_scenario(path)
            except (OSError, ValueError) as error:
                self.input_errors.append({"source": str(path.resolve()), "error": str(error)})
                continue
            if remaining is not None:
                document = replace(document, cases=document.cases[:remaining])
                remaining -= len(document.cases)
            yield document

    def paths(self):
        return sorted(self.source.rglob("*.md")) if self.source.is_dir() else [self.source]

    def read_prefix(self, path):
        try:
            prefix = read_scenario_prefix(path)
            if prefix is not None:
                return prefix
            if not self.source.is_dir():
                raise ValueError("缺少用例列表章节")
            self.skipped_files.append({"source": str(path.resolve()),
                                       "reason": "没有用例列表章节，按非场景文档跳过"})
        except (OSError, ValueError) as error:
            self.input_errors.append({"source": str(path.resolve()), "error": str(error)})
        return None
