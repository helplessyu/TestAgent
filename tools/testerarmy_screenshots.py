"""Bind native screenshot artifacts to this run and their stage captions."""
import json

from runtime.state_store import write_json


def collect_screenshots(directory, context, selected):
    identity = {'run_id': context.run_id, 'case_id': context.case_id, 'source_hash': context.source_hash}
    index = {**identity, 'screenshots': [], 'unavailable': []}
    manifest_path = directory / 'screenshots.json'
    try:
        manifest = json.loads(manifest_path.read_text(encoding='utf-8')) if manifest_path.is_file() else identity
        if any(manifest.get(key) != value for key, value in identity.items()):
            raise ValueError('SCREENSHOT_IDENTITY_MISMATCH')
        entries = manifest.get('screenshots', [])
        if not isinstance(entries, list):
            raise ValueError('SCREENSHOT_MANIFEST_INVALID')
        artifacts = [artifact for attempt in selected.get('attempts', [])
                     for artifact in attempt.get('artifacts', []) if artifact.get('kind') == 'screenshot']
        used = set()
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            if entry.get('status') == 'UNAVAILABLE':
                index['unavailable'].append(entry)
                continue
            artifact = next((item for item in artifacts if (
                entry.get('artifact_id') and item.get('id') == entry['artifact_id']) or (
                entry.get('native_path') and str(item.get('path', '')).replace('\\', '/').endswith(
                    '/' + str(entry['native_path']).replace('\\', '/')))), None)
            if artifact:
                photo = _photo(directory, artifact, entry)
                if photo:
                    index['screenshots'].append(photo)
                    used.add(artifact.get('id'))
        if selected.get('status') != 'passed':
            failure_ids = {attempt['failure'].get('screenshot') for attempt in selected.get('attempts', [])
                           if isinstance(attempt.get('failure'), dict)}
            for artifact in artifacts:
                if artifact.get('id') in failure_ids and artifact.get('id') not in used:
                    photo = _photo(directory, artifact, {'stage': 'failure', 'label': '失败现场（原生运行器）',
                                                       'note': '测试未完成或未通过时由原生运行器保留的页面截图。'})
                    if photo:
                        index['screenshots'].append(photo)
    except (OSError, ValueError, TypeError, AttributeError) as error:
        index['unavailable'].append({'label': '截图索引', 'reason': str(error) if isinstance(error, ValueError) else type(error).__name__})
    write_json(index, context.evidence_dir / 'screenshot-index.json')
    return index['screenshots']


def _photo(directory, artifact, entry):
    value = artifact.get('path')
    if not isinstance(value, str) or not value:
        return None
    root = (directory / 'output/results').resolve()
    if not root.is_relative_to(directory.resolve()):
        return None
    path = (root / value).resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != '.png' or not path.is_file():
        return None
    with path.open('rb') as stream:
        if stream.read(8) != b'\x89PNG\r\n\x1a\n':
            return None
    return {key: value for key, value in {**entry, 'path': str(path)}.items()
            if key in {'path', 'stage', 'label', 'note', 'captured_at', 'expectation_index', 'status'}}
