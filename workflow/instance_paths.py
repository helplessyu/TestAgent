"""Bind access declarations to verified ownership paths, never to display names."""
from collections import defaultdict
from functools import lru_cache

from adapters import load_platform
from runtime.resource_locks import MODULE_MODES
from tools.logical_relations import literal
from workflow.handoff import ownership_metadata


def is_ownership_link(adapter, table, column, parent):
    return (column, parent) not in adapter.shared_audit_links and (table, column) not in adapter.reference_links


def _row_paths(adapter, metadata, rows, owned, account):
    blocked = set()
    records, generated = {}, []
    for row in rows:
        table, values = row['table'], row['values']
        identity = literal(values.get('id'))
        if not identity or not identity.isdecimal() or int(identity) <= 0 or row.get('count', 1) != 1:
            if owned is None:
                generated.append((table, values))
            else:
                blocked.add(table)
        elif owned is None or (table, identity) in owned:
            records[table, identity] = values

    def parent_path(table, values):
        info = metadata.get(table, {})
        parents = info.get('parents', {})
        columns = adapter.ownership_columns.get(table, parents)
        paths, identities = [], []
        for column in columns:
            parent = parents.get(column)
            if not is_ownership_link(adapter, table, column, parent):
                continue
            if column not in values or values[column].lower() == 'null':
                if table in adapter.ownership_columns:
                    return None
                continue
            if not parent or info.get('parent_keys', {}).get(column, 'id') != 'id':
                return None
            path = resolve((parent, literal(values[column])))
            if not path:
                return None
            if account and path.startswith(account + ':'):
                identities.append(path)
            else:
                paths.append(path)
        # A user reference does not displace a verified business owner.
        paths = paths or identities
        # A card may name both list and board. Both must belong to one chain.
        deepest = max(paths, key=len, default='')
        if all((deepest + '/').startswith(p + '/') for p in paths):
            return deepest
        return None

    visiting = set()

    @lru_cache(None)
    def resolve(row):
        if row in visiting or row not in records:
            return None
        visiting.add(row)
        parent = parent_path(row[0], records[row])
        visiting.remove(row)
        if parent is not None:
            return (parent + '/' if parent else '') + ':'.join(row)
        return None

    by_table = defaultdict(set)
    for row in records:
        path = resolve(row)
        if path:
            by_table[row[0]].add(path)
        else:
            blocked.add(row[0])
    for table, values in generated:
        # A SQL series can share a known parent without knowing the generated IDs.
        parent = parent_path(table, values)
        if parent:
            by_table[table].add(parent)
        else:
            blocked.add(table)

    return by_table, blocked, resolve, records, generated


def instance_scopes(platform, metadata, rows, refs, targets, scene, access, protected, resources):
    adapter = load_platform(platform)
    metadata = ownership_metadata(metadata, adapter.shared_primary_keys)
    owned = None if refs is None else {(v['table'], str(v['id'])) for v in refs.values()}
    states = scene.get('shared_states', [])
    uncertain = {t for item in access.get('unknown', []) if isinstance(item, dict)
                 for t in item.get('tables', [])}
    unbounded = {t for item in access.get('unknown', []) if isinstance(item, dict)
                 for t in item.get('tables', []) if t not in item.get('bounded_tables', ())}

    # Login tables include sessions and preferences. Only a unique login root is an account.
    account = adapter.account_table
    if account is None:
        login = set(scene.get('login_tables', ()))
        roots = {t for t in login if not (set(metadata.get(t, {}).get('parents', {}).values()) & (login - {t}))}
        if len(roots) == 1:
            account = roots.pop()

    by_table, blocked, resolve, records, generated = _row_paths(adapter, metadata, rows, owned, account)
    private = defaultdict(set)
    for target in targets:
        table = target['kind']
        if target['scope'] == 'TABLE':
            if not any(s['key'] == table and s.get('impact') in ('container', 'account') for s in states):
                uncertain.add(table)
        else:
            path = resolve((table, target['row_id']))
            if path:
                private[table].add(path)
            else:
                blocked.add(table)
    accounts = by_table.get(account, ()) if account not in blocked else ()
    # A membership may belong to a business tree and also directly reference its account.
    linked = set()
    for state in states:
        key = state['key']
        if state.get('impact') != 'account' or not accounts or key not in by_table:
            continue
        info = metadata.get(key, {})
        columns = [c for c, parent in info.get('parents', {}).items() if parent == account
                   and (c, parent) not in adapter.shared_audit_links
                   and info.get('parent_keys', {}).get(c, 'id') == 'id']
        if (len(columns) == 1 and not any(t == key for t, _ in generated)
                and all(resolve((account, literal(v.get(columns[0])))) in accounts
                        for (table, _), v in records.items() if table == key)):
            linked.add(key)
    sql_claims = {}
    if owned is not None:
        # SQL covers sibling rows. UI claims stay limited to this member's refs.
        sql_paths, sql_blocked, *_ = _row_paths(adapter, metadata, rows, None, account)
        for mode in ('setup', 'cleanup'):
            for key in resources[MODULE_MODES[mode]]:
                sql_claims[mode, key] = () if key in sql_blocked else sql_paths.get(key, ())
    destroy_parents = {}
    for table, info in metadata.items():
        parents = info.get('parents', {})
        columns = adapter.ownership_columns.get(table, parents)
        owners = [parents[c] for c in columns if parents.get(c) and parents[c] != account
                  and info.get('parent_keys', {}).get(c, 'id') == 'id'
                  and is_ownership_link(adapter, table, c, parents[c])]
        if owners:
            destroy_parents[table] = tuple(dict.fromkeys(owners))
    return bind_scopes(resources, states, by_table, private, accounts, blocked, sql_claims=sql_claims,
                       destroy_parents=destroy_parents,
                       protected=protected, uncertain=uncertain, unbounded=unbounded, linked=linked)


