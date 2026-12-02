"""项目路径配置；模型、工具及分流策略后续接入。"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class Config:
    scenarios_dir: Path
    artifacts_dir: Path


def load_config() -> Config:
    project_root = Path(__file__).resolve().parent
    return Config(
        scenarios_dir=project_root / "data",
        artifacts_dir=project_root / "artifacts",
    )


@dataclass(frozen=True)
class DeepSeekConfig:
    api_key: str = field(default="", repr=False)
    base_url: str = "https://api.deepseek.com"
    model: str = "deepseek-flash"
    timeout: float = 120


@dataclass(frozen=True)
class Chat2DBConfig:
    base_url: str = "http://127.0.0.1:10825"
    data_source_id: Optional[int] = None
    database_name: str = ""
    schema_name: str = "public"
    token: str = field(default="", repr=False)
    cookie: str = field(default="", repr=False)
    timeout: float = 120


@dataclass(frozen=True)
class OpenCodeConfig:
    executable: str = "opencode"
    model: str = ""
    timeout: float = 180


def load_opencode_config() -> OpenCodeConfig:
    values = _settings()
    config = OpenCodeConfig(
        executable=values.get("OPENCODE_EXECUTABLE", "opencode"),
        model=values.get("OPENCODE_MODEL", ""),
        timeout=float(values.get("OPENCODE_TIMEOUT", "180")),
    )
    if not config.executable.strip() or not 1 <= config.timeout <= 1800:
        raise ValueError("OpenCode 可执行文件不能为空，超时范围为 1–1800 秒")
    return config


def _settings() -> dict:
    """仅读取项目 .env；环境变量优先，不执行文件内容或变量替换。"""
    values = {}
    path = Path(__file__).resolve().parent / ".env"
    if path.exists():
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            key, separator, value = line.partition("=")
            if not separator or not key.strip().isidentifier():
                raise ValueError(".env 第 {} 行不是 KEY=VALUE 格式".format(number))
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            values[key.strip()] = value
    values.update(os.environ)
    return values


def load_deepseek_config() -> DeepSeekConfig:
    values = _settings()
    return DeepSeekConfig(
        api_key=values.get("DEEPSEEK_API_KEY", ""),
        base_url=values.get("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
        model=values.get("DEEPSEEK_MODEL", "deepseek-flash"),
        timeout=float(values.get("DEEPSEEK_TIMEOUT", "120")),
    )


def load_chat2db_config() -> Chat2DBConfig:
    values = _settings()
    raw_id = values.get("CHAT2DB_DATASOURCE_ID", "")
    return Chat2DBConfig(
        base_url=values.get("CHAT2DB_BASE_URL", "http://127.0.0.1:10825"),
        data_source_id=int(raw_id) if raw_id else None,
        database_name=values.get("CHAT2DB_DATABASE_NAME", ""),
        schema_name=values.get("CHAT2DB_SCHEMA_NAME", "public"),
        token=values.get("CHAT2DB_TOKEN", ""),
        cookie=values.get("CHAT2DB_COOKIE", ""),
        timeout=float(values.get("CHAT2DB_TIMEOUT", "120")),
    )


@dataclass(frozen=True)
class BrowserConfig:
    max_turns: int = 40
    timeout: float = 600
    command_timeout: float = 30
    snapshot_chars: int = 24000


def load_browser_config() -> BrowserConfig:
    values = _settings()
    config = BrowserConfig(
        max_turns=int(values.get("BROWSER_MAX_TURNS", "40")),
        timeout=float(values.get("BROWSER_TIMEOUT", "600")),
        command_timeout=float(values.get("BROWSER_COMMAND_TIMEOUT", "30")),
        snapshot_chars=int(values.get("BROWSER_SNAPSHOT_CHARS", "24000")),
    )
    if (not 1 <= config.max_turns <= 200 or not 1 <= config.timeout <= 7200
            or not 1 <= config.command_timeout <= 120 or not 1000 <= config.snapshot_chars <= 100000):
        raise ValueError("浏览器预算无效：轮数 1–200，时长 1–7200 秒，命令 1–120 秒，快照 1000–100000 字符")
    return config
