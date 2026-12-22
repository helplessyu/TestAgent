"""Business tags shared by candidate grouping, reports and document leases."""
from collections import Counter, defaultdict

from contracts.document_scope import check_required_state, state_value


def tag_resources(states=(), *, setup=(), cleanup=(), runtime=(), observed=(),
                  protected=(), stable=(), exclusive=False):
    stable, modify, required = set(stable), set(protected), {}
    appended, destroyed = set(), set()
    for state in states:
        key, mode = state['key'], state['mode']
        if key == 'global':
            exclusive = True
        elif mode == 'append':
            appended.add(key)
        elif mode == 'destroy':
            destroyed.add(key)
        elif mode == 'stable':
            stable.add(key)
        elif mode == 'modify' or (mode == 'mutex' and key.startswith('state.')):
            modify.add(key)
        elif mode == 'require':
            check_required_state(required, key, state['value'])
        else:
            raise ValueError('未知共享状态模式')
    return {'exclusive': exclusive, 'append_tags': sorted(appended), 'destroy_tags': sorted(destroyed),
            'setup_tags': sorted(set(setup)),
            'cleanup_tags': sorted(set(cleanup)), 'runtime_tags': sorted(set(runtime)),
            'observed_tags': sorted(set(observed)), 'stable_tags': sorted(stable),
            'exclusive_tags': sorted(modify), 'required_states': required}


MODULE_MODES = {'setup': 'setup_tags', 'write': 'runtime_tags', 'cleanup': 'cleanup_tags',
                'read': 'observed_tags', 'stable': 'stable_tags', 'exclusive': 'exclusive_tags',
                'append': 'append_tags', 'destroy': 'destroy_tags'}
TAG_FIELDS = tuple(MODULE_MODES.values())
CHANGES = {'setup_tags': '造数', 'runtime_tags': 'UI 写入', 'cleanup_tags': '清理', 'append_tags': '集合新增'}


def dependency_modules(resources):
    modules = [{'tag': tag, 'mode': mode} for mode, field in MODULE_MODES.items() for tag in resources.get(field, ())]
    modules.extend({'tag': tag, 'mode': 'require', 'value': value}
                   for tag, value in resources['required_states'].items())
    modules.extend({'tag': tag, 'mode': 'collision'} for tag in resources.get('collision_tags', ()))
    for module in modules:
        paths = resources.get('scopes', {}).get(module['mode'], {}).get(module['tag'])
        if paths:
            module['paths'] = paths
    if resources['exclusive']:
        modules.append({'tag': 'global', 'mode': 'exclusive'})
    return modules


def module_resources(modules):
    resources = tag_resources()
    for module in modules:
        tag, mode = module['tag'], module['mode']
        if module.get('paths'):
            resources.setdefault('scopes', {}).setdefault(mode, {})[tag] = module['paths']
        if tag == 'global' and mode == 'exclusive':
            resources['exclusive'] = True
        elif mode == 'collision':
            resources.setdefault('collision_tags', []).append(tag)
        elif mode == 'require':
            check_required_state(resources['required_states'], tag, module['value'])
        else:
            resources[MODULE_MODES[mode]].append(tag)
    return resources


def _claims(resources, mutex=()):
    scopes = resources.get('scopes', {})
    for mode, field in MODULE_MODES.items():
        for tag in resources.get(field, ()):
            if mode == 'write' and tag in resources.get('append_tags', ()):
                # The append declaration already represents this UI insert.
                continue
            claim = (field, 'mutex' if mode == 'exclusive' and tag in mutex else None)
            for path in scopes.get(mode, {}).get(tag, ('',)):
                if not path and mode == 'append':
                    yield tag, (('exclusive_tags', None), '')
                else:
                    yield tag, (claim, path)
    for tag, value in resources['required_states'].items():
        for path in scopes.get('require', {}).get(tag, ('',)):
            yield tag, (('require', state_value(value)), path)
    for tag in resources.get('collision_tags', ()):
        yield tag, (('exclusive_tags', None), '')


