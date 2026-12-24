"""Validate shared setup groups and advisory execution dependencies."""
from collections import Counter, defaultdict
from graphlib import TopologicalSorter
from itertools import combinations

from adapters import load_platform
from contracts.document_scope import normalize_scene_path, restrict_shared_path
from exceptions import IntegrationError, IntegrationNotConfigured
from workflow.instance_paths import bind_scopes, is_ownership_link
from runtime.resource_locks import ResourceOccupancy, tag_resources, member_claims


def _singletons(docs):
    return [dict(name=d['title'], members=[i], reasons=['业务分类单列']) for i, d in enumerate(docs, 1)]


def _partition(entries, docs):
    errors, accepted, covered = [], [], set()
    if not isinstance(entries, list):
        errors.append('features 必须是业务功能集合数组')
        entries = []
    counts = Counter(i for entry in entries if isinstance(entry, dict) and isinstance(entry.get('members'), list)
                     for i in entry['members'] if type(i) is int)
    for number, entry in enumerate(entries, 1):
        label = f'features 第 {number} 项'
        if not isinstance(entry, dict) or not isinstance(entry.get('members'), list) or not entry['members']:
            errors.append(label + '需要非空成员数组')
            continue
        before = len(errors)
        members, reasons = entry['members'], entry.get('reasons')
        if not isinstance(entry.get('name'), str) or not entry['name'].strip():
            errors.append(label + '缺少名称')
        if (not isinstance(reasons, list) or len(reasons) != len(members)
                or any(not isinstance(r, str) or not r.strip() for r in reasons)):
            errors.append(label + '需要逐篇对应的非空 reasons')
        for index in members:
            if type(index) is not int or not 1 <= index <= len(docs) or counts[index] > 1:
                errors.append(f'{label}含无效或重复文档序号 {index!r}')
        if len(errors) == before:
            accepted.append(entry)
            covered.update(members)
    missing = sorted(set(range(1, len(docs) + 1)) - counts.keys())
    if missing:
        errors.append(f'features 遗漏文档 {missing}')
    if errors:
        accepted.extend(f for i, f in enumerate(_singletons(docs), 1) if i not in covered)
    return accepted, '；'.join(errors)


def _features(entries, docs):
    return [dict(name=e['name'].strip(), members=[docs[i - 1]['document_id'] for i in e['members']],
                 reasons=[r.strip() for r in e['reasons']]) for e in entries]


def _validate(result, docs, summaries):
    def identity(index):
        if type(index) is not int or not 1 <= index <= len(docs):
            raise ValueError('Unknown document')
        return docs[index - 1]['document_id']

    def reason(item):
        if not isinstance(item['reason'], str) or not item['reason'].strip():
            raise ValueError('Missing rationale')
        return item['reason'].strip()

    if not isinstance(result['groups'], list) or not isinstance(result['dependencies'], list):
        raise ValueError('Invalid scenario plan')
    features = _features(result['features'], docs)
    groups = []
    for group in result['groups']:
        if set(group) != {'members', 'base_scene', 'independent_logins'} or group['independent_logins'] is not True:
            raise ValueError('Independent logins required')
        members, base = group['members'], group['base_scene']
        if not isinstance(members, list) or len(members) < 2 or not isinstance(base, str) or not base.strip():
            raise ValueError('Invalid group')
        base = normalize_scene_path(base)
        ids = [identity(i) for i in sorted(members)]
        if len(set(ids)) != len(ids):
            raise ValueError('Duplicate member')
        for index in members:
            scene = summaries[index - 1]
            path = scene['base_scene']
            if not scene['can_share_base']:
                raise ValueError(f'Not a shared container path: 成员 {index} 的 can_share_base 为 false，不可合组')
            if not (path == base or path.startswith(base + ' > ')):
                raise ValueError(
                    f'Not a shared container path: 分组 base_scene={base!r} 超出成员 {index} 的 base_scene={path!r}'
                )
        groups.append({'members': ids, 'base_scene': base, 'independent_logins': True})

    # Each document follows a single path. Sibling branches must be disjoint.
    groups.sort(key=lambda group: group['base_scene'].count('>'))
    claimed = {}
    for index, group in enumerate(groups):
        members = group['members']
        parents = {claimed.get(member) for member in members}
        if len(parents) != 1:
            raise ValueError(
                f'Crossing sharing groups: 分组 base_scene={group["base_scene"]!r} 与同层或跨支分组存在成员重叠'
            )
        parent = parents.pop()
        if parent is not None:
            outer = groups[parent]
            if (len(members) >= len(outer['members'])
                    or not group['base_scene'].startswith(outer['base_scene'] + ' > ')):
                raise ValueError(
                    f'Redundant or incompatible sharing group: 子组 base_scene={group["base_scene"]!r} '
                    f'必须是上层 {outer["base_scene"]!r} 的更深严格子集'
                )
        for member in members:
            claimed[member] = index

    graph, dependencies = TopologicalSorter(), {}
    for edge in result['dependencies']:
        before, after = identity(edge['before']), identity(edge['after'])
        if (before, after) in dependencies:
            raise ValueError('Duplicate dependency')
        graph.add(after, before)
        dependencies[before, after] = {'before': before, 'after': after, 'reason': reason(edge)}
    graph.prepare()  # Reject cyclic dependencies without changing source order.
    return {'features': features, 'groups': groups, 'dependencies': list(dependencies.values())}


