"""Validate original expectation coverage and direct evidence, not agent confidence."""
import re
from pathlib import Path


def auxiliary_api(identity, grouped):
    path = ('/groups/' if grouped else '/documents/') + identity + '/'
    return {name: {'method': 'POST', 'url': path + name} for name in ('setup', 'teardown')}


def lease_unit(scenario):
    identity = scenario['document_id']
    if 'auxiliary_api' not in scenario:
        return False, identity
    api = scenario['auxiliary_api']
    group = re.fullmatch(r'/groups/([0-9a-f-]{36})/setup', api['setup']['url'])
    if group:
        identity = group[1]
    if api != auxiliary_api(identity, bool(group)):
        raise ValueError('辅助 API 必须为同一执行单位的本地 setup/teardown 接口')
    return bool(group), identity


class ContractError(ValueError):
    pass


def expectation_items(text: str) -> list[str]:
    """Keep continuation lines inside their numbered item."""
    lines = text.splitlines()
    markers = []
    for i, line in enumerate(lines):
        numbered = re.match(r'^(\s*)(\d+)[.、)）]\s*(\S.*)$', line)
        bullet = re.match(r'^(\s*)[-+*]\s+(\S.*)$', line)
        if numbered:
            markers.append((i, len(numbered.group(1)), 'number', int(numbered.group(2)), numbered.group(3)))
        elif bullet:
            markers.append((i, len(bullet.group(1)), 'bullet', None, bullet.group(2)))
    if not markers:
        content = [line for line in lines if line.strip()]
        if not content or '\n\n' in text.strip() or any(
                not line[:1].isspace() for line in content[1:]):
            raise ContractError('AMBIGUOUS_EXPECTATIONS')
        return [text.strip()]
    base_indent = min(marker[1] for marker in markers)
    starts = [marker for marker in markers if marker[1] == base_indent]
    if any(line.strip() for line in lines[:starts[0][0]]):
        raise ContractError('AMBIGUOUS_EXPECTATIONS')
    if len({marker[2] for marker in starts}) != 1:
        raise ContractError('AMBIGUOUS_EXPECTATIONS')
    if starts[0][2] == 'number' and [marker[3] for marker in starts] != list(range(1, len(starts) + 1)):
        raise ContractError('AMBIGUOUS_EXPECTATIONS')
    result = []
    for position, (line_index, _, _, _, content) in enumerate(starts):
        end = starts[position + 1][0] if position + 1 < len(starts) else len(lines)
        result.append('\n'.join([content, *lines[line_index + 1:end]]).strip())
    return result


def evidence_paths(values, directory):
    if not isinstance(values, (list, tuple)):
        raise ContractError('INVALID_EVIDENCE_LIST')
    root = Path(directory).resolve()
    accepted = []
    for value in values:
        if not isinstance(value, str):
            continue
        candidate = Path(value)
        candidate = (candidate if candidate.is_absolute() else root / candidate).resolve()
        if not candidate.is_relative_to(root) or not candidate.is_file():
            continue
        download = (candidate.parent == root / 'downloads'
                    and candidate.suffix.lower() in {'.csv', '.json', '.txt', '.zip', '.tgz', '.gz'})
        upload = candidate.parent.parent == root / 'uploads'
        if candidate.suffix.lower() not in {'.png', '.json', '.txt', '.webm', '.zip'} and not (download or upload):
            continue
        if candidate.stat().st_size or download or upload:
            accepted.append(str(candidate))
    return accepted


def validate_checks(case, result, directory):
    expected = expectation_items(case.expected)
    if result.status not in {'PASS', 'FAIL'}:
        raise ContractError('INVALID_TEST_STATUS')
    normalized = {}
    for position, raw in enumerate(result.checks, 1):
        if not isinstance(raw, dict):
            raise ContractError('INVALID_CHECK')
        index = raw.get('expectation_index', position)
        if type(index) is not int or index not in range(1, len(expected) + 1) or index in normalized:
            raise ContractError('INVALID_EXPECTATION_INDEX')
        declared = raw.get('status')
        if declared is None:
            if type(raw.get('passed')) is not bool:
                raise ContractError('INVALID_CHECK_STATUS')
            declared = 'PASS' if raw['passed'] else 'FAIL'
        if declared not in {'PASS', 'FAIL'}:
            raise ContractError('INVALID_CHECK_STATUS')
        basis = raw.get('basis', 'original_expected')
        confirmed = raw.get('confirmed', True)
        if basis == 'step_deviation' and type(confirmed) is bool:
            declared, confirmed = 'FAIL', False
        if type(confirmed) is not bool or (declared == 'PASS' and not confirmed):
            raise ContractError('INVALID_CHECK_CONFIRMATION')
        observed = raw.get('observed', raw.get('observation', ''))
        if not isinstance(observed, str) or not observed.strip():
            raise ContractError('MISSING_OBSERVATION')
        evidence = evidence_paths(raw.get('evidence_refs', raw.get('evidence', [])), directory)
        original = raw.get('expected')
        text_matches = original is None or (isinstance(original, str)
                                           and re.sub(r'^(?:\d+[.、)）]\s*|[-+*]\s+)', '', original.strip()) == expected[index - 1])
        if not evidence or not text_matches:
            declared = 'FAIL'
            if confirmed:
                observed = '证据缺失、越出本轮目录或预期内容不匹配；' + observed
            confirmed = False
        normalized[index] = {'expectation_index': index, 'status': declared,
                             'confirmed': confirmed,
                             'observed': observed, 'evidence_refs': evidence,
                             'expected': expected[index - 1], 'method': raw.get('method', ''),
                             'basis': basis,
                             'observation_ids': raw.get('observation_ids', [])}
    checks = [normalized.get(i, {'expectation_index': i, 'status': 'FAIL', 'confirmed': False,
                                'observed': '执行器未返回此项预期的核对结果', 'evidence_refs': []})
              for i in range(1, len(expected) + 1)]
    status = 'PASS' if result.status == 'PASS' and all(check['status'] == 'PASS' for check in checks) else 'FAIL'
    return status, checks