def _reason(left, right):
    a, b = left[0], right[0]
    if left == right == ('exclusive_tags', 'mutex'):
        return None
    if 'destroy_tags' in (a, b):
        return '容器销毁'
    if 'exclusive_tags' in (a, b):
        return '业务模块独占'
    if a == b == 'require' and left[1] != right[1]:
        return '所需状态不同'
    for fixed, change in ((a, b), (b, a)):
        if fixed in ('stable_tags', 'require') and change in CHANGES:
            return '状态需保持稳定，与' + CHANGES[change] + '冲突'
    return None


class ResourceOccupancy:
    """Index module barriers by tag and instance claims by root under the service mutex."""

    def __init__(self):
        self.by_tag = defaultdict(Counter)
        self.by_root = defaultdict(Counter)
        self.total = self.exclusive = 0

    def try_add_shared_states(self, states, tags):
        # Only matching transient locks can share a lease. Keep them exclusive at dispatch.
        mutex = {s['key'] for s in states if s['mode'] == 'mutex' and s['key'].startswith('state.')}
        mutex.difference_update(s['key'] for s in states if s['mode'] != 'mutex')
        reason = '全局独占声明' if tags['exclusive'] else next(self.reasons(tags, mutex=mutex), None)
        if not reason:
            self.add(tags, mutex=mutex)
        return reason

    def reasons(self, resources, *, mutex=()):
        if self.total and (self.exclusive or resources['exclusive']):
            yield '全局独占声明'
            return
        for tag, (claim, path) in _claims(resources, mutex):
            # Match broad declarations without scanning every instance of this table.
            for scoped in (False,) if path else (False, True):
                for active in self.by_tag.get((tag, scoped), ()):
                    reason = _reason(active, claim)
                    if reason:
                        yield tag + '：' + reason
            if not path:
                continue
            for other_tag, active, other in self.by_root.get(path.partition('/')[0], ()):
                if path == other:
                    scope = path
                elif path.startswith(other + '/'):
                    if active[0] == 'observed_tags' or (active[0] == 'append_tags' and claim[0] != 'destroy_tags'):
                        continue
                    scope = other
                elif other.startswith(path + '/'):
                    if claim[0] == 'observed_tags' or (claim[0] == 'append_tags' and active[0] != 'destroy_tags'):
                        continue
                    scope = path
                else:
                    continue
                reason = _reason(active, claim)
                if active[0] == claim[0] == 'runtime_tags' and path == other:
                    reason = '同一实例并发写入'
                if reason:
                    label = tag if tag == other_tag else scope.rsplit('/', 1)[-1].partition(':')[0]
                    yield f'{label}：{scope} 范围内' + reason.replace('业务模块独占', '实例独占')

    def conflicts(self, resources):
        return any(self.reasons(resources))

    def add(self, resources, *, mutex=()):
        for tag, claim in _claims(resources, mutex):
            mode, path = claim
            self.by_tag[tag, bool(path)][mode] += 1
            if path:
                self.by_root[path.partition('/')[0]][tag, mode, path] += 1
        self.total += 1
        self.exclusive += resources['exclusive']

    def remove(self, resources):
        def release(index, key, claim):
            counts = index[key]
            counts[claim] -= 1
            if not counts[claim]:
                del counts[claim]
            if not counts:
                del index[key]

        for tag, claim in _claims(resources):
            mode, path = claim
            release(self.by_tag, (tag, bool(path)), mode)
            if path:
                release(self.by_root, path.partition('/')[0], (tag, mode, path))
        self.total -= 1
        self.exclusive -= resources['exclusive']


def member_claims(resources):
    """Within a lease, shared setup and teardown run only once, outside UI execution."""
    claims = dict(resources, setup_tags=[], cleanup_tags=[])
    claims.pop('collision_tags', None)
    if 'scopes' in claims:
        claims['scopes'] = {mode: tags for mode, tags in claims['scopes'].items() if mode not in ('setup', 'cleanup')}
    return claims


def conflict_reasons(left, right):
    index = ResourceOccupancy()
    index.add(left)
    return sorted(set(index.reasons(right)))


def conflicts(left, right):
    return bool(conflict_reasons(left, right))
