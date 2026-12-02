"""Atomic JSON records; complete-case recovery is managed by case_checkpoint."""

import json
import os
from pathlib import Path
from time import sleep
from uuid import uuid4

class JsonRunStore:
    def __init__(self, directory: Path):
        self.directory = Path(directory).resolve()
        self.directory.mkdir(parents=True, exist_ok=True)

    def path(self, name: str) -> Path:
        if Path(name).name != name or not name.endswith('.json'):
            raise ValueError('A record name must be a local JSON filename')
        return self.directory / name

    def write(self, name: str, value) -> str:
        target = self.path(name)
        temporary = target.with_name(target.name + '.' + str(uuid4()) + '.tmp')
        try:
            with temporary.open('x', encoding='utf-8') as stream:
                json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
                stream.write('\n')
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

    def create_record(self, record) -> None:
        with self.path('run-record.json').open('x', encoding='utf-8') as stream:
            json.dump(record, stream, ensure_ascii=False, indent=2, allow_nan=False)
            stream.flush()
            os.fsync(stream.fileno())

    def read(self, name):
        return json.loads(self.path(name).read_text(encoding='utf-8'))

    def save_state(self, state):
        self.write('state.json', state)


def write_json(value, output: Path) -> str:
    output = Path(output)
    return JsonRunStore(output.parent).write(output.name, value)