def _cascade_descendants(table, catalog, adapter, *, exclude=()):
    if not catalog or table not in catalog:
        return ()
    children = defaultdict(set)
    for child, info in catalog.items():
        if child in exclude:
            continue
        for fk in info.get('foreign_keys', ()):
            parent = fk.get('table')
            # Applications can delete children explicitly even with NO ACTION.
            columns = fk.get('columns', ())
            if columns and not any(is_ownership_link(adapter, child, c, parent) for c in columns):
                continue
            if fk.get('schema', 'public') == 'public' and parent and parent != child and parent not in exclude:
                children[parent].add(child)
    seen, stack = set(), [table]
    while stack:
        current = stack.pop()
        for child in children.get(current, ()):
            if child != table and child not in seen:
                seen.add(child)
                stack.append(child)
    return sorted(seen)


def logical_conflict(documents, base, *, catalog=None):
    """Try one shared prefix. Descendants and login accounts are private by default."""
    if not base:
        return '缺少公共容器'
    shared = base.split(' > ')
    occupancy = ResourceOccupancy()
    fixed = set()
    for i, doc in enumerate(documents, 1):
        scene = doc['analysis']['scene']
        states = scene.get('shared_states', [])
        paths, private = defaultdict(set), defaultdict(set)
        runtime = set()
        account = f'account:D{i}'
        account_keys = {s['key'] for s in states if s.get('impact') == 'account'}
        prefix = ''
        scene = dict(scene, base_scene=scene.get('base_scene', base), can_share_base=scene.get('can_share_base', True))
        restrict_shared_path(scene, doc.get('target_conditions', []))
        if not scene['base_scene'] or not (scene['base_scene'] + ' > ').startswith(base + ' > '):
            return '目标截断后无可用公共路径'
        for depth, table in enumerate(scene['base_scene'].split(' > ')):
            owner = 'G' if depth < len(shared) else f'D{i}'
            prefix = (prefix + '/' if prefix else '') + f'{table}:{owner}'
            paths[table].add(prefix)
        containers = {}
        for state in states:
            if state.get('impact') != 'container':
                continue
            key, table = state['key'], state['container']
            if table not in paths:
                paths[table].add(f'{prefix}/{table}:D{i}')
            if key != table:
                containers[key] = tuple(paths[table])
        for n, target in enumerate(doc.get('target_conditions', [])):
            if target.get('mode') == 'WRITE' and target['kind'] not in {'global', 'unknown'}:
                runtime.add(target['kind'])
            if target['scope'] != 'ROW':
                continue
            key, identity = target['kind'], target.get('row_id')
            if identity:
                if (key, identity) in fixed:
                    return '独立目标重叠：' + key
                fixed.add((key, identity))
            parent = account if key in account_keys else prefix
            for owner in containers.get(key, (parent,)):
                path = f'{owner}/{key}:D{i}R{n}'
                private[key].add(path)
                paths[key].add(path)
        for state in states:
            if state.get('impact') == 'self' and state['key'] not in private:
                return '未分配独立目标：' + state['key']
        if catalog:
            login = set(scene.get('login_tables', ()))
            for state in states:
                if state['mode'] != 'destroy':
                    continue
                owner_paths = None if state.get('impact') == 'global' else paths.get(state['key'])
                adapter = load_platform(doc.get('platform', 'generic'))
                for child in _cascade_descendants(state['key'], catalog, adapter, exclude=login):
                    runtime.add(child)
                    if owner_paths and child not in paths:
                        paths[child].update(owner_paths)
        resources = tag_resources(states, runtime=runtime, observed=paths)
        resources['scopes'] = bind_scopes(resources, states, paths, private, {account}, set())
        reason = occupancy.try_add_shared_states(states, resources)
        if reason:
            return '文档 ' + doc['document_id'] + '：' + reason
    return None


