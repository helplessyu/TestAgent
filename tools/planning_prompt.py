"""Data-planning instructions and prompt file loaders."""
import json
import re
from pathlib import Path

PROMPTS_DIR = Path(__file__).resolve().parents[1] / 'prompts'


def prompt_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(',', ':'))


def load_prompt(relative_path):
    return (PROMPTS_DIR / relative_path).read_text(encoding='utf-8').strip()


def load_prompt_sections(relative_path):
    sections, current, lines = {}, None, []
    for line in (PROMPTS_DIR / relative_path).read_text(encoding='utf-8').splitlines():
        match = re.fullmatch(r'\[([a-z0-9_]+)\]', line.strip())
        if match:
            if current is not None:
                sections[current] = '\n'.join(lines).strip()
            current, lines = match.group(1), []
        elif current is not None:
            lines.append(line)
    if current is not None:
        sections[current] = '\n'.join(lines).strip()
    return sections


def planning_prompt(request, context, target, board_target, *, browser_enabled=False, evidence=(), missing=None,
                    temporary_probes=False):
    sections = load_prompt_sections('sql_planning.txt')
    rules = (sections['common']
             + sections['temporary_probes' if temporary_probes else 'persistent_probes']
             + sections['output']
             + sections['stage2' if browser_enabled else 'stage1'])
    return rules + '\n' + prompt_json({'run_id': context.run_id, 'case_id': context.case_id,
        'source_hash': context.source_hash, 'request': request, 'board_target': board_target,
        'target': target, 'missing': missing, 'evidence': list(evidence)})