STATE_MODES = {'modify': 'exclusive', 'stable': 'stable', 'require': 'require', 'mutex': 'exclusive',
               'append': 'append', 'destroy': 'destroy'}


def bind_scopes(resources, states, by_table, private, accounts, blocked, *, sql_claims=None,
                destroy_parents=None, protected=(), uncertain=(), unbounded=(), linked=()):
    # Setup, reads and cleanup cover auxiliary rows too. State declarations only
    # narrow the matching access mode, never a different claim on the same table.
    declared = defaultdict(set)
    broad, bounded = set(), defaultdict(set)
    additions = defaultdict(list)
    for state in states:
        if state['mode'] == 'append':
            additions[state['key']].append(state)

    def container_paths(owner, visiting):
        if owner in visiting or owner in blocked:
            return set()
        paths = set(by_table.get(owner, ()))
        for addition in additions.get(owner, ()):
            if owner in unbounded or owner in protected or addition.get('impact') != 'container':
                return set()
            parents = container_paths(addition.get('container'), visiting | {owner})
            prefixes = tuple(root + '/' for root in parents)
            if not parents or any(not (p + '/').startswith(prefixes) for p in by_table.get(owner, ())):
                return set()
            paths.update(parents)
        return paths

    for state in states:
        key, impact = state['key'], state.get('impact')
        mode = STATE_MODES[state['mode']]
        if impact == 'self':
            paths = private.get(key, ())
        elif impact in ('container', 'account'):
            owner = state.get('container')
            paths = accounts if impact == 'account' else container_paths(owner, set())
            prefixes = tuple(root + '/' for root in paths)
            if impact == 'account' and key in linked:
                paths = set(paths) | {p for p in by_table[key] if not (p + '/').startswith(prefixes)}
            elif any(not (p + '/').startswith(prefixes) for p in by_table.get(key, ())):
                paths = ()
        else:
            paths = ()
        if paths:
            declared[mode, key].update(paths)
            if key in by_table or mode == 'append' or impact == 'self':
                bounded[key].update(paths)
        else:
            broad.add((mode, key))

    destroy_parents = destroy_parents or {}

    def destroyed_scope(table, visiting):
        if table in visiting or table in blocked or table in unbounded or table in protected:
            return set()
        owners = destroy_parents.get(table, ())
        if not owners:
            return set()
        paths = set()
        for owner in owners:
            if ('destroy', owner) in declared and ('destroy', owner) not in broad and owner not in blocked:
                paths.update(declared['destroy', owner])
            else:
                parent_paths = destroyed_scope(owner, visiting | {table})
                if not parent_paths:
                    return set()
                paths.update(parent_paths)
        prefixes = tuple(root + '/' for root in paths)
        if paths and any(not (p + '/').startswith(prefixes) for p in by_table.get(table, ())):
            return set()
        return paths

    scopes = {}
    for mode, field in (*MODULE_MODES.items(), ('require', 'required_states')):
        for key in resources[field]:
            claim = (mode, key)
            if sql_claims and claim in sql_claims:
                if sql_claims[claim]:
                    scopes.setdefault(mode, {})[key] = sorted(sql_claims[claim])
                continue
            if mode == 'write':
                claim = ('append' if key in resources['append_tags'] else 'exclusive', key)
            if key in blocked or claim in broad or (mode == 'exclusive' and key in protected):
                continue
            paths = declared.get(claim, by_table.get(key))
            if mode == 'write' and claim not in declared and destroy_parents:
                dpaths = destroyed_scope(key, set())
                if dpaths:
                    paths = dpaths
            if key in uncertain and mode not in ('setup', 'cleanup'):
                if key in unbounded or key not in bounded or key in protected:
                    continue
                if mode == 'write':
                    paths = bounded[key]
            if mode == 'read' and key in resources['append_tags']:
                if ('append', key) in broad:
                    continue
                # The new row does not exist at setup time. Its parent bounds the read.
                paths = set(paths or ()) | declared['append', key]
            if paths:
                scopes.setdefault(mode, {})[key] = sorted(paths)
    return scopes