def compatible_members(members, conflict):
    """Drop individual violations first, then recompute degrees after each removal."""
    kept = [m for m in members if not conflict([m])]
    edges = [(a, b) for a, b in combinations(kept, 2) if conflict([a, b])]
    while edges:
        degree = Counter(m for edge in edges for m in edge)
        victim = max(reversed(kept), key=lambda m: degree[m])
        kept.remove(victim)
        edges = [edge for edge in edges if victim not in edge]
    return kept if len(kept) < 2 or not conflict(kept) else []


def _compatible_parts(members, by_id, base, *, catalog=None):
    def conflict(ids):
        return logical_conflict([by_id[m] for m in ids], base, catalog=catalog)

    while len(members) >= 2:
        kept = compatible_members(members, conflict)
        if len(kept) < 2:
            break
        yield kept
        members = [m for m in members if m not in kept]


def _fit_groups(plan, docs, *, catalog=None):
    by_id = {doc['document_id']: doc for doc in docs}
    accepted, failures = [], []
    parents = {}
    for group in plan['groups']:
        # A split parent also partitions every deeper layer. Never rejoin its branches.
        branches = defaultdict(list)
        for member in group['members']:
            branches[parents.get(member)].append(member)
        for parent, members in branches.items():
            if len(members) < 2:
                continue
            parts = group['base_scene'].split(' > ')
            while parts:
                base = ' > '.join(parts)
                if parent is not None and accepted[parent]['base_scene'] == base:
                    break
                reason = logical_conflict([by_id[m] for m in members], base, catalog=catalog)
                if reason:
                    failures.append((members, base, reason))
                    if len(parts) > 1:
                        parts.pop()
                        continue
                subsets = _compatible_parts(members, by_id, base, catalog=catalog) if reason else [members]
                for subset in subsets:
                    if parent is not None and subset == accepted[parent]['members']:
                        accepted[parent]['base_scene'] = base
                    else:
                        parents.update(dict.fromkeys(subset, len(accepted)))
                        accepted.append(dict(group, members=subset, base_scene=base))
                break
    plan['groups'] = sorted(accepted, key=lambda g: g['base_scene'].count('>'))
    plan['independent'] = [m for m in by_id if m not in parents]
    for review in plan['sharing_reviews']:
        members = set(review['members'])
        reasons = {base: reason for ids, base, reason in failures if members <= set(ids)}
        if review['decision'] not in ('SHARE', 'SHORTEN'):
            continue
        shared = next((g['base_scene'] for g in reversed(plan['groups']) if members <= set(g['members'])), '')
        if shared == review['shared_path']:
            continue
        if not reasons:
            reasons[review['shared_path']] = '关联候选审核不完整'
        review.update(model_decision=review['decision'], model_path=review['shared_path'],
                      resource_conflicts=reasons, shared_path=shared, decision='SHORTEN' if shared else 'REJECT')
    return plan


