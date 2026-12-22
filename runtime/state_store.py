"""Atomic persistence for plans, reports and browser evidence."""
import json
import os
from pathlib import Path
from time import sleep
from uuid import uuid4


def write_json(value, output: Path) -> str:
    target = Path(output)
    if not target.name.endswith('.json'):
        raise ValueError('Record must be a JSON file')
    return write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n', target)


def write_text(value: str, output: Path) -> str:
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + '.' + str(uuid4()) + '.tmp')
    try:
        with temporary.open('x', encoding='utf-8') as stream:
            stream.write(value)
            stream.flush()
            os.fsync(stream.fileno())
        for delay in (0.02, 0.05, 0.1, None):
            try:
                os.replace(temporary, target)
                break
            except PermissionError as error:
                if delay is None or getattr(error, 'winerror', None) not in (5, 32, 33):
                    raise
                sleep(delay)
    finally:
        temporary.unlink(missing_ok=True)
    return str(target)
