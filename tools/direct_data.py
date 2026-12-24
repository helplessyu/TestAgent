"""Generate and validate candidate SQL pairs with Data Control ownership."""
import copy
from functools import partial
from adapters import get_platform
from schemas import PreparedData
from exceptions import DataPlanRejected, IntegrationError, PlanningOutputError
from tools.chat2db_cli import default_schema_mode
from tools.planning_prompt import load_prompt_sections, prompt_json
from tools.sql_policy import validate_data_plan
from tools.teardown_policy import OWNERSHIP_FILTER, build_teardown_sql
from contracts.document_scope import check_target_bindings, numbered_targets, resolve_ui_access
from workflow.handoff import document_handoff
from workflow.group_planning import SharedWrite
from runtime.state_store import write_json
from workflow.sql_batches import SQLBatches
from workflow.planning_corrections import apply_corrections, revised_dependencies


PRELOADED_SCHEMA_LIMIT = 24
PRELOADED_SCHEMA_CHARS = 16_000


def select_preload_tables(catalog, docs=(), *, target_conditions=(), layers=(),
                          relation_snapshot=None, shared_parents=None, limit=PRELOADED_SCHEMA_LIMIT):
    """Derive relevant tables for a unit purely from the live catalog FK graph."""
    if not isinstance(catalog, dict) or not catalog:
        return []
    known = set(catalog)
    parents = {
        table: {fk['table'] for fk in (info.get('foreign_keys', ()) if isinstance(info, dict) else ())
                if fk.get('schema', 'public') == 'public' and fk.get('table') in known and fk['table'] != table}
        for table, info in catalog.items()
    }
    for rel in (relation_snapshot.get('relations', ()) if isinstance(relation_snapshot, dict) else ()):
        if rel.get('enabled') and rel.get('table') in known and rel.get('target_table') in known and rel['target_table'] != rel['table']:
            parents[rel['table']].add(rel['target_table'])

    def path_tables(value):
        return (seg.strip() for seg in (value or '').split('>') if seg.strip() in known)

    seeds = {t['kind'] for t in (target_conditions or ()) if isinstance(t, dict) and t.get('kind') in known}
    for doc in (d for d in (docs or ()) if isinstance(d, dict)):
        analysis = doc.get('analysis') or {}
        scene = analysis.get('scene') or {}
        seeds.update(t['kind'] for t in doc.get('target_conditions', ()) if isinstance(t, dict) and t.get('kind') in known)
        seeds.update(t for t in scene.get('login_tables', ()) if t in known)
        seeds.update(path_tables(scene.get('base_scene')))
        seeds.update(s[k] for s in scene.get('shared_states', ()) if isinstance(s, dict)
                     for k in ('key', 'container') if s.get(k) in known)
    for layer in layers or ():
        seeds.update(path_tables(layer.get('base_scene')))
    if not seeds:
        return []

    closure, stack = set(seeds), list(seeds)
    while stack:
        for parent in parents.get(stack.pop(), ()):
            if parent not in closure:
                closure.add(parent)
                stack.append(parent)

    companions = sorted(t for t, p in (shared_parents or {}).items() if t in known and t not in closure and p in closure)
    bridges = sorted(t for t in known - closure - set(companions) if len(parents[t]) >= 2 and parents[t] <= closure)
    result = sorted(seeds) + sorted(closure - seeds) + companions + bridges
    return result[:limit] if limit else result


def _relation_prompt(snapshot, tables):
    if not isinstance(snapshot, dict):
        return ''
    links = [[r['table'], r['column'], r['target_table'], r['target_column'], r.get('source')]
             for r in snapshot.get('relations', ()) if r.get('enabled') and (tables is None or r['table'] in tables)]
    required = [[r['table'], r['column']] for r in snapshot.get('unresolved', ()) if r.get('required')]
    text = ''
    if links:
        text += '\n【逻辑关联：表、列、父表、父列、来源；模型推断待人工核验】' + prompt_json(links)
    if required:
        text += '\n【必填列关联未确认，禁止猜测：表、列】' + prompt_json(required)
    return text