def _compiled_conflict(members, ready, paths):
    occupancy = ResourceOccupancy()
    rows = set()
    for member in members:
        doc = ready.get(member)
        if not doc:
            return '成员未通过预检'
        resources = doc['resources']
        path = paths[member]
        if resources.get('exclusive') or any(path.intersection(resources.get(field, ()))
                for field in ('exclusive_tags', 'destroy_tags', 'runtime_tags')):
            return '全局独占或公共路径写入、独占'
        targets = doc.get('target_conditions', [])
        if any(t.get('mode') == 'WRITE' and t['kind'] in path for t in targets):
            return '公共路径写入'
        private = {(t['kind'], t['row_id']) for t in targets if t['scope'] == 'ROW' and t.get('row_id')}
        if rows.intersection(private):
            return '独立目标重叠'
        rows.update(private)
        claims = member_claims(resources) if (doc.get('sql_plan') or {}).get('group_id') else resources
        reason = occupancy.try_add_shared_states(doc['analysis']['scene']['shared_states'], claims)
        if reason:
            return '组内冲突 ' + reason


def check_sharing(plan, documents):
    """Reject the old lease as a whole. Only a new plan may use the retained members."""
    ready = {doc['document_id']: doc for doc in documents if doc.get('status') == 'PLANNED'}
    paths = {m: set(g['base_scene'].split(' > ')) for g in plan['groups'] for m in g['members']}
    accepted, reasons, excluded = [], set(), set()

    def conflict(members):
        reason = _compiled_conflict(members, ready, paths)
        if reason:
            reasons.add(reason)
        return reason

    seen, invalid = set(), set()
    for group in plan['groups']:
        members = group['members']
        if seen.isdisjoint(members):
            seen.update(members)
            if conflict(members):
                invalid.update(members)
                kept = compatible_members(members, conflict)
                excluded.update(set(members) - set(kept))
        if invalid.isdisjoint(members):
            accepted.append(group)
    plan['groups'] = accepted
    shared = {member for group in accepted for member in group['members']}
    plan['independent'] = [member for member in ready if member not in shared]
    if reasons:
        plan['sharing_warning'] = '已撤销部分候选分组，原因包括' + '、'.join(sorted(reasons)) + '。'
    return excluded


def _group_summary(index, doc):
    summary = {'index': index, 'title': doc['title'], **doc['analysis']['scene']}
    if 'candidate_basis' in doc['analysis']:
        summary['candidate_basis'] = doc['analysis']['candidate_basis']
    if 'checks' in doc:
        summary['checks'] = doc['checks']
    targets = doc.get('target_conditions', [])
    restrict_shared_path(summary, targets)
    counts = Counter(t['kind'] for t in targets if t['scope'] == 'ROW')
    # Grouping precedes numeric allocation. Unbound rows have document-local identities.
    summary['private_rows'] = [dict(kind=t['kind'], identity=t.get('row_id') or f'D{index}:R{n}')
                               for n, t in enumerate(targets, 1) if t['scope'] == 'ROW']
    summary['isolated_targets'] = [dict(kind=kind, scope='ROW', count=n) for kind, n in counts.items()]
    return summary


