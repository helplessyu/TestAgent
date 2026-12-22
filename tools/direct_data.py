"""Generate and validate candidate SQL pairs with Data Control ownership."""
import copy
import json
from functools import partial
from adapters import get_platform
from exceptions import DataPlanRejected, IntegrationError, PlanningOutputError
from tools.planning_prompt import load_prompt_sections
from tools.sql_policy import validate_data_plan
from tools.teardown_policy import OWNERSHIP_FILTER
from contracts.document_scope import check_target_bindings, numbered_targets, resolve_ui_access
from workflow.handoff import document_handoff
from workflow.group_planning import SharedWrite
from runtime.state_store import write_json
from workflow.sql_batches import SQLBatches
from workflow.planning_corrections import apply_corrections, revised_dependencies


class DirectDataAgent:
    def __init__(self, environment, generator):
        self.environment = environment
        self.generator = generator
        self.plans = {}

    def prepare(self, request, context, *, board_id=None, list_id=None, target_conditions=(), ui_catalog=None,
                id_allocator=None, group=None, document=None, dependency_context=None, batch_request=None):
        sections = load_prompt_sections('sql_constraints.txt')
        batches = None
        if batch_request is not None:
            batches = group.sql_batches or SQLBatches(group, group.separate_batches)
            group.sql_batches = batches
        if group is not None:
            request += '\n' + sections['target_conditions']
        elif target_conditions:
            hints = numbered_targets(document) if document else target_conditions
            request += ('\n【目标分配条件】' + json.dumps(hints, ensure_ascii=False)
                        + '\n' + sections['target_conditions'])
        if ui_catalog is not None:
            request += '\n' + sections['ui_scope']
        shared_parents = id_allocator.shared_parents if id_allocator is not None else {}
        if shared_parents:
            request += '\n【宿主确认的共享主键子表→父表，沿用新建父记录ID】' + json.dumps(
                shared_parents, ensure_ascii=False)
        if id_allocator is not None and id_allocator.implicit_parents:
            request += '\n【共享子目标所需的新建父行：表→ID；须先父后子创建，不得换号】' + json.dumps(
                id_allocator.implicit_parents, ensure_ascii=False)
        print('阶段：数据 Agent 探查目标库并生成 SQL 配对。', flush=True)
        env = self.environment
        if isinstance(env.relation_snapshot, dict):
            request += '\n【本轮已校验逻辑关联，模型来源待人工核验】' + json.dumps(env.relation_snapshot, ensure_ascii=False)
        row_validator = partial(env.validate_worker_row, context=context)
        env.resources.acquire(context)
        if isinstance(env.relation_snapshot, dict) and 'catalog_hash' in env.relation_snapshot:
            env.validate_relations(env.relation_snapshot)
        request += ('\n【当前身份已有登记表】' + json.dumps(env.registered_tables(context), ensure_ascii=False)
                    + '；配对预检使用空的本身份账本，临时探查身份独立清理。')
        board_target = None
        if board_id is not None:
            target_args = {'list_id': list_id} if list_id is not None else {}
            board_target = env.boards.list_context(board_id, **target_args)
            if board_target:
                request += ('\n【当前页面定位提示】' + json.dumps(board_target, ensure_ascii=False)
                            + '\n' + sections['board_target'])
        request += '\n' + sections['setup_constraints']
        if group is None:
            request += '\n' + sections['document_series']
        request += '\n' + sections['ownership_cleanup'].replace('{ownership_filter}', OWNERSHIP_FILTER)
        platform = get_platform(env)
        request += platform.planning_rules(env)
        request += '\n' + sections['generic_boundary']
        if group is not None:
            request += '\n' + sections['group_planning']
        planner = self.generator
        planner_kwargs = {'board_target': board_target} if board_target else {}
        if group is not None and not batches:
            planner_kwargs['group_members'] = tuple(group.docs)
        if id_allocator is not None:
            planner_kwargs['id_allocator'] = id_allocator

        def validate_batch(part):
            return validate_data_plan(part, context.run_id, set(part['inspectedTables']), platform=platform,
                                      allow_series=False, column_validator=env.nullable_foreign_key)

        repair_members, repair_prompt = set(), ''

        def generate_batch(members, hint):
            prompt = batch_request(members) + request
            if repair_members.intersection(members):
                prompt += repair_prompt
            if hint:
                prompt += hint + '\n' + sections['batch_planning']
            prepared = planner.prepare(prompt, context, group_members=members, **planner_kwargs)
            return prepared, planner.describe(prepared)

        attempts = 2
        for attempt in range(1, attempts + 1):
            stage, plan, preflight = 'format_error', None, None
            status, reason = 'VALIDATED', ''
            candidate = updated_edges = handoff = None
            invalid_members = None
            try:
                if batches:
                    prepared, plan = batches.generate(generate_batch, validate_batch)
                else:
                    prepared = planner.prepare(request, context, **planner_kwargs)
                    plan = planner.describe(prepared)
                if plan.get('status') == 'FAIL':
                    status, reason = 'FAIL', plan['reason']
                else:
                    stage = 'policy_error'
                    if group is not None:
                        ui_targets = group.resolve(plan, ui_catalog)
                    elif ui_catalog is not None:
                        if document is not None:
                            target_conditions = document['target_conditions']
                        if plan.get('corrections'):
                            if document is None:
                                raise ValueError('缺少纠偏所需的初评文档')
                            candidate = dict(document)
                            apply_corrections([candidate], plan, ui_catalog, None)
                        _, ui_targets = resolve_ui_access(plan.get('uiAccess'), target_conditions, catalog=ui_catalog)
                    else:
                        ui_targets = target_conditions
                    changes = {c.get('document_id', context.run_id): c for c in plan.get('corrections', [])
                               if c['field'] == 'dependencies'}
                    if changes:
                        if dependency_context is None:
                            raise ValueError('缺少批次依赖信息')
                        updated_edges = revised_dependencies(*dependency_context, changes)
                    tables = plan.get('inspectedTables', [])
                    no_setup = (ui_catalog is not None and type(plan.get('expectedSetupRows')) is int
                                and plan['expectedSetupRows'] == 0)
                    if no_setup:
                        if any(not isinstance(plan.get(k), str) or plan[k].strip() for k in ('setupSql', 'teardownSql')):
                            raise ValueError('无需造数时必须返回空 SQL 配对和 expectedSetupRows=0')
                        checked = {'sql_footprint': {'writes': [], 'cleanup_tables': []}}
                    else:
                        if not tables:
                            raise ValueError('造数目标表需要用 db table 核实真实结构')
                        checked = validate_data_plan(plan, context.run_id, set(tables),
                                       platform=platform,
                                       allow_series=group is None,
                                       row_validator=row_validator,
                                       column_validator=env.nullable_foreign_key)
                    check_target_bindings(ui_targets, checked['sql_footprint'])
                    if group is not None:
                        handoff = group.validate(plan, checked['sql_footprint'], env, shared_parents=shared_parents)
                    elif document is not None:
                        handoff = document_handoff(document, plan.get('testData', {}),
                                                   checked['sql_footprint']['writes'], platform, shared_parents)
                    if id_allocator is not None:
                        id_allocator.validate(checked['sql_footprint'])
                        plan['auxiliaryIds'] = id_allocator.snapshot()
                        plan['sharedPrimaryKeys'] = id_allocator.shared_snapshot()
                        if id_allocator.implicit_parents:
                            plan['implicitParents'] = id_allocator.implicit_parents
                    if not no_setup:
                        stage = 'db_dry_run_error'
                        preflight = env.resources.dry_run_pair(plan['setupSql'], plan['teardownSql'], context)
                        if not preflight['ok']:
                            raise ValueError(json.dumps(preflight, ensure_ascii=False))
                        if preflight['registered_rows'] != plan['expectedSetupRows']:
                            raise ValueError('预检登记新增行数 %s 与 expectedSetupRows %s 不符'
                                             % (preflight['registered_rows'], plan['expectedSetupRows']))
            except PlanningOutputError as error:
                status, reason = 'REJECTED', error.reason
            except ValueError as error:
                if stage == 'format_error':
                    raise
                if isinstance(error, SharedWrite):
                    invalid_members = error.members
                status, reason = 'REJECTED', str(error)
            except IntegrationError as error:
                write_json({'attempt': attempt, 'status': 'ERROR', 'error_stage': stage,
                            'reason': error.code, 'repaired': False},
                           context.evidence_dir / ('data-candidate-%d.json' % attempt))
                raise
            record = {'attempt': attempt, 'status': status, 'error_stage': stage if status == 'REJECTED' else None,
                      'reason': reason, 'plan': plan, 'preflight': preflight,
                      'repaired': status == 'VALIDATED' and attempt > 1}
            write_json(record, context.evidence_dir / ('data-candidate-%d.json' % attempt))
            if status == 'REJECTED':
                if invalid_members and attempt == attempts:
                    group.reject_sharing(reason, invalid_members)
                if batches:
                    repair_members = batches.reject(reason, preflight)
                if attempt == attempts:
                    raise DataPlanRejected('数据 Agent 未能通过规划校验与事务预检：' + reason) from None
                print('阶段：数据 Agent 根据校验反馈自主修订候选。', flush=True)
                feedback = {'error_stage': stage, 'reason': reason}
                if plan is not None and not plan.get('sql_batches'):
                    feedback['previous_candidate'] = {key: plan.get(key) for key in
                                                      ('setupSql', 'teardownSql', 'expectedSetupRows')}
                    if 'corrections' in plan:
                        feedback['previous_candidate']['corrections'] = plan['corrections']
                    if ui_catalog is not None:
                        feedback['previous_candidate']['uiAccess'] = plan.get('uiAccess')
                        feedback['previous_candidate']['testData'] = plan.get('testData', {})
                if id_allocator is not None and id_allocator.revised is True:
                    feedback['当前分配'] = id_allocator.current_targets()
                    docs = group.docs.values() if group else [document]
                    feedback['当前目标'] = {d['document_id']: numbered_targets(d) for d in docs}
                elif group is not None and group.changes:
                    feedback['当前有效共享层级'] = group.layers
                    feedback['implicitParents'] = id_allocator.implicit_parents
                    feedback['当前有效目标'] = {m: numbered_targets(d) for m, d in group.docs.items()}
                if id_allocator is not None:
                    feedback['auxiliaryIds'] = id_allocator.snapshot()
                repair_prompt = ('\n【上一候选的校验反馈】' + json.dumps(feedback, ensure_ascii=False)
                                 + '\n' + sections['repair_feedback'])
                if not batches:
                    request += repair_prompt
                continue
            plan = copy.deepcopy(plan)
            plan['planning'] = {'attempts': attempt, 'repaired': record['repaired'], 'status': status}
            if status == 'VALIDATED':
                if handoff is not None:
                    plan['testData'] = handoff
                plan['preflight'] = preflight
                plan['validation_status'] = 'PAIR_PREFLIGHT_PASSED' if preflight else 'NO_SETUP_REQUIRED'
                plan['sql_footprint'] = checked['sql_footprint']
            break
        self.plans[prepared.reference] = {"plan": plan, "context": context}
        plan["execution"] = {"data_source_id": env.connect().config.data_source_id,
                              "environment_id": env.state["id"]}
        self._save(prepared)
        if updated_edges is not None:
            dependency_context[1][:] = updated_edges
        if candidate is not None:
            document['analysis'] = candidate['analysis']
        return prepared

    def describe(self, prepared):
        return copy.deepcopy(self.plans[prepared.reference]["plan"])

    def _save(self, prepared):
        item = self.plans[prepared.reference]
        write_json(item["plan"], item["context"].evidence_dir / "lifecycle.json")