def _attach_preloaded_schemas(prompt, kwargs, env, platform, catalog, docs, layers, *, target_conditions=(), shared_parents=None):
    fetcher = getattr(env, 'static_table_schema', None)
    snapshot = env.relation_snapshot
    if not catalog or not callable(fetcher):
        return prompt + _relation_prompt(snapshot, None)
    tables = select_preload_tables(catalog, docs, target_conditions=target_conditions, layers=layers,
                                   relation_snapshot=env.relation_snapshot, shared_parents=shared_parents)
    header = ('\n【预加载静态表结构（已按当前数据库快照核实，无需再调 db tables 或对已列出的表重复调 db table；'
              '未列出的表或需要查看临时探查动态样本时再调 db table）】')
    schemas = {}
    payload = {'readonly_reference_tables': sorted(platform.readonly_reference_tables), 'tables': schemas}

    remaining = PRELOADED_SCHEMA_CHARS - len(header) - len(prompt_json(payload))
    for table in tables:
        schema = fetcher(table)
        if not isinstance(schema, dict) or not isinstance(schema.get('columns'), list) or not schema['columns']:
            continue
        size = len(prompt_json(table)) + 1 + len(prompt_json(schema)) + bool(schemas)
        if size <= remaining:
            schemas[table] = schema
            remaining -= size
    scope = schemas if schemas and default_schema_mode() == 'enriched' else None
    prompt += _relation_prompt(snapshot, scope)
    if not schemas:
        return prompt
    kwargs['preloaded_tables'] = tuple(schemas)
    return prompt + header + prompt_json(payload)


