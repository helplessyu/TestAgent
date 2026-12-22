"""Private frozen plans and resource leases; no browser scheduling."""
import copy
from dataclasses import asdict
import json
import re
from hashlib import sha256
from pathlib import Path
from threading import Lock
from time import time
from uuid import UUID, uuid4

from contracts.browser import auxiliary_api
from contracts.data_plan import plan_hash, unique_object
from exceptions import CleanupStoppedError
from contracts.document_scope import check_case_targets, DOCUMENT_PLAN_FIELDS, access_write_scope, state_value, valid_state_key
from parsers.markdown_parser import read_scenario
from runtime.resource_locks import MODULE_MODES, ResourceOccupancy, TAG_FIELDS, dependency_modules
from runtime.state_store import write_json
from schemas import RunContext


class ServiceError(RuntimeError):
    def __init__(self, http_status, code, **details):
        super().__init__(code)
        self.status, self.payload = http_status, {'error': code, **details}


def check_source(item):
    if sha256(Path(item['source_path']).read_bytes()).hexdigest() != item['source_hash']:
        raise ValueError('原文已变化，请重新预处理：' + item['source_path'])


def load_plan(path):
    manifest = json.loads(Path(path).read_text(encoding='utf-8-sig'), object_pairs_hook=unique_object)
    return validated_documents(manifest)


def validated_documents(manifest):
    if manifest.get('mode') != 'preprocess' or manifest.get('version') != 1:
        raise ValueError('不支持的预处理计划版本')
    group_plans = manifest.get('group_plans', {})
    documents, seen = [], set()
    for item in manifest['documents']:
        if item['status'] != 'PLANNED':
            continue
        identity = str(UUID(item['document_id']))
        if identity != item['document_id'] or identity in seen:
            raise ValueError('文档标识无效或重复')
        seen.add(identity)
        if item.get('platform') not in {'generic', '4gaboards'}:
            raise ValueError('旧计划缺少有效平台标识，请重新预处理')
        if not isinstance(item.get('relation_snapshot'), dict):
            raise ValueError('旧计划缺少逻辑关联快照，请重新预处理')
        if any(key not in item for key in DOCUMENT_PLAN_FIELDS) or item.get('plan_hash') != plan_hash(
                {key: item[key] for key in DOCUMENT_PLAN_FIELDS}):
            raise ValueError('计划哈希不匹配或缺少访问分析，请重新预处理：' + identity)
        if item['analysis'].get('scope_phase') != 'SQL_AGENT_FINAL':
            raise ValueError('计划缺少 SQL Agent 最终 UI 范围，请重新预处理：' + identity)
        if any('id' in target or 'row_id' not in target for target in item['target_conditions']):
            raise ValueError('目标行主键字段已统一为 row_id，请重新预处理')
        if any(type(target.get('binding')) is not bool or target.get('scope') not in ('ROW', 'TABLE')
               for target in item['target_conditions']):
            raise ValueError('目标绑定协议已变化，请重新预处理')
        check_case_targets(item['target_conditions'], item['case_ids'], item['analysis'].get('no_row_case_ids', []))
        locks = item['resources']
        if (not isinstance(locks, dict) or set(locks) - {'scopes', 'collision_tags'} != {'exclusive', 'required_states', *TAG_FIELDS}
                or type(locks['exclusive']) is not bool or not isinstance(locks['required_states'], dict)):
            raise ValueError('旧计划缺少业务 Tag，请重新预处理')
        for field in (*TAG_FIELDS, 'required_states', 'collision_tags'):
            if field == 'collision_tags' and field not in locks:
                continue
            values = locks[field]
            if field != 'required_states' and not isinstance(values, list):
                raise ValueError('业务 Tag 格式错误，请重新预处理')
            for key in values:
                if not valid_state_key(key) or ('.' in key and field not in ('stable_tags', 'exclusive_tags', 'required_states')):
                    raise ValueError('业务 Tag 格式错误，请重新预处理')
        scopes = locks.get('scopes', {})
        fields = dict(MODULE_MODES, require='required_states')
        if not isinstance(scopes, dict) or any(
                mode not in fields or not isinstance(tags, dict) or any(
                    tag not in locks[fields[mode]] or not isinstance(paths, list) or not paths
                    or any(not isinstance(p, str) or not re.fullmatch(
                        r'[a-z_][a-z_0-9]*:[1-9][0-9]*(?:/[a-z_][a-z_0-9]*:[1-9][0-9]*)*', p)
                           for p in paths) for tag, paths in tags.items()) for mode, tags in scopes.items()):
            raise ValueError('实例范围无效，请重新预处理')
        for value in locks['required_states'].values():
            state_value(value)
        tables, exclusive, _ = access_write_scope(item['analysis'], item['target_conditions'])
        if not locks['exclusive'] and (exclusive or not tables.issubset(locks['runtime_tags'])):
            raise ValueError('业务写入或未知访问未受保护，请重新预处理：' + identity)
        check_source(item)
        documents.append(dict(item))
    if not documents:
        raise ValueError('没有可执行的成功文档')
    grouped = {}
    for item in documents:
        ref = item['sql_plan'] or {}
        if 'group_id' in ref:
            grouped.setdefault(ref['group_id'], []).append(item)
    if grouped.keys() != group_plans.keys():
        raise ValueError('组级计划与文档引用不一致')
    for group_id, items in grouped.items():
        plan = group_plans[group_id]
        members = {item['document_id'] for item in items}
        if (str(UUID(group_id)) != group_id or len(members) < 2 or group_id in seen
                or plan['testData'].keys() != members or plan['uiAccess'].keys() != members):
            raise ValueError('组级成员不完整')
        digest = plan_hash(plan)
        layers = [layer for layer in manifest['scenario_plan']['groups'] if set(layer['members']) <= members]
        if not layers or set(layers[0]['members']) != members:
            raise ValueError('组级共享路径不完整')
        for item in items:
            ref = item['sql_plan']
            if (ref['group_hash'] != digest or ref['testData'] != plan['testData'][item['document_id']]
                    or item['relation_snapshot'] != plan.get('relation_snapshot', {})):
                raise ValueError('组级计划哈希或交接数据不匹配')
            item.update(group_plan=plan, group_layers=layers)
    return documents


