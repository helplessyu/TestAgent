"""读取当前 scenarios 目录的 Markdown 格式，保留步骤和预期原文。"""

import hashlib
import re
from pathlib import Path

from schemas import ScenarioCase, ScenarioDocument


SCENARIO_ID = re.compile(r"^功能点编码\s*[:：]\s*([\w-]+)\s*$", re.MULTILINE)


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


def read_scenario(md_path: Path) -> ScenarioDocument:
    path = Path(md_path).resolve()
    raw = path.read_bytes()
    text = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    if re.search(r'^```e2e-resources\b', text, re.MULTILINE):
        raise ValueError('e2e-resources 声明已停用，请重新预处理文档')
    title = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    code = SCENARIO_ID.search(text)
    case_list = _section(text, "用例列表")
    if not title or not code or not case_list:
        raise ValueError("缺少场景标题、功能点编码或用例列表")

    preconditions = _section(text, "前置条件")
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
