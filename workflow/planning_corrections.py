"""Validate full-value corrections against the same contracts as initial planning."""
from graphlib import TopologicalSorter

from adapters import load_platform
from contracts.document_scope import normalize_scene_path
from tools.scenario_evaluator import check_self_targets, validate_scene


SCENE_FIELDS = ('login_tables', 'base_scene', 'can_share_base', 'data_requirements', 'shared_states')


def revised_dependencies(document_ids, edges, changes):
    result = [e for e in edges if e['after'] not in changes]
    for member, change in changes.items():
        parents = change['value']
        if (member not in document_ids or not isinstance(parents, list)
                or any(not isinstance(p, str) or p not in document_ids for p in parents)
                or len(set(parents)) != len(parents)):
            raise ValueError('dependencies 必须是本批不重复的前序文档 ID 数组')
        result.extend(dict(before=p, after=member, reason=change['reason']) for p in parents)
    graph = TopologicalSorter()
    for edge in result:
        graph.add(edge['after'], edge['before'])
    graph.prepare()
    return result


def corrected_analysis(analysis, changes, catalog, private_tables=frozenset()):
    if not changes:
        return analysis
    initial = analysis['scene']
    scene = dict(initial)
    records = list(analysis.get('corrections', []))
    result = dict(analysis)
    for change in changes:
        field, value, reason = change['field'], change['value'], change['reason']
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError('每项修正必须提供非空 reason')
        if field in SCENE_FIELDS:
            if field == 'base_scene':
                value = normalize_scene_path(value)
            previous = scene.get(field)
            if field == 'can_share_base' and type(value) is not bool:
                raise ValueError('can_share_base 必须为布尔值')
            scene[field] = value
        elif field == 'dependencies':
            previous = analysis.get('dependencies', [])
            result[field] = value
        else:
            raise ValueError('可修正字段：' + '、'.join((*SCENE_FIELDS, 'dependencies')))
        if value != previous:
            records.append(dict(change, value=value, previous=previous, reason=reason.strip()))
    if scene.get('base_scene') == '' and not any(c['field'] == 'can_share_base' for c in changes):
        scene['can_share_base'] = False
    scene = validate_scene(initial.get('document', ''), scene, catalog, private_tables)
    check_self_targets(scene['shared_states'], analysis.get('resource_intent') or [])
    return dict(result, initial_scene=analysis.get('initial_scene', initial), scene=scene, corrections=records)


def apply_corrections(items, plan, catalog, group):
    changes = {d['document_id']: [] for d in items}
    fields = {'field', 'value', 'reason'}
    if group:
        fields.add('document_id')
        for change in group.changes:
            changes[change['document_id']].append(change)
    for change in plan.get('corrections', []):
        if not isinstance(change, dict) or set(change) != fields:
            raise ValueError('corrections 每项仅含 ' + '、'.join(sorted(fields)))
        member = change.get('document_id', items[0]['document_id'])
        if not isinstance(member, str) or member not in changes:
            raise ValueError('修正必须属于当前规划的文档')
        changes[member].append(change)
    for item in items:
        key = item['document_id']
        if not changes[key]:
            continue
        platform = group.platform if group else load_platform(item.get('platform', 'generic'))
        private = platform.login_tables | platform.protected_tables
        item['analysis'] = corrected_analysis(item['analysis'], changes[key], catalog, private)
