"""Two-pass document planning; no formal setup or browser test execution."""
from collections import deque
from uuid import uuid4

from time import sleep
from exceptions import DataPlanRejected, IntegrationError
from dataclasses import replace
from pathlib import Path
import json
from adapters import get_platform

from config import _settings
from contracts.data_plan import plan_hash
from contracts.document_scope import (DOCUMENT_PLAN_FIELDS, access_write_scope,
                                      numbered_targets, resolve_ui_access, resource_intent)
from parsers.scenario_source import ScenarioSource
from runtime.state_store import write_json, write_text
from schemas import RunContext
from workflow.handoff import case_data_owners, ownership_metadata
from tools.logical_relations import literal
from tools.scenario_evaluator import ScenarioEvaluator
from tools.planning_ids import PlanningIDs, shared_primary_keys
from tools.planning_prompt import load_prompt_sections, prompt_json
from workflow.sql_batches import BATCH_FAILURES, SQLBatches
from workflow.group_planning import GroupPlanning, SharingConflict, planning_units, split_unit, without_members
from workflow.data_request import build_data_request
from workflow.scenario_planner import check_sharing, plan_scenarios
from workflow.resource_analysis import allocate_targets, compile_resources, recommend_order, conflict_report, protect_collisions


def _request(unit, context, layers):
    items = [item for _, item in unit]

    def section(field):
        return '\n\n'.join('【' + (item['document_id'] + ' / ' if layers else '') + str(index)
                           + '：' + case.name + '】\n' + getattr(case, field)
                           for doc, item in unit for index, case in enumerate(doc.cases, 1))

    combined = replace(unit[0][0].cases[0], case_id=context.case_id, name='、'.join(doc.title for doc, _ in unit),
                       **{field: section(field) for field in ('preconditions', 'steps', 'expected')})
    if layers:
        requirements = prompt_json({d['document_id']: {'scene': d['analysis']['scene'],
                                  'targets': numbered_targets(d)} for d in items})
    else:
        requirements = prompt_json(items[0]['analysis']['scene'])
    request = build_data_request(combined, requirements, context, temporary_probes=True)
    if layers:
        return request + '\n【共享层级】' + prompt_json(layers)
    return request + '\n' + load_prompt_sections('sql_constraints.txt')['document_planning']


def _compile(items, plan, catalog, environment, group_id, group, shared_parents):
    footprint = plan['sql_footprint']
    tables = {row['table'] for row in footprint['writes']} | set(footprint['cleanup_tables'])
    for item in items:
        allocated = item['target_conditions']
        ui = plan['uiAccess'][item['document_id']] if group_id else plan.get('uiAccess')
        access, targets = resolve_ui_access(ui, allocated, catalog=catalog)
        analysis = dict(item['analysis'], allocation_targets=allocated, access=access,
                        initial_resource_intent=item['analysis'].get('initial_resource_intent', item['analysis']['resource_intent']),
                        resource_intent=targets, scope_phase='SQL_AGENT_FINAL')
        item.update(analysis=analysis, target_conditions=targets)
        tables.update(t['kind'] for t in targets if t['kind'] not in {'global', 'unknown'})
        tables.update(access_write_scope(analysis, targets)[0])
    metadata = group.metadata if group else {}
    missing = tables - metadata.keys()
    if missing:
        metadata.update(environment.scope_metadata(missing))
    ownership = ownership_metadata(metadata, shared_parents)
    plan['scope_metadata'] = metadata
    digest = plan_hash(plan) if group_id else None
    for item in items:
        item['resources'], item['scope_notes'] = compile_resources(
            item['analysis'], item['target_conditions'], footprint, ownership, platform=item['platform'],
            refs=plan['testData'][item['document_id']] if group_id else None,
            setup_tables=(plan.get('preflight') or {}).get('setup_tables'))
        if group_id:
            item['sql_plan'] = {'group_id': group_id, 'group_hash': digest,
                                'testData': plan['testData'][item['document_id']]}
        elif plan['validation_status'] == 'NO_SETUP_REQUIRED':
            item['analysis']['planning_summary'] = {k: plan.get(k, '') for k in ('dataSummary', 'reason')}
            item['sql_plan'] = None
        else:
            item['sql_plan'] = plan
        data = (item['sql_plan'] or {}).get('testData', {})
        item['analysis']['case_data_owners'] = case_data_owners(
            item['target_conditions'], data, footprint, ownership, get_platform(environment).shared_audit_links)
        item['status'] = 'PLANNED'