def _sharing_candidates(summaries, docs, *, catalog=None):
    """Index path prefixes, retaining the deepest node for each distinct member set."""
    prefixes = defaultdict(list)
    for scene in summaries:
        if scene['can_share_base']:
            path = tuple(scene['base_scene'].split(' > '))
            for depth in range(1, len(path) + 1):
                prefixes[path[:depth]].append(scene['index'])

    # Ancestors are inserted before descendants. Equal membership extends one branch.
    by_index = dict(enumerate(docs, 1))
    deepest = {}
    branches = {}
    for path, members in prefixes.items():
        if len(members) < 2:
            continue
        if len(path) == 1:
            parts = (_compatible_parts(members, by_index, path[0], catalog=catalog)
                     if logical_conflict([by_index[i] for i in members], path[0], catalog=catalog) else [members])
        else:
            # Descendants may narrow a parent branch, never rejoin separate parents.
            parts = ([i for i in members if i in parent] for parent in branches[path[:-1]])
        branches[path] = []
        for part in parts:
            if len(part) >= 2:
                branches[path].append(set(part))
                deepest[tuple(part)] = path
    return [{'base_scene': ' > '.join(path), 'members': list(members)}
            for members, path in deepest.items()]


def _review_groups(plan, docs, candidates, reply, *, strict=True, catalog=None):
    # Evaluate the deepest path actually shared by all candidate members, including parent groups.
    eligible = [{docs[i - 1]['document_id'] for i in c['members']} for c in candidates]
    covered = [g for g in plan['groups'] if any(set(g['members']) <= ids for ids in eligible)]
    if strict and len(covered) != len(plan['groups']):
        raise ValueError('共享组超出预筛候选范围')
    plan['groups'] = covered
    entries = reply.get('reviews', [])
    errors, by_id = [], defaultdict(list)
    expected = {c['candidate_id'] for c in candidates}
    if not isinstance(entries, list):
        errors.append('reviews 必须是数组')
        entries = []
    for entry in entries:
        key = entry.get('candidate_id') if isinstance(entry, dict) else None
        if not isinstance(key, str) or key not in expected:
            errors.append(f'未知候选 {key!r}')
        else:
            by_id[key].append(entry)

    dropped = plan.pop('_dropped_groups', [])
    reviews, unresolved = [], set()
    for candidate in candidates:
        key, paths = candidate['candidate_id'], candidate['paths']
        members = [docs[i - 1]['document_id'] for i in candidate['members']]
        shared = next((g['base_scene'] for g in reversed(plan['groups'])
                       if set(members).issubset(g['members'])), '')
        decision = 'SHARE' if shared == paths[0] else 'SHORTEN' if shared else 'REJECT'
        checked = paths[:paths.index(shared) + 1] if shared else paths
        entry = by_id[key][0] if len(by_id[key]) == 1 else {}
        reasons = entry.get('reasons')
        if (entry.get('decision') != decision or not isinstance(reasons, list) or len(reasons) != len(checked)
                or any(not isinstance(reason, str) or not reason.strip() for reason in reasons)):
            errors.append(f'{key} 必须恰好审核一次，当前 groups 对应 {decision}，按 {checked} 逐层填写非空 reasons')
            # Salvage can discard a crossing layer even when its review was valid.
            approved = (entry.get('decision') == 'SHARE' and isinstance(reasons, list)
                        and len(reasons) == 1 and isinstance(reasons[0], str) and reasons[0].strip()
                        and any(g['base_scene'] == paths[0] and g['members'] == members for g in dropped))
            if not approved:
                unresolved.update(members)
            decision, shared, reasons = 'UNREVIEWED', '', []
        impacts = None
        if candidate.get('disjoint_rows') and decision in ('SHORTEN', 'REJECT'):
            rejected = checked if not shared else checked[:-1]
            impacts = entry.get('affected_containers')
            if (not isinstance(impacts, list) or len(impacts) != len(rejected)
                    or any(tag not in path.split(' > ') + ['global', 'unknown']
                           for tag, path in zip(impacts, rejected))):
                errors.append(f'{key} 独立 ROW 的逻辑身份互不重叠，必须按 {rejected} 给出受影响的共享容器 affected_containers，不能假定私有目标相同')
                unresolved.update(members)
                decision, shared, reasons = 'UNREVIEWED', '', []
        reviews.append(dict(candidate_id=key, members=members, indexes=candidate['members'],
                            base_scene=paths[0], decision=decision,
                            shared_path=shared, reasons={p: r.strip() for p, r in zip(checked, reasons)}))
        if decision == 'UNREVIEWED':
            reviews[-1]['validation_error'] = errors[-1]
            reviews[-1]['model_replies'] = by_id[key]
        if impacts and decision != 'UNREVIEWED':
            reviews[-1]['affected_containers'] = dict(zip(rejected, impacts))
    if strict and errors:
        raise ValueError('；'.join(errors))
    if unresolved:
        plan['groups'] = [g for g in plan['groups'] if unresolved.isdisjoint(g['members'])]
    plan['sharing_reviews'] = reviews
    return _fit_groups(plan, docs, catalog=catalog)