class DirectDataAgent:
    def __init__(self, environment, generator):
        self.environment = environment
        self.generator = generator
        self.plans = {}

    def prepare(self, request, context, *, board_id=None, list_id=None, target_conditions=(), ui_catalog=None,
                id_allocator=None, group=None, document=None, dependency_context=None, batch_request=None,
                pruned_plan=None):
        sections = load_prompt_sections('sql_constraints.txt')
        batches = None
        if batch_request is not None:
            batches = group.sql_batches or SQLBatches(group, group.separate_batches)
            group.sql_batches = batches
        if group is not None:
            request += '\n' + sections['target_conditions']
        elif target_conditions:
            hints = numbered_targets(document) if document else target_conditions
            request += ('\n【目标分配条件】' + prompt_json(hints)
                        + '\n' + sections['target_conditions'])
        if ui_catalog is not None:
            request += '\n' + sections['ui_scope']
        shared_parents = id_allocator.shared_parents if id_allocator is not None else {}
        if shared_parents:
            request += '\n【宿主确认的共享主键子表→父表，沿用新建父记录ID】' + prompt_json(
                shared_parents)
        if id_allocator is not None and id_allocator.implicit_parents:
            request += '\n【共享子目标所需的新建父行：表→ID；须先父后子创建，不得换号】' + prompt_json(
                id_allocator.implicit_parents)
        print('阶段：校验裁剪后的 SQL 配对。' if pruned_plan is not None else '阶段：数据 Agent 探查目标库并生成 SQL 配对。', flush=True)
        env = self.environment
        row_validator = partial(env.validate_worker_row, context=context)
        env.resources.acquire(context)
        if isinstance(env.relation_snapshot, dict) and 'catalog_hash' in env.relation_snapshot:
            env.validate_relations(env.relation_snapshot)
        request += ('\n【当前身份已有登记表】' + prompt_json(env.registered_tables(context))
                    + '；配对预检使用空的本身份账本，临时探查身份独立清理。')
        board_target = None
        if board_id is not None:
            target_args = {'list_id': list_id} if list_id is not None else {}
            board_target = env.boards.list_context(board_id, **target_args)
            if board_target:
                request += ('\n【当前页面定位提示】' + prompt_json(board_target)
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
        if not batches:
            unit_docs = list(group.docs.values()) if group is not None else ([document] if document is not None else ())
            request = _attach_preloaded_schemas(
                request, planner_kwargs, env, platform, ui_catalog, unit_docs,
                group.layers if group is not None else (),
                target_conditions=target_conditions, shared_parents=shared_parents)

        def validate_batch(part):
            checked_part = part
            if not (part.get('teardownSql') or '').strip():
                checked_part = dict(part, teardownSql=build_teardown_sql(
                    part['setupSql'], env, catalog=ui_catalog, protected_tables=platform.protected_tables))
            return validate_data_plan(checked_part, context.run_id, set(part['inspectedTables']), platform=platform,
                                      allow_series=False, column_validator=env.nullable_foreign_key)

        repair_members, repair_prompt = set(), ''

        def generate_batch(members, hint):
            call_kwargs = dict(planner_kwargs)
            prompt = _attach_preloaded_schemas(
                batch_request(members) + request, call_kwargs, env, platform, ui_catalog,
                [group.docs[m] for m in members if m in group.docs],
                [layer for layer in group.layers if set(layer['members']).intersection(members)],
                shared_parents=shared_parents)
            if repair_members.intersection(members):
                prompt += repair_prompt
            if hint:
                prompt += hint + '\n' + sections['batch_planning']
            prepared = planner.prepare(prompt, context, group_members=members, **call_kwargs)
            return prepared, planner.describe(prepared)

        attempts = 2
        # Attempt zero validates a host-pruned candidate without spending a model attempt.
        for attempt in range(0 if pruned_plan is not None else 1, attempts + 1):
            stage, plan, preflight = 'format_error', None, None
            status, reason = 'VALIDATED', ''
            candidate = updated_edges = handoff = None
            invalid_members = None
            generated_cleanup = False
            try:
                if attempt == 0:
                    prepared = PreparedData(context.run_id)
                    plan = dict(pruned_plan)
                elif batches:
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
                        if attempt == 0:
                            plan['testData'] = group.handoff_inputs(plan['testData'], demote_shared=True)
                            id_allocator.issued = plan['auxiliaryIds']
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
                    default_doc = (document['document_id']
                                   if isinstance(document, dict) and document.get('document_id') else context.run_id)
                    changes = {c.get('document_id', default_doc): c for c in plan.get('corrections', [])
                               if c['field'] == 'dependencies'}
                    if changes:
                        if dependency_context is None:
                            raise ValueError('缺少批次依赖信息')
                        updated_edges = revised_dependencies(*dependency_context, changes)
                    tables = plan.get('inspectedTables', [])
                    no_setup = (ui_catalog is not None and type(plan.get('expectedSetupRows')) is int
                                and plan['expectedSetupRows'] == 0)
                    if no_setup:
                        if any(not isinstance(plan.get(k, ''), str) or plan.get(k, '').strip() for k in ('setupSql', 'teardownSql')):
                            raise ValueError('无需造数时必须返回空 SQL 配对和 expectedSetupRows=0')
                        plan['teardownSql'] = ''
                        checked = {'sql_footprint': {'writes': [], 'cleanup_tables': []}}
                    else:
                        if not tables:
                            raise ValueError('造数目标表须经预加载或 db table 核实')
                        if not (plan.get('teardownSql') or '').strip():
                            generated_cleanup = True
                            plan['teardownSql'] = build_teardown_sql(
                                plan['setupSql'], env, catalog=ui_catalog, protected_tables=platform.protected_tables)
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
                            raise ValueError(prompt_json(preflight))
                        if preflight['registered_rows'] != plan['expectedSetupRows']:
                            raise ValueError('预检登记新增行数 %s 与 expectedSetupRows %s 不符'
                                             % (preflight['registered_rows'], plan['expectedSetupRows']))
            except PlanningOutputError as error:
                status, reason = 'REJECTED', error.reason
            except (ValueError, KeyError, DataPlanRejected) as error:
                if stage == 'format_error' or (attempt and not isinstance(error, ValueError)):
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
                if attempt == 0:
                    group.rebuild(group.originals, group.layers)
                    id_allocator.issued = {}
                    id_allocator.shared_used = {}
                    continue
                if invalid_members and attempt == attempts:
                    group.reject_sharing(reason, invalid_members)
                if batches:
                    repair_members = batches.reject(reason, preflight)
                if attempt == attempts:
                    raise DataPlanRejected('数据 Agent 未能通过规划校验与事务预检：' + reason) from None
                print('阶段：数据 Agent 根据校验反馈自主修订候选。', flush=True)
                feedback = {'error_stage': stage, 'reason': reason}
                if plan is not None and not plan.get('sql_batches'):
                    previous = {key: plan.get(key) for key in ('setupSql', 'expectedSetupRows')}
                    cleanup_error = (preflight or {}).get('phase') == 'teardown' or 'teardownSql' in reason or '清理' in reason
                    if plan.get('teardownSql') and (not generated_cleanup or cleanup_error):
                        previous['teardownSql'] = plan['teardownSql']
                    feedback['previous_candidate'] = previous
                    if 'corrections' in plan:
                        previous['corrections'] = plan['corrections']
                    if ui_catalog is not None:
                        previous['uiAccess'] = plan.get('uiAccess')
                        previous['testData'] = plan.get('testData', {})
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
                repair_prompt = ('\n【上一候选的校验反馈】' + prompt_json(feedback)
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