def release_preflight(resources, context):
    # Retain the same owner and lock. finish_run returns its saved result after a lost response.
    for attempt in range(3):
        try:
            return resources.release(context)
        except (IntegrationError, ConnectionError, TimeoutError) as error:
            if isinstance(error, IntegrationError) and error.code not in {
                    'NETWORK_ERROR', 'HTTP_502', 'HTTP_503', 'HTTP_504'}:
                raise
            if attempt == 2:
                raise
            sleep(0.5 * (attempt + 1))


def _group_limit(path, previous):
    try:
        value = int(path.read_text(encoding='utf-8-sig').strip())
        if value < 1:
            raise ValueError
        return value
    except FileNotFoundError:
        return previous
    except (OSError, ValueError):
        print(f'共享造数组上限读取失败，保留上次设置：{previous or "不限制"}', flush=True)
        return previous


def preprocess(options, *, evaluator=None, data_agent=None):
    source = ScenarioSource(options.source, limit=options.limit)
    if data_agent is not None:
        environment = data_agent.environment
    else:
        from tools.direct_environment import DirectEnvironment
        environment = DirectEnvironment(options.runtime, signing_key=_settings().get('DATA_CONTROL_SIGNING_KEY') or None)
    catalog = environment.planning_catalog()
    relation_snapshot = environment.prepare_relations(catalog)
    shared_parents = shared_primary_keys(environment, catalog)
    target_catalog = {table: dict(info, shared_primary_key_parent=shared_parents[table])
                      if table in shared_parents else info for table, info in catalog.items()}
    platform = get_platform(environment)
    evaluator = evaluator if evaluator is not None else ScenarioEvaluator(platform=platform)
    manifest = {'version': 1, 'mode': 'preprocess', 'executable': False,
                'documents': [], 'input_errors': source.input_errors, 'skipped_files': source.skipped_files}
    if isinstance(relation_snapshot, dict):
        manifest['relation_snapshot'] = relation_snapshot
    inputs = list(source)
    for document in inputs:
        manifest['documents'].append({
            'document_id': str(uuid4()), 'scenario_id': document.scenario_id, 'title': document.title,
            'source_path': document.source_path, 'source_hash': document.source_hash,
            'case_ids': [case.case_id for case in document.cases],
            'status': 'PENDING', 'setup_executed': False, 'platform': platform.name,
            'relation_snapshot': manifest.get('relation_snapshot', {})})
    if options.resume:
        saved = json.loads(options.output.read_text(encoding='utf-8'))
        keys = ('scenario_id', 'source_path', 'source_hash', 'case_ids', 'platform')
        def identities(plan):
            return [tuple(d[k] for k in keys) for d in plan['documents']]
        if (any(saved.get(k) != manifest.get(k) for k in ('version', 'mode', 'relation_snapshot',
                                                          'input_errors', 'skipped_files'))
                or identities(saved) != identities(manifest)):
            raise ValueError('断点与当前输入、用例范围或数据库关系不一致')
        if any(d.get('release_error') or d['status'] == 'BLOCKED' for d in saved['documents']):
            raise ValueError('断点含未确认释放的预检资源，禁止续跑')
        if 'scenario_plan' in saved and 'features' not in saved['scenario_plan']:
            print('沿用旧断点已保存的造数组及依赖，不生成业务集合。使用新输出目录可重新进行语义分组。')
        manifest = saved

    limit_path = options.output.with_name('max-group-size.txt')
    if options.max_group_size is not None:
        write_text(str(options.max_group_size), limit_path)
    marker = options.output.with_name('pause.request')
    def checkpoint():
        paused = marker.exists()
        if paused:
            manifest['paused'] = True
        else:
            manifest.pop('paused', None)
        write_json(manifest, options.output)
        if paused:
            from tools.review_report import generate_report
            report = generate_report(options.output)
            marker.unlink(missing_ok=True)
            print('预处理已暂停，阶段报告：' + str(report))
        return paused

    pairs = list(zip(inputs, manifest['documents']))
    for document, item in pairs:
        if item['status'] != 'PENDING':
            continue
        if marker.exists() and checkpoint():
            return 2
        try:
            evidence = options.output.parent / 'evidence' / ('initial__' + item['document_id'])
            item['analysis'] = evaluator.build_scenario_plan(document, catalog=target_catalog, evidence_dir=evidence)
            item['target_conditions'] = resource_intent(item['analysis'].get('resource_intent'), catalog=catalog,
                                                        identity_only=True) or []
            item['status'] = 'ANALYZED'
        except Exception as error:
            item.update(status='FAIL', error=str(error))
        if checkpoint():
            return 2
    documents = [(doc, item) for doc, item in pairs if 'target_conditions' in item]
    reserved = set(manifest.get('reserved_ids', []))
    reserved.update(target['row_id'] for _, item in documents for target in item['target_conditions']
                    if target['row_id'])
    if options.resume and 'reserved_ids' not in manifest:
        # Earlier checkpoints recorded allocations only in accepted SQL footprints.
        plans = [item.get('sql_plan') or {} for _, item in documents]
        plans.extend(manifest.get('group_plans', {}).values())
        for plan in plans:
            for row in plan.get('sql_footprint', {}).get('writes', []):
                identity = literal(str(row['values'].get('id', '')))
                if identity is not None:
                    reserved.add(identity)
    if 'scenario_plan' not in manifest:
        summaries = [dict(item, checks=[[case.name, case.expected[:80]] for case in doc.cases])
                     for doc, item in documents]
        manifest['scenario_plan'] = plan_scenarios(summaries, evaluator.model, catalog=target_catalog)
        if 'warning' in manifest['scenario_plan']:
            print('跨文档规划提示：' + manifest['scenario_plan']['warning'])
        for _, item in documents:
            try:
                item['target_conditions'] = allocate_targets(item['document_id'], item['analysis'], reserved=reserved,
                                                            occupied=environment.target_occupied,
                                                            shared_parents=shared_parents)
            except Exception as error:
                item.update(status='FAIL', error=str(error))
    if checkpoint():
        return 2

    halted = False
    scenario = manifest['scenario_plan']
    planned = {item['document_id'] for _, item in documents if item['status'] == 'PLANNED'}
    confirmed_layers = [layer for layer in scenario['groups'] if planned.issuperset(layer['members'])]
    document_ids = {item['document_id']: item['scenario_id'] for _, item in documents}
    for _, item in documents:
        if item['status'] != 'ANALYZED':
            continue
        item['analysis']['dependencies'] = [e['before'] for e in scenario['dependencies']
                                            if e['after'] == item['document_id']]
    carry = pruned_carry = None
    separate_batches = set()
    pending = deque(planning_units(documents, scenario['groups']))
    while pending:
        unit, layers = pending.popleft()
        previous, carry = carry, None
        pruned_plan, pruned_carry = pruned_carry, None
        limit = _group_limit(limit_path, scenario.get('max_group_size'))
        if limit != scenario.get('max_group_size'):
            scenario['max_group_size'] = limit
            print(f'共享造数组上限：{limit} 篇', flush=True)
        if not halted and limit and len(unit) > limit:
            original = layers
            (unit, layers), rest = split_unit(unit, original, limit, scenario.get('features', ()))
            pending.appendleft(rest)
            scenario['groups'] = [g for g in scenario['groups'] if g not in original] + layers + rest[1]
            previous = pruned_plan = None
            print(f'按上限 {limit} 拆组：本次 {len(unit)} 篇，剩余 {len(rest[0])} 篇', flush=True)
        items = [item for _, item in unit]
        if halted:
            for item in items:
                item.update(status='BLOCKED', error='上一预检资源未确认释放')
            continue
        first = items[0]
        group_id = str(uuid4()) if layers else None
        run_id = group_id or str(uuid4())
        identity = group_id or first['document_id']
        label = 'group' if layers else Path(first['source_path']).stem
        evidence = options.output.parent / 'evidence' / (label + '__' + identity[:8])
        for item in items:
            item['evidence_dir'] = str(evidence)
        context = RunContext(run_id, group_id or first['scenario_id'], evidence,
                             plan_hash([d['source_hash'] for d in items]) if layers else first['source_hash'])
        retry = failed = None
        excluded = set()
        failed_batch = []
        started = False
        originals = items
        group = plan = None
        try:
            if data_agent is None:
                from tools.direct_data import DirectDataAgent
                from tools.opencode_sql import OpenCodeSQLGenerator
                data_agent = DirectDataAgent(environment, OpenCodeSQLGenerator(
                    environment=environment, temporary_probes=True))
            if layers:
                try:
                    group = GroupPlanning(items, layers, platform)
                    group.separate_batches = separate_batches.intersection(group.docs)
                except ValueError as error:
                    raise DataPlanRejected(str(error)) from error
                items = list(group.docs.values())
            targets = group.targets if group else first['target_conditions']
            ids = PlanningIDs(environment, identity, catalog, reserved, targets, group=group, document=first)
            if group and previous:
                group.sql_batches = SQLBatches(group, group.separate_batches)
                group.sql_batches.resume(previous[0], ids, previous[1])
            proposed_edges = list(scenario['dependencies'])

            def request_for(members):
                selected, paths = unit, []
                if group:
                    selected = [(doc, group.docs[item['document_id']]) for doc, item in unit
                                if item['document_id'] in members]
                    paths = [dict(layer, members=[m for m in layer['members'] if m in members])
                             for layer in group.layers if set(layer['members']).intersection(members)]
                request = _request(selected, context, paths)
                edges = [e for e in proposed_edges if e['after'] in members or e['before'] in members]
                visible = set(members) | {e[k] for e in edges for k in ('before', 'after')}
                mapping = {key: value for key, value in document_ids.items() if key in visible}
                request += '\n【本批及关联文档 document_id 与原文编号】' + prompt_json(mapping)
                if not group:
                    request += '\n【当前 document_id】' + identity
                if edges:
                    request += '\n【初评依赖】' + prompt_json(edges)
                return request

            request = '' if group else request_for([identity])
            started = True
            options_for_plan = {'group': group, 'batch_request': request_for} if group else {'document': first}
            if group and pruned_plan and set(pruned_plan['testData']) == set(group.docs):
                options_for_plan['pruned_plan'] = pruned_plan
            prepared = data_agent.prepare(request, context, target_conditions=targets, ui_catalog=catalog,
                                          dependency_context=(document_ids, proposed_edges), id_allocator=ids,
                                          **options_for_plan)
            plan = data_agent.describe(prepared)
            if isinstance(relation_snapshot, dict):
                plan['relation_snapshot'] = relation_snapshot
            if plan['status'] == 'FAIL':
                failed_batch = plan.get('failed_batch', [])
                failed = plan.get('failed_document_id')
                raise DataPlanRejected(plan['reason'])
            if group:
                items = list(group.docs.values())
            _compile(items, plan, catalog, environment, group_id, group, shared_parents)
            if group:
                review = {'groups': group.layers}
                rejected = check_sharing(review, items)
                if rejected:
                    group.reject_sharing(review['sharing_warning'], rejected)
        except Exception as error:
            active = group.sql_batches if group else None
            batch_error = (active and active.current and isinstance(error, IntegrationError)
                           and error.service == 'OpenCode' and error.code in BATCH_FAILURES)
            if layers and (isinstance(error, DataPlanRejected) or batch_error):
                retry = str(error)
                if isinstance(error, SharingConflict):
                    excluded = error.excluded
                elif not failed_batch and active and active.current:
                    failed_batch = list(active.current)
                    if len(failed_batch) == 1:
                        failed = failed_batch[0]
            else:
                for item in originals:
                    item.update(status='FAIL', error=str(error))
        finally:
            if started:
                try:
                    release_preflight(environment.resources, context)
                except Exception as error:
                    halted = True
                    for item in originals:
                        item.update(status='FAIL', release_error=str(error))
                        item.setdefault('error', retry or '预检资源未确认释放')
        if not halted and retry is None and all(item['status'] == 'PLANNED' for item in items):
            scenario['dependencies'] = proposed_edges
        if layers and not halted and retry is not None:
            record = {'reason': retry, 'evidence_dir': str(evidence)}
            if failed_batch:
                record['failed_batch'] = failed_batch
                if group and group.sql_batches and not group.changes and not ids.revised:
                    carry = group.sql_batches, ids.issued
            if excluded or failed in layers[0]['members']:
                if excluded:
                    # Only a validated, pruned candidate can carry IDs across exclusion.
                    carry = None
                    layers_to_keep = group.layers
                else:
                    excluded = {failed}
                    layers_to_keep = layers
                reduced = without_members(layers_to_keep, excluded)
                if (group and reduced and plan and plan.get('validation_status') == 'PAIR_PREFLIGHT_PASSED'):
                    try:
                        pruned_carry = group.prune_plan(plan, reduced, excluded)
                    except (ValueError, KeyError, TypeError):
                        pruned_carry = None
                scenario['groups'] = [g for g in scenario['groups'] if g not in layers] + reduced
                removed = [m for m in layers[0]['members'] if m in excluded]
                scenario.setdefault('fallbacks', []).append(dict(record, members=removed))
                remaining = []
                for pair in unit:
                    key = pair[1]['document_id']
                    if key in excluded:
                        pending.append(([pair], []))
                    else:
                        remaining.append(pair)
                if remaining:
                    pending.appendleft((remaining, reduced))
            elif len(unit) > 2 and set(failed_batch) - separate_batches:
                # Retry in a fresh context. Singleton SQL batches still share one setup and lease.
                separate_batches.update(failed_batch)
                scenario.setdefault('batch_retries', []).append(record)
                pending.appendleft((unit, layers))
            else:
                carry = None
                scenario['groups'] = [g for g in scenario['groups'] if g not in layers]
                scenario.setdefault('fallbacks', []).append(dict(record, members=layers[0]['members']))
                pending.extendleft(([pair], []) for pair in reversed(unit))
        elif layers and all(item['status'] == 'ANALYZED' for item in originals):
            for original, compiled in zip(originals, items):
                original.update(compiled)
            manifest.setdefault('group_plans', {})[identity] = plan
            if group.changes:
                scenario['groups'] = [g for g in scenario['groups'] if g not in layers] + group.layers
                scenario.setdefault('revisions', []).append({'initial': layers, 'final': group.layers})
            confirmed_layers.extend(group.layers)
        manifest['reserved_ids'] = sorted(reserved)
        if not halted and checkpoint():
            return 2

    manifest.pop('reserved_ids', None)
    ready = [item for item in manifest['documents'] if item['status'] == 'PLANNED']
    # Each accepted unit passed check_sharing before commit. Cross-unit collision locks
    # apply to its lease as a whole and must not become conflicts between its members.
    scenario['groups'] = confirmed_layers
    shared = {member for layer in confirmed_layers for member in layer['members']}
    scenario['independent'] = [d['document_id'] for d in ready if d['document_id'] not in shared]
    protect_collisions(ready, manifest.get('group_plans'))
    for item in ready:
        item['plan_hash'] = plan_hash({key: item[key] for key in DOCUMENT_PLAN_FIELDS})
    recommend_order(manifest)
    write_json(manifest, options.output)
    if options.conflict_report:
        report_path = options.output.parent / 'conflicts.json'
        write_json(conflict_report(manifest), report_path)
        print('冲突报告：' + str(report_path))
    print('预处理计划：' + str(options.output))
    return int(not manifest['documents'] or bool(source.input_errors)
               or any(item['status'] != 'PLANNED' for item in manifest['documents']))
