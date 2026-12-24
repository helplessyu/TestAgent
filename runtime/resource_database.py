"""Database adapter for frozen plans; all DML stays on this side of stage④."""
import json
from pathlib import Path
from uuid import uuid4
from adapters import get_platform
from contracts.data_plan import sql_literal
from exceptions import CleanupStoppedError

from runtime.sql_lifecycle import lifecycle_query, setup_query, lifecycle_result
from runtime.state_store import write_json
from schemas import RunContext
from tools.data_control import DataControl
from tools.sql_policy import validate_data_plan
from tools.planning_ids import shared_primary_keys
from workflow.handoff import ownership_metadata
from workflow.resource_analysis import compile_resources, protect_collisions
from workflow.group_planning import GroupPlanning
from workflow.scenario_planner import check_sharing
from contracts.document_scope import access_write_scope


class ResourceDatabase:
    def __init__(self, environment):
        self.environment, self.batch_id = environment, str(uuid4())
        self.reserved = False
        self.relation_snapshots = []

    def validate(self, documents):
        env = self.environment
        env.require_relation_policy()
        if env.query("SELECT (data_control.triggers_ready() AND data_control.case_data_policy_version()=4)::text;") != 'true':
            raise ValueError('Data Control 策略未就绪')
        checked_documents = []
        groups, footprints = {}, {}
        shared_parents = None
        for item in documents:
            group_id = (item.get('sql_plan') or {}).get('group_id')
            if group_id:
                groups.setdefault(group_id, []).append(item)
        if groups and env.query("SELECT (to_regprocedure('data_control.activate_group(uuid,uuid,jsonb,jsonb)') "
                                "IS NOT NULL AND to_regprocedure('data_control.deactivate_group(uuid)') IS NOT NULL)::text;") != 'true':
            raise ValueError('组级租约需要更新 Data Control')
        for item in documents:
            if item.get('platform') != get_platform(env).name:
                raise ValueError('计划缺少平台标识或与当前 E2E_PLATFORM 不一致，请重新预处理')
            group_id = (item['sql_plan'] or {}).get('group_id')
            plan, metadata, footprint = item.get('group_plan', item['sql_plan']), {}, None
            if not isinstance(item.get('relation_snapshot'), dict):
                raise ValueError('旧计划缺少逻辑关联快照，请重新预处理')
            env.validate_relations(item['relation_snapshot'])
            if item['relation_snapshot'] not in self.relation_snapshots:
                self.relation_snapshots.append(item['relation_snapshot'])
            members = groups[group_id] if group_id else [item]
            target_tables = {target['kind'] for member in members for target in member['target_conditions']
                             if target['kind'] not in {'global', 'unknown'}}
            for member in members:
                target_tables.update(access_write_scope(member['analysis'], member['target_conditions'])[0])
            if group_id in footprints:
                footprint, metadata = footprints[group_id]
            elif plan is not None:
                if plan.get('validation_status') != 'PAIR_PREFLIGHT_PASSED':
                    raise ValueError('SQL 未通过配对回滚预检')
                if not isinstance(plan.get('preflight', {}).get('setup_tables'), list):
                    raise ValueError('缺少 setup 来源范围预检，请重新预处理')
                context = RunContext(str(uuid4()), item['document_id'], env.resources.lock.parent)
                checked = validate_data_plan(plan, context.run_id, set(plan['inspectedTables']),
                    platform=get_platform(env),
                    allow_series=not group_id,
                    row_validator=lambda table, row, created: env.validate_worker_row(table, row, created, context=context),
                    column_validator=env.nullable_foreign_key)
                footprint = checked['sql_footprint']
                if footprint != plan['sql_footprint']:
                    raise ValueError('SQL 足迹已变化')
                tables = {row['table'] for row in footprint['writes']} | set(footprint['cleanup_tables']) | target_tables
                metadata = env.scope_metadata(tables) if tables else {}
                if metadata != plan['scope_metadata']:
                    raise ValueError('数据库关系或唯一索引已变化，请重新预处理')
                if footprint['writes'] and shared_parents is None:
                    shared_parents = shared_primary_keys(env, env.planning_catalog())
                if group_id:
                    topology = GroupPlanning(members, item['group_layers'], get_platform(env))
                    topology.validate_handoff(plan, footprint, env, shared_parents)
                    footprints[group_id] = footprint, metadata
            elif target_tables:
                metadata = env.scope_metadata(target_tables)
            ownership = ownership_metadata(metadata, shared_parents or {})
            locks, _ = compile_resources(item['analysis'], item['target_conditions'], footprint, ownership,
                refs=plan['testData'][item['document_id']] if group_id else None,
                platform=item['platform'], setup_tables=plan['preflight']['setup_tables'] if plan else None)
            checked_documents.append({**item, 'resources': locks, 'scope_notes': []})
        by_id = {item['document_id']: item for item in checked_documents}
        for members in groups.values():
            review = {'groups': members[0]['group_layers']}
            check_sharing(review, [by_id[m['document_id']] for m in members])
            if review.get('sharing_warning'):
                raise ValueError(review['sharing_warning'])
        protect_collisions(checked_documents, {key: members[0]['group_plan'] for key, members in groups.items()})
        for item, checked in zip(documents, checked_documents):
            if json.dumps(checked['resources'], sort_keys=True) != json.dumps(item['resources'], sort_keys=True):
                raise ValueError('业务 Tag 或影响范围已变化，请重新预处理')

    def start(self):
        resources = self.environment.resources
        resources.reserve_batch(self.batch_id)
        self.reserved = True
        resources.parallel_batch(self.batch_id, start=True)
        try:
            for snapshot in self.relation_snapshots:
                self.environment.validate_relations(snapshot)
        except Exception:
            self.close()
            raise

    def close(self):
        if self.reserved:
            self.environment.resources.release_batch(self.batch_id)
            self.reserved = False

    def check_application_lock(self):
        self.environment.resources.check_lock('batch_id', self.batch_id)

    def activate_group(self, item, context, members):
        owners = {}
        for document, data in item['sql_plan']['testData'].items():
            for ref in data.values():
                owners.setdefault((ref['table'], ref['id']), set()).add(members[document])
        rows = [{'table_name': table, 'row_id': int(row), 'members': sorted(ids)}
                for (table, row), ids in sorted(owners.items())]
        env = self.environment.fresh()
        active = json.loads(env.query(
            'SELECT data_control.activate_group(%s::uuid,%s::uuid,%s::jsonb,%s::jsonb)::text;'
            % tuple(map(sql_literal, (context.run_id, self.batch_id, json.dumps(sorted(members.values())),
                                      json.dumps(rows))))))
        if active != sorted(members.values()):
            raise RuntimeError('GROUP_ACTIVATION_UNCONFIRMED')

    def deactivate_group(self, context):
        closed = self.environment.fresh().query(
            'SELECT data_control.deactivate_group(%s::uuid)::text;' % sql_literal(context.run_id))
        if closed != context.run_id:
            raise RuntimeError('GROUP_DEACTIVATION_UNCONFIRMED')

    def setup(self, item, context):
        env = self.environment.fresh()
        # Tagged denotes explicit DB connection ownership here; no browser Cookie is issued.
        opened = json.loads(env.query("SELECT data_control.start_tagged_run('%s'::uuid,'%s'::uuid)::text;"
                                     % (context.run_id, self.batch_id)))
        if opened != {'run_id': context.run_id, 'status': 'ACTIVE', 'tagged': True}:
            raise RuntimeError('RUN_START_UNCONFIRMED')
        plan = item['sql_plan']
        result = lifecycle_result(env.query(setup_query(plan['setupSql'] if plan else 'SELECT 1;',
                                  plan['expectedSetupRows'] if plan else 0, context,
                                  expected_tables=plan['preflight']['setup_tables'] if plan else [])), context)
        if result.get('ok') is True and result.get('origin_protocol') != 1:
            raise RuntimeError('ORIGIN_PROTOCOL_UNVERIFIED')
        if (result.get('ok') is True and (type(result.get('registered_rows')) is not int
                or result['registered_rows'] != (plan['expectedSetupRows'] if plan else 0))):
            raise RuntimeError('SETUP_COUNT_UNCONFIRMED')
        write_json(result, context.evidence_dir / 'setup.json')
        if result.get('ok') is True and plan:
            get_platform(env).prepare_files(env, context.run_id, plan['sql_footprint']['writes'])
        return result

    def teardown(self, item, context):
        env = self.environment.fresh()
        saved = json.loads(env.query("SELECT coalesce((SELECT json_build_object('closed',closed_at IS NOT NULL,"
            "'result',result) FROM data_control.runs WHERE id='%s'::uuid),'{}'::json)::text;" % context.run_id))
        if not saved:
            # A lost start response may have occurred before any run was committed.
            # Keep occupancy: absence does not prove that an in-flight request has stopped.
            raise RuntimeError('RUN_NOT_CONFIRMED')
        if saved.get('closed'):
            result = saved.get('result') or {}
        else:
            proof = Path(context.evidence_dir) / 'setup.json'
            if not proof.exists() or json.loads(proof.read_text(encoding='utf-8')).get('origin_protocol') != 1:
                raise RuntimeError('ORIGIN_PROTOCOL_UNVERIFIED')
            try:
                DataControl(env, context)._cleanup_files(context.run_id)
            except (ValueError, FileNotFoundError, PermissionError) as error:
                result = {'run_id': context.run_id, 'creator_run_id': context.run_id,
                          'status': 'DIRTY', 'cleanup_stopped': True, 'reason': 'FILE_CLEANUP_REJECTED',
                          'error': type(error).__name__}
                write_json(result, context.evidence_dir / 'teardown.json')
                raise CleanupStoppedError({'reason': 'FILE_CLEANUP_REJECTED', 'error': type(error).__name__}) from error
            plan = item['sql_plan']
            result = lifecycle_result(env.query(lifecycle_query(None, plan['teardownSql'] if plan else 'SELECT 1;',
                                                               context, seal=True)), context)
        if (result.get('status') == 'DIRTY' and result.get('run_id') == context.run_id
                and result.get('creator_run_id') == context.run_id and result.get('cleanup_stopped') is True
                and result.get('rolled_back') is True):
            details = {key: result.get(key, '') for key in ('sqlstate', 'table', 'column', 'constraint')}
            if not all(isinstance(value, str) for value in details.values()):
                raise RuntimeError('CLEANUP_RESULT_INVALID')
            write_json(result, context.evidence_dir / 'teardown.json')
            raise CleanupStoppedError(details)
        if (result.get('status') != 'CLEAN' or result.get('run_id') != context.run_id
                or result.get('creator_run_id') != context.run_id
                or type(result.get('remaining')) is not int or result['remaining'] != 0):
            raise RuntimeError('CLEANUP_NOT_CONFIRMED')
        write_json(result, context.evidence_dir / 'teardown.json')