def _salvage(result, docs, summaries):
    # Preserve the largest valid branches first. Every addition must pass the full topology check.
    features = result['features']
    dropped = []
    accepted = {'features': features, 'groups': [], 'dependencies': []}
    for field in ('groups', 'dependencies'):
        entries = result.get(field)
        if not isinstance(entries, list):
            continue
        if field == 'groups':
            entries = sorted(entries, key=lambda e: len(e['members']) if isinstance(e, dict)
                             and isinstance(e.get('members'), list) else 0, reverse=True)
        for entry in entries:
            accepted[field].append(entry)
            try:
                _validate(accepted, docs, summaries)
            except (KeyError, TypeError, ValueError, IndexError, AttributeError):
                accepted[field].pop()
                if field == 'groups':
                    try:
                        single = _validate(dict(accepted, groups=[entry]), docs, summaries)
                    except (KeyError, TypeError, ValueError, IndexError, AttributeError):
                        continue
                    dropped.extend(single['groups'])
    return dict(_validate(accepted, docs, summaries), _dropped_groups=dropped)


def plan_scenarios(documents, model, *, catalog=None):
    docs = [d for d in documents if d['status'] == 'ANALYZED']
    plan = {'features': _features(_singletons(docs), docs), 'groups': [], 'dependencies': [],
            'independent': [d['document_id'] for d in docs]}
    if len(docs) < 2:
        return plan

    candidate = feedback = None
    for attempt in range(2):
        try:
            candidate = model.plan_features(docs, feedback=feedback, previous_candidate=candidate)
        except (IntegrationError, IntegrationNotConfigured) as error:
            if not attempt:
                features, feedback = _singletons(docs), str(error)
                break
            feedback += '；修订请求失败 ' + str(error)
            break
        except (KeyError, TypeError, ValueError) as error:
            if attempt:
                feedback += '；修订失败 ' + (str(error) or type(error).__name__)
                break
            features = _singletons(docs)
            feedback = str(error) or type(error).__name__
            continue
        entries = candidate.get('features') if isinstance(candidate, dict) else None
        if attempt and (not isinstance(entries, list) or not entries):
            feedback += '；修订结果缺少有效 features 数组'
            break
        features, feedback = _partition(entries, docs)
        if not feedback:
            break

    plan['features'] = _features(features, docs)
    result = _plan_groups(docs, model, plan, features, catalog=catalog)
    if feedback:
        result['warning'] = '业务归类部分无效，未确认成员单列。' + feedback + '。' + result.get('warning', '')
    return result


def _label_candidates(candidates, summaries, start=1):
    for number, candidate in enumerate(candidates, start):
        parts = candidate['base_scene'].split(' > ')
        rows = [{(t['kind'], t['identity']) for t in summaries[i - 1]['private_rows']}
                for i in candidate['members']]
        if all(rows) and sum(map(len, rows)) == len(set.union(*rows)):
            candidate['disjoint_rows'] = True
        candidate.update(candidate_id=f'C{number}', paths=[' > '.join(parts[:n]) for n in range(len(parts), 0, -1)])


