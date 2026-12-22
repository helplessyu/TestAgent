"""Metadata-validated logical relations and reusable, reviewable inference results."""
from datetime import datetime, timezone
from hashlib import sha256
import json
import re

from runtime.state_store import write_json


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def literal(value):
    if value is None or value.lower() in {'null', 'default'}:
        return None
    value = re.sub(r'::(?:bigint|integer|int8|int4|numeric)$', '', value)
    number = re.fullmatch(r"\+?([0-9]+)|'([0-9]+)'", value)
    if number:
        return str(int(number[1] or number[2]))
    if value.startswith("'") and value.endswith("'"):
        return value[1:-1].replace("''", "'").casefold()
    return None


def validate_relation(item, catalog):
    """A structural check, never a claim that model semantics are proven."""
    try:
        source, target = catalog[item['table']], catalog[item['target_table']]
        if (item['table'], item['column']) == (item['target_table'], item['target_column']):
            return '同一列自指不是独立逻辑关联'
        column, key = source['columns'][item['column']], target['columns'][item['target_column']]
        if column['type'] != key['type'] or column.get('domain') != key.get('domain'):
            return '源列和目标列类型不一致'
        if [item['target_column']] not in target['unique_keys']:
            return '目标列不是有效的无条件单列主键或唯一键'
        if not isinstance(item.get('reason'), str) or not item['reason'].strip():
            return '缺少语义依据'
    except (KeyError, TypeError):
        return '源表、目标表或列不在数据库目录中'
    return None


def relation_candidates(catalog):
    candidates, named = [], []
    for table, info in sorted(catalog.items()):
        physical = {column for fk in info.get('foreign_keys', []) for column in fk['columns']}
        for column, spec in sorted(info.get('columns', {}).items()):
            if column in physical:
                continue
            matches = [dict(table=table, column=column, target_table=parent, target_column=key[0],
                            reason='类型及单列唯一键匹配的表名_列名规则', source='naming')
                       for parent, target in catalog.items() for key in {tuple(k) for k in target.get('unique_keys', [])}
                       if len(key) == 1 and column == parent + '_' + key[0]
                       and target['columns'][key[0]]['type'] == spec['type']
                       and target['columns'][key[0]].get('domain') == spec.get('domain')]
            if len(matches) == 1:
                named += matches
            elif column.endswith('_id') or info.get('primary_key') == [column] or matches:
                candidates.append({'table': table, 'column': column,
                                   'required': column.endswith('_id') or bool(matches), 'naming_candidates': matches})
    return candidates, named


def resolve_relations(catalog, cache_path, infer, *, model_name=None, reviewed_non_foreign_keys=None):
    candidates, named = relation_candidates(catalog)
    stamp = fingerprint(catalog)
    cached = json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    old = {(r['table'], r['column']): r for r in cached.get('relations', [])}
    relations, unresolved, pending, non_foreign_keys = [], [], [], []
    reviewed_non_foreign_keys = reviewed_non_foreign_keys or {}
    for item in named:
        saved = old.get((item['table'], item['column']))
        if saved and saved.get('review_status') == 'rejected':
            relations.append(dict(saved, enabled=False))
            unresolved.append(dict(table=item['table'], column=item['column'], required=True,
                                   reason='人工已拒绝此关系'))
        else:
            relations.append(dict(item, enabled=True, review_status='not_required'))
    for candidate in candidates:
        key = candidate['table'], candidate['column']
        saved = old.get(key)
        spec = catalog[key[0]]['columns'][key[1]]
        if (reviewed_non_foreign_keys.get(key) == spec['type'] and not spec.get('domain')
                and not saved and not candidate['naming_candidates']):
            non_foreign_keys.append(dict(table=key[0], column=key[1], type=spec['type']))
        elif saved and saved.get('review_status') == 'rejected':
            relations.append(dict(saved, enabled=False))
            unresolved.append(dict(candidate, reason='人工已拒绝此关系'))
        elif saved and not validate_relation(saved, catalog):
            relations.append(dict(saved, enabled=True))
        elif cached.get('catalog_hash') == stamp and not cached.get('inference_error'):
            saved_unresolved = next((u for u in cached.get('unresolved', [])
                                     if (u['table'], u['column']) == key), None)
            if saved_unresolved:
                unresolved.append(saved_unresolved)
            else:
                pending.append(candidate)
        else:
            pending.append(candidate)
    error = None
    if pending:
        try:
            response = infer(catalog, pending)
            proposals = response.get('relations', [])
            if not isinstance(proposals, list) or any(not isinstance(r, dict) for r in proposals):
                raise ValueError('关联推断格式无效')
            model_unresolved = response.get('unresolved', [])
            if not isinstance(model_unresolved, list):
                raise ValueError('未解析关联格式无效')
        except Exception as failure:
            proposals, model_unresolved = [], []
            error = type(failure).__name__
        for candidate in pending:
            matches = [r for r in proposals if (r.get('table'), r.get('column')) ==
                       (candidate['table'], candidate['column'])]
            problem = validate_relation(matches[0], catalog) if len(matches) == 1 else '未给出唯一且确定的关联'
            if any(isinstance(r, dict) and (r.get('table'), r.get('column')) ==
                   (candidate['table'], candidate['column']) for r in model_unresolved):
                problem = '模型同时报告未确定关系'
            if problem:
                detail = next((r.get('reason') for r in model_unresolved if isinstance(r, dict)
                               and (r.get('table'), r.get('column')) ==
                               (candidate['table'], candidate['column'])), None)
                unresolved.append(dict(candidate, reason=detail or problem, inference_error=error))
            else:
                item = {field: matches[0][field] for field in
                        ('table', 'column', 'target_table', 'target_column', 'reason')}
                relations.append(dict(item, source='model', review_status='pending', enabled=True,
                                      model=model_name,
                                      inferred_at=datetime.now(timezone.utc).isoformat()))
    snapshot = {'version': 1, 'catalog_hash': stamp, 'relations': sorted(relations, key=lambda r: (r['table'], r['column'])),
                'unresolved': sorted(unresolved, key=lambda r: (r['table'], r['column']))}
    if non_foreign_keys:
        snapshot['non_foreign_keys'] = non_foreign_keys
    if error:
        snapshot['inference_error'] = error
    if snapshot != cached:
        write_json(snapshot, cache_path)
    return snapshot