def build_public_plan(documents):
    scenarios = []
    for item in documents:
        source = read_scenario(item['source_path'])
        selected = set(item['case_ids'])
        cases = [asdict(case) for case in source.cases if case.case_id in selected]
        if (source.source_hash != item['source_hash'] or not cases
                or [case['case_id'] for case in cases] != item['case_ids']):
            raise ValueError('原文或用例覆盖已变化，请重新预处理')
        for case in cases:
            del case['scenario_id']
            if not case['blocked_reason']:
                del case['blocked_reason']
        scenario = dict(document_id=item['document_id'], platform=item['platform'],
                        scenario_id=source.scenario_id, title=source.title, cases=cases)
        if item['sql_plan'] is not None:
            group = item['sql_plan'].get('group_id')
            scenario['auxiliary_api'] = auxiliary_api(group or item['document_id'], bool(group))
        modules = dependency_modules(item['resources'])
        if modules:
            scenario['dependency_modules'] = modules
        scenarios.append(scenario)
    return {'version': 2, 'documents': scenarios}


class ResourceService:
    def __init__(self, documents, database, directory):
        self.documents = copy.deepcopy({item['document_id']: item for item in documents})
        self.units = {}
        for item in self.documents.values():
            identity = item['document_id']
            group_id = (item['sql_plan'] or {}).get('group_id')
            if group_id:
                unit = self.units.setdefault(group_id, {'sql_plan': item['group_plan'], 'members': [],
                                                        'plan_hash': item['sql_plan']['group_hash']})
                unit['members'].append(item)
            else:
                self.units[identity] = {**item, 'members': [item]}
        self.database, self.directory = database, Path(directory)
        self.running, self.mutex = {}, Lock()
        self.occupancy = ResourceOccupancy()
        self.dirty_occupancy, self.dirty_leases = ResourceOccupancy(), set()
        self.directory.mkdir(parents=True, exist_ok=True)
        for path in self.directory.glob('*.json'):
            if json.loads(path.read_text(encoding='utf-8'))['status'] not in {'CLEAN', 'ROLLED_BACK'}:
                raise ValueError('存在未确认清理的租约，保留占用：' + str(path))

    def public_plan(self):
        return build_public_plan(self.documents.values())

    def _unit(self, identity, group):
        if identity not in self.units or group != (len(self.units[identity]['members']) > 1):
            raise ServiceError(404, 'GROUP_NOT_FOUND' if group else 'DOCUMENT_NOT_FOUND')
        return self.units[identity]

    def _path(self, lease):
        try:
            lease = str(UUID(lease))
        except (ValueError, TypeError, AttributeError):
            raise ServiceError(400, 'INVALID_LEASE_ID') from None
        return self.directory / (lease + '.json')

    def _save(self, entry):
        write_json(entry, self._path(entry['lease_id']))

    def _reply(self, entry):
        if 'members' in entry:
            response = {key: entry[key] for key in ('group_id', 'lease_id', 'status')}
            if entry['status'] == 'ACTIVE':
                response['members'] = {
                    document_id: self._reply(dict(document_id=document_id, lease_id=run_id, status='ACTIVE'))
                    for document_id, run_id in entry['members'].items()}
            if 'registered_rows' in entry:
                response['registered_rows'] = entry['registered_rows']
            return response
        item = self.documents[entry['document_id']]
        response = {'document_id': entry['document_id'], 'lease_id': entry['lease_id'], 'status': entry['status'],
                    'source_hash': item['source_hash'], 'case_data_owners': item['analysis'].get('case_data_owners', {}),
                    'target_conditions': item['target_conditions'], 'test_data': (item['sql_plan'] or {}).get('testData', {})}
        if 'registered_rows' in entry:
            response['registered_rows'] = entry['registered_rows']
        return response

    def _context(self, entry):
        identity = entry['document_id']
        return RunContext(entry['lease_id'], identity, self.directory / entry['lease_id'],
                          self.documents[identity]['source_hash'] if 'members' not in entry else entry['plan_hash'])

    def _claims(self, entry):
        return (item['resources'] for item in self.units[entry['document_id']]['members'])

    def _dirty(self, entry, error):
        details = ({key: value for key, value in error.details.items()
                    if key in {'sqlstate', 'table', 'column', 'constraint', 'reason', 'error'}
                    and isinstance(value, str)} if isinstance(error, CleanupStoppedError)
                   else {'error': type(error).__name__})
        entry.update(status='DIRTY', error=type(error).__name__, cleanup_details=details)
        if entry['lease_id'] not in self.dirty_leases:
            for resources in self._claims(entry):
                self.dirty_occupancy.add(resources)
            self.dirty_leases.add(entry['lease_id'])
        self._save(entry)

    def _release(self, entry):
        for resources in self._claims(entry):
            self.occupancy.remove(resources)
            if entry['lease_id'] in self.dirty_leases:
                self.dirty_occupancy.remove(resources)
        if entry['lease_id'] in self.dirty_leases:
            self.dirty_leases.remove(entry['lease_id'])
        del self.running[entry['document_id']]

    def setup(self, identity, request_id, *, group=False):
        item = self._unit(identity, group)
        claims = [member['resources'] for member in item['members']]
        path = self._path(request_id)
        with self.mutex:
            if path.exists():
                saved = json.loads(path.read_text(encoding='utf-8'))
                if saved['document_id'] != identity or saved['plan_hash'] != item['plan_hash']:
                    raise ServiceError(409, 'REQUEST_ID_REUSED')
                if path.stem in self.dirty_leases or saved['status'] == 'DIRTY':
                    current = self.running.get(identity, saved)
                    raise ServiceError(409, 'RESOURCE_DIRTY_LOCKED', lease_id=saved['lease_id'],
                                       cleanup_details=current.get('cleanup_details', {}))
                if saved['status'] == 'ROLLED_BACK':
                    raise ServiceError(422, 'SETUP_ROLLED_BACK', lease_id=saved['lease_id'])
                if saved['status'] in {'ACTIVE', 'CLEAN'}:
                    return self._reply(saved)
                raise ServiceError(409, 'LEASE_NOT_READY', lease_id=saved['lease_id'], status=saved['status'])
            current = self.running.get(identity)
            if (current and current['lease_id'] in self.dirty_leases
                    or any(self.dirty_occupancy.conflicts(claim) for claim in claims)):
                raise ServiceError(409, 'RESOURCE_DIRTY_LOCKED')
            if current or any(self.occupancy.conflicts(claim) for claim in claims):
                raise ServiceError(409, 'RESOURCE_BUSY')
            try:
                for member in item['members']:
                    check_source(member)
            except (ValueError, OSError):
                raise ServiceError(409, 'SOURCE_CHANGED') from None
            entry = dict(document_id=identity, lease_id=path.stem, status='SETTING_UP', plan_hash=item['plan_hash'])
            if group:
                entry.update(group_id=identity, members={member['document_id']: str(uuid4()) for member in item['members']})
            self.running[identity] = entry
            for claim in claims:
                self.occupancy.add(claim)
            try:
                self._save(entry)
            except Exception:
                self._release(entry)
                raise
        try:
            if group:
                self.database.check_application_lock()
            result = self.database.setup(item, self._context(entry))
            if result.get('ok') is False and result.get('rolled_back') is True:
                self.database.teardown(item, self._context(entry))
                with self.mutex:
                    entry['status'] = 'ROLLED_BACK'
                    self._save(entry)
                    self._release(entry)
                raise ServiceError(422, 'SETUP_ROLLED_BACK', lease_id=entry['lease_id'])
            if result.get('ok') is not True:
                raise RuntimeError('UNVERIFIED_SETUP_RESULT')
            if group:
                self.database.activate_group(item, self._context(entry), entry['members'])
            with self.mutex:
                entry['status'] = 'ACTIVE'
                if type(result.get('registered_rows')) is int:
                    entry['registered_rows'] = result['registered_rows']
                self._save(entry)
            return self._reply(entry)
        except ServiceError:
            raise
        except Exception as error:
            with self.mutex:
                self._dirty(entry, error)
            raise ServiceError(503, 'SETUP_UNCONFIRMED', lease_id=entry['lease_id'],
                               cleanup_details=entry['cleanup_details']) from error

    def heartbeat(self, identity, lease_id):
        self._unit(identity, True)
        path = self._path(lease_id)
        with self.mutex:
            entry = self.running.get(identity)
            if not entry or entry['lease_id'] != path.stem or entry['status'] != 'ACTIVE':
                raise ServiceError(409, 'LEASE_NOT_ACTIVE')
            self.database.check_application_lock()
            entry['last_heartbeat'] = time()
            self._save(entry)
            return {'group_id': identity, 'lease_id': path.stem, 'status': 'ACTIVE'}

    def teardown(self, identity, lease_id, browser_stopped, *, group=False):
        item = self._unit(identity, group)
        if browser_stopped is not True and not group:
            raise ServiceError(409, 'BROWSER_STOP_NOT_CONFIRMED')
        path = self._path(lease_id)
        with self.mutex:
            if not path.exists():
                raise ServiceError(404, 'LEASE_NOT_FOUND')
            saved = json.loads(path.read_text(encoding='utf-8'))
            if saved['document_id'] != identity:
                raise ServiceError(409, 'LEASE_MISMATCH')
            if saved['status'] in {'CLEAN', 'ROLLED_BACK'}:
                return {**self._reply(saved), 'status': 'CLEAN'}
            entry = self.running.get(identity)
            if not entry or entry['lease_id'] != path.stem:
                raise ServiceError(409, 'LEASE_MISMATCH')
            if entry['status'] in {'SETTING_UP', 'CLEANING'}:
                raise ServiceError(409, 'LEASE_IN_PROGRESS')
            if browser_stopped is not True:
                self._dirty(entry, CleanupStoppedError({'reason': 'BROWSER_STOP_NOT_CONFIRMED'}))
                raise ServiceError(409, 'BROWSER_STOP_NOT_CONFIRMED', lease_id=path.stem,
                                   cleanup_details=entry['cleanup_details'])
            cleaning = {**entry, 'status': 'CLEANING'}
            self._save(cleaning)
            entry.update(cleaning)
        try:
            if group:
                self.database.check_application_lock()
                self.database.deactivate_group(self._context(entry))
            self.database.teardown(item, self._context(entry))
            with self.mutex:
                entry['status'] = 'CLEAN'
                self._save(entry)
                self._release(entry)
            return self._reply(entry)
        except Exception as error:
            with self.mutex:
                self._dirty(entry, error)
            raise ServiceError(503, 'TEARDOWN_UNCONFIRMED', lease_id=entry['lease_id'],
                               cleanup_details=entry['cleanup_details']) from error