def _review_remaining(plan, docs, summaries, model, features, *, catalog=None):
    free = set(plan['independent'])
    reviewed = {tuple(r['indexes']) for r in plan['sharing_reviews']}
    remaining = {}
    by_index = dict(enumerate(docs, 1))
    for review in plan['sharing_reviews']:
        if review['decision'] != 'REJECT':
            continue
        indexes = [i for i in review['indexes'] if docs[i - 1]['document_id'] in free]
        root = review['base_scene'].split(' > ')[0]
        for part in _compatible_parts(indexes, by_index, root, catalog=catalog):
            if tuple(part) not in reviewed:
                remaining[tuple(part)] = review['base_scene']
    if not remaining:
        return plan
    candidates = [dict(members=list(ids), base_scene=base) for ids, base in remaining.items()]
    _label_candidates(candidates, summaries, len(plan['sharing_reviews']) + 1)
    selected = set().union(*remaining)
    subset = [s for s in summaries if s['index'] in selected]
    labels = [dict(name=f['name'], members=members) for f in features
              if (members := [i for i in f['members'] if i in selected])]
    try:
        reply = model.plan_scenarios(subset, candidates, features=labels)
        if any({e['before'], e['after']} - selected for e in reply['dependencies']):
            raise ValueError('补审依赖超出剩余成员范围')
        indexes = {d['document_id']: i for i, d in by_index.items()}
        dependencies = [dict(e, before=indexes[e['before']], after=indexes[e['after']])
                        for e in plan['dependencies']]
        result = dict(reply, features=features, dependencies=dependencies + reply['dependencies'])
        extra = _review_groups(_validate(result, docs, summaries), docs, candidates, result, catalog=catalog)
    except (IntegrationError, IntegrationNotConfigured, KeyError, TypeError, ValueError, IndexError, AttributeError) as error:
        plan['warning'] = plan.get('warning', '') + '剩余成员补审失败，保留原分组。' + str(error)
        return plan
    plan['groups'].extend(extra['groups'])
    plan['sharing_reviews'].extend(extra['sharing_reviews'])
    plan['dependencies'] = extra['dependencies']
    plan['independent'] = [m for m in extra['independent'] if m in free]
    return plan


def _plan_groups(docs, model, plan, features, *, catalog=None):
    summaries = [_group_summary(index, doc) for index, doc in enumerate(docs, 1)]
    candidates = _sharing_candidates(summaries, docs, catalog=catalog)
    _label_candidates(candidates, summaries)
    feedback = None
    result = {'features': features, 'groups': [], 'dependencies': []}
    for attempt in range(2):
        try:
            reply = model.plan_scenarios(summaries, candidates, features=features, feedback=feedback)
            result = dict(reply if isinstance(reply, dict) else {}, features=features)
            plan = _review_groups(_validate(result, docs, summaries), docs, candidates, result, catalog=catalog)
            break
        except (IntegrationError, IntegrationNotConfigured) as error:
            if feedback is not None:
                plan = _salvage(result, docs, summaries)
                plan['warning'] = '修订请求失败，已保留上次通过校验的部分。' + str(error)
            else:
                plan['warning'] = '执行依赖未知。' + str(error)
            plan = _review_groups(plan, docs, candidates, result, strict=False, catalog=catalog)
            break
        except (KeyError, TypeError, ValueError, IndexError, AttributeError) as error:
            detail = str(error) or type(error).__name__
            if attempt == 0:
                feedback = f'上次输出的 JSON 未通过校验：{detail}。请严格按约束修正后重新输出完整 JSON。'
                continue
            plan = _review_groups(_salvage(result, docs, summaries), docs, candidates, result, strict=False, catalog=catalog)
            plan['warning'] = (f'跨文档规划无效项已跳过（{detail}）。保留 {len(plan["groups"])} 个合法分组、'
                               f'{len(plan["dependencies"])} 条建议依赖。')
    return _review_remaining(plan, docs, summaries, model, features, catalog=catalog)
