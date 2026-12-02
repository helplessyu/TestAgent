"""读取当前 scenarios 目录的 Markdown 格式，保留步骤和预期原文。"""

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from contracts.data_plan import unique_object
from schemas import ScenarioCase, ScenarioDocument


CASE_LIST = re.compile(r"^##[ \t]+用例列表[ \t]*$")
SCENARIO_ID = re.compile(r"^功能点编码\s*[:：]\s*([\w-]+)\s*$", re.MULTILINE)
RESOURCE_FENCE = re.compile(r"^```e2e-resources[ \t]*\n(.*?)^```[ \t]*$", re.MULTILINE | re.DOTALL)


@dataclass(frozen=True)
class ScenarioPrefix:
    path: Path
    version: tuple[int, ...]
    preconditions: str
    resources: dict | None
    scenario_id: str | None = None


def _version(stat):
    return stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns


def _preconditions(text):
    section = _section(text, "前置条件")
    blocks = list(RESOURCE_FENCE.finditer(section))
    if len(blocks) != len(re.findall(r"^```e2e-resources[ \t]*$", section, re.MULTILINE)) or len(blocks) > 1:
        raise ValueError("前置条件需要至多一个完整的 e2e-resources 块")
    if not blocks:
        return section, None
    block = blocks[0]
    resources = json.loads(block[1], object_pairs_hook=unique_object)
    if not isinstance(resources, dict):
        raise ValueError("e2e-resources 必须是 JSON 对象")
    return (section[:block.start()] + section[block.end():]).strip(), resources


def read_scenario_prefix(md_path: Path) -> ScenarioPrefix | None:
    """Read the header up to the case-list heading, without decoding case bodies."""
    path = Path(md_path).resolve()
    with path.open("rb") as stream:
        version = _version(os.fstat(stream.fileno()))
        lines = []
        for raw_line in stream:
            line = raw_line.decode("utf-8-sig" if not lines else "utf-8").rstrip("\r\n")
            if CASE_LIST.fullmatch(line):
                if _version(os.fstat(stream.fileno())) != version:
                    raise ValueError("Markdown 已变化")
                header = "\n".join(lines)
                preconditions, resources = _preconditions(header)
                code = SCENARIO_ID.search(header)
                return ScenarioPrefix(path, version, preconditions, resources, code[1] if code else None)
            lines.append(line)
    return None


def _section(text: str, title: str) -> str:
    """
    拿到某个章节标题下的正文
    """
    match = re.search(
        r"^##\s+" + re.escape(title) + r"\s*\n(.*?)(?=^##\s+|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return match.group(1).strip() if match else ""


def read_scenario(md_path: Path, *, prefix: ScenarioPrefix | None = None) -> ScenarioDocument:
    path = Path(md_path).resolve()
    with path.open("rb") as stream:
        if prefix is not None and (path != prefix.path or _version(os.fstat(stream.fileno())) != prefix.version):
            raise ValueError("Markdown 已变化，需重新绑定文档资源")
        raw = stream.read()
        if prefix is not None and _version(os.fstat(stream.fileno())) != prefix.version:
            raise ValueError("Markdown 已变化，需重新绑定文档资源")
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    title = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    code = SCENARIO_ID.search(text)
    case_list = _section(text, "用例列表")
    if not title or not code or not case_list:
        raise ValueError("缺少场景标题、功能点编码或用例列表")

    preconditions = prefix.preconditions if prefix is not None else _preconditions(text)[0]
    cases = []
    for index, match in enumerate(re.finditer(
        r"^###\s+([^\n]+)\n(.*?)(?=^###\s+|\Z)",
        case_list,
        re.MULTILINE | re.DOTALL,
    ), start=1):
        name, body = match.groups()
        parts = re.search(
            r"^步骤\s*[:：]\s*\n(.*?)^预期\s*[:：]\s*\n(.*)\Z",
            body,
            re.MULTILINE | re.DOTALL,
        )
        if not parts or not parts.group(1).strip() or not parts.group(2).strip():
            raise ValueError("用例 {} 缺少步骤或预期".format(index))
        blocked = re.search(r"^执行阻塞[ \t]*[:：][ \t]*(\S[^\n]*)$", body[:parts.start()], re.MULTILINE)
        cases.append(ScenarioCase(
            case_id="{}#{}".format(code.group(1), index),
            scenario_id=code.group(1),
            name=name.strip(),
            preconditions=preconditions,
            steps=parts.group(1).strip(),
            expected=parts.group(2).strip(),
            blocked_reason=blocked.group(1).strip() if blocked else None,
        ))
    if not cases:
        raise ValueError("用例列表中没有找到三级标题格式的用例")

    return ScenarioDocument(
        source_path=str(path),
        source_hash=hashlib.sha256(raw).hexdigest(),
        scenario_id=code.group(1),
        title=title.group(1).strip(),
        cases=tuple(cases),
    )
