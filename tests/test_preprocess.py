from tests.support import cleanup_sql, logical_snapshot
import json
from contextlib import redirect_stderr
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from cli import parse_options
from exceptions import IntegrationError
from schemas import PreparedData, RunContext
from tools.direct_data import DirectDataAgent
from runtime.resource_locks import tag_resources

from tools.direct_environment import DirectEnvironment


def scene(requirements='', *, share=False):
    return {'document': 'demo', 'base_scene': 'project > board', 'can_share_base': share,
            'data_requirements': requirements, 'shared_states': [], 'login_tables': []}


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'data/scenarios/board/fc-board-filter-members.md'
CATALOG = {table: {'primary_key': ['id'], 'id_type': 'int8', 'foreign_keys': []}
           for table in ('board', 'card', 'project', 'user_account')}


class PreprocessTests(unittest.TestCase):
    LAST_BATCH_FAILURES = ('BROWSER_DISABLED_BY_USER', 'HTTP_502', 'DOOM_LOOP', 'PROCESS_FAILED', 'format')

    def test_shared_primary_target_allocation_flows_into_sql_validation(self):
        from workflow.preprocess import preprocess
        for count in (1, 3):
            with self.subTest(child_targets=count), TemporaryDirectory() as directory:
                options = parse_options(['preprocess', str(SOURCE), '--limit', '1', '--output', directory])
                evaluator, agent = Mock(), Mock()
                env = agent.environment
                catalog = {t: {'primary_key': ['id'], 'id_type': 'int8', 'foreign_keys': []}
                           for t in ('user_account', 'user_prefs')}
                catalog['user_prefs']['foreign_keys'] = [
                    {'columns': ['id'], 'keys': ['id'], 'schema': 'public', 'table': 'user_account'}]
                env.planning_catalog.return_value = catalog
                env.prepare_relations.return_value = env.relation_snapshot = {'relations': []}
                env.target_occupied.return_value = False
                env.occupied_ids.return_value = set()
                env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'NO', 'generated': 'NEVER'}]}
                env.scope_metadata.return_value = {t: {'unique': [['id']]} for t in catalog}
                def identify(document, *, catalog, evidence_dir):
                    self.assertEqual(catalog['user_prefs']['shared_primary_key_parent'], 'user_account')
                    targets = [{'key': 'prefs' + str(i), 'kind': 'user_prefs', 'binding': False,
                                'scope': 'ROW', 'row_id': None, 'requirements': [], 'evidence': '偏好'} for i in range(count)]
                    targets += [{'key': 'user', 'kind': 'user_account', 'binding': False, 'scope': 'ROW',
                                 'row_id': None, 'requirements': [], 'evidence': '用户'}]
                    return {'resource_intent': targets, 'scene': scene()}
                evaluator.build_scenario_plan.side_effect = identify
                def generate(request, context, *, target_conditions, ui_catalog, id_allocator, document, dependency_context):
                    parent_ids = sorted(n for table, n in id_allocator.targets if table == 'user_account')
                    footprint = {'writes': [{'table': 'user_account', 'values': {'id': n}, 'count': 1} for n in parent_ids]
                                 + [{'table': 'user_prefs', 'values': {'id': t['row_id']}, 'count': 1}
                                    for t in target_conditions if t['kind'] == 'user_prefs'], 'cleanup_tables': []}
                    self.assertEqual(len(parent_ids), count)
                    id_allocator.validate(footprint)
                    agent.describe.return_value = {'status': 'GENERATED', 'sql_footprint': footprint,
                        'validation_status': 'PAIR_PREFLIGHT_PASSED', 'preflight': {'setup_tables': list(catalog)},
                        'uiAccess': {'reads': [], 'writes': [], 'unknown': [], 'targets': {t['key']: 'READ' for t in target_conditions}}}
                    return PreparedData(context.run_id)
                agent.prepare.side_effect = generate
                self.assertEqual(preprocess(options, evaluator=evaluator, data_agent=agent), 0)
                item = json.loads(options.output.read_text(encoding='utf-8'))['documents'][0]
                self.assertEqual(item['resources']['setup_tags'], ['user_account', 'user_prefs'])
                self.assertFalse(item['resources']['exclusive'])
                self.assertEqual(len(item['sql_plan']['sql_footprint']['writes']), count * 2)

    def test_free_targets_avoid_explicit_ids_in_later_documents(self):
        from uuid import UUID
        from workflow.preprocess import preprocess
        with TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'input'
            source.mkdir()
            for name in ('a', 'b'):
                (source / (name + '.md')).write_text(SOURCE.read_text(encoding='utf-8'), encoding='utf-8')
            evaluator = Mock()
            evaluator.model.plan_features.return_value = {
                'features': [dict(name='测试', members=[1, 2], reasons=['同一操作'] * 2)]}
            evaluator.model.plan_scenarios.return_value = {'groups': [], 'dependencies': []}
            evaluator.build_scenario_plan.side_effect = [
                {'resource_intent': [{'key': 'board', 'kind': 'board', 'binding': binding, 'scope': 'ROW',
                  'row_id': identity, 'mode': 'READ', 'requirements': []}],
                 'scene': scene(), 'access': {'writes': [], 'unknown': []}}
                for binding, identity in [(False, None), (True, '1')]]
            agent = Mock()
            agent.environment.planning_catalog.return_value = CATALOG
            agent.environment.target_occupied.return_value = False
            agent.prepare.side_effect = RuntimeError('SQL generation omitted in allocation test')
            options = parse_options(['preprocess', str(source), '--output', str(root / 'out')])
            with patch('workflow.preprocess.uuid4', side_effect=[
                    UUID('00000000-0000-4000-8000-000000000001'),
                    UUID('00000000-0000-4001-8000-000000000001'),
                    UUID('00000000-0000-4002-8000-000000000001'),
                    UUID('00000000-0000-4003-8000-000000000001')]):
                preprocess(options, evaluator=evaluator, data_agent=agent)
            documents = json.loads(options.output.read_text(encoding='utf-8'))['documents']
            self.assertEqual(documents[0]['target_conditions'][0]['row_id'], '2')
            self.assertEqual(documents[1]['target_conditions'][0]['row_id'], '1')

    def test_command_writes_to_output_directory_and_rejects_execution_options(self):
        with TemporaryDirectory() as directory:
            options = parse_options(['preprocess', str(SOURCE), '--output', directory])
            self.assertEqual(options.command, 'preprocess')
            self.assertEqual(options.output, Path(directory).resolve() / 'preprocess-plan.json')
            for extra in (['--workers', '2'], ['--resume', directory], ['--plan-only'], ['--max-group-size', '0'],
                          ['--max-group-size', '-1']):
                with self.subTest(extra=extra), redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                    parse_options(['preprocess', str(SOURCE), *extra])
            with redirect_stderr(StringIO()), self.assertRaises(SystemExit):
                parse_options(['preprocess', str(SOURCE), '--output', str(Path(directory) / 'plan.json')])

    def run_preprocess(self, directory, *, grouped=False, fail_first=False, release_error=False, needs_data=True,
                       prepare_error=False, limit=None, no_database=False, pause_at=None, prune_mismatch=False):
        from workflow.preprocess import preprocess
        source = Path(directory) / 'input'
        source.mkdir()
        count = 19 if grouped == 'isolate' else 3 if grouped in ('locate', 'single', 'feedback', *self.LAST_BATCH_FAILURES) else 2
        if grouped in ('partial', 'writer'):
            count = 4
        if grouped == 'live':
            count = 9
        indexes = list(range(1, count + 1))
        for name in 'abcdefghijklmnopqrs'[:count]:
            (source / (name + '.md')).write_text(SOURCE.read_text(encoding='utf-8'), encoding='utf-8')
        args = ['preprocess', str(source), '--output', str(Path(directory) / 'out')]
        if grouped == 'live':
            args.extend(['--max-group-size', '5'])
        options = parse_options(args + (['--limit', str(limit)] if limit else []))
        evaluator, env, generator = Mock(), Mock(), Mock()
        env.planning_catalog.return_value = CATALOG
        env.target_occupied.return_value = False
        env.state = {'id': 'test'}
        env.connect.return_value.config.data_source_id = 1
        env.registered_tables = Mock(return_value=[])
        env.occupied_ids.return_value = set()
        env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'NO', 'generated': 'NEVER'}]}
        env.scope_metadata.return_value = {table: {'unique': [['id']]} for table in CATALOG}
        env.resources.dry_run_pair.return_value = {'ok': True, 'registered_rows': 1, 'rolled_back': True}
        calls = []

        def analyze(document, *, catalog, evidence_dir):
            calls.append('analyze')
            if pause_at == 'initial' and len(calls) == 1:
                options.output.with_name('pause.request').touch()
            if fail_first and calls.count('analyze') == 1:
                raise IntegrationError('DeepSeek', 'INVALID_SCENARIO_PLAN')
            initial = scene('a card' if needs_data else '', share=True)
            if grouped == 'serial':
                initial['shared_states'] = [dict(key='state.channel', mode='mutex', reason='独立目标共用写入通道')]
            return {'scene': initial, 'resource_intent': []}

        evaluator.model.plan_features.return_value = {
            'features': [dict(name='卡片', members=indexes, reasons=['操作卡片'] * count)]}

        def group(summaries, candidates, *, features, feedback=None):
            calls.append('group')
            self.assertEqual(candidates, [dict(base_scene='project > board', members=indexes,
                                               candidate_id='C1', paths=['project > board', 'project'])])
            path = 'project > board' if grouped == 'split' else 'project'
            decision = 'REJECT' if not grouped else 'SHARE' if grouped == 'split' else 'SHORTEN'
            return {'reviews': [dict(candidate_id='C1', decision=decision,
                                     reasons=['看板可共享'] if decision == 'SHARE' else ['看板隔离', '项目审核依据'])],
                    'groups': [{'members': indexes, 'base_scene': path, 'independent_logins': True}] if grouped else [],
                    'dependencies': []}

        auxiliary_id_before_pause = []

        def generate(request, context, *, id_allocator, group_members=()):
            calls.append('sql')
            if pause_at == 'sql' and calls.count('sql') == 1:
                options.output.with_name('pause.request').touch()
            mapping = json.loads(request.split('【本批及关联文档 document_id 与原文编号】')[1].splitlines()[0])
            if group_members:
                self.assertEqual(set(mapping), set(group_members))
            else:
                current_doc = request.split('【当前 document_id】')[1].splitlines()[0]
                self.assertEqual(set(mapping), {current_doc})
            self.assertEqual(request.count('No browser probes.'), 1)
            self.assertEqual(request.count('field、value、reason'), 1)
            if group_members and grouped in ('isolate', 'locate') and calls.count('sql') == 1:
                generator.describe.return_value = {'status': 'FAIL', 'reason': 'probe failed'}
                if grouped == 'isolate':
                    generator.describe.return_value['failed_document_id'] = group_members[0]
                return PreparedData(context.run_id)
            if grouped == 'locate' and calls.count('sql') == 2:
                self.assertEqual(len(group_members), 1)
                generator.describe.return_value = {'status': 'FAIL', 'reason': 'confirmed'}
                return PreparedData(context.run_id)
            if grouped == 'feedback':
                self.assertEqual('【上一候选的校验反馈】' in request, calls.count('sql') == 3)
                if calls.count('sql') == 2:
                    generator.describe.return_value = {'status': 'GENERATED', 'inspectedTables': [], 'setupSql': 'BAD'}
                    return PreparedData(context.run_id)
            if grouped == 'single' and group_members:
                if len(group_members) > 1:
                    generator.describe.return_value = {'status': 'GENERATED', 'testData': {}, 'uiAccess': {}}
                    return PreparedData(context.run_id)
                if calls.count('sql') == 3:
                    generator.describe.return_value = {'status': 'FAIL', 'reason': 'confirmed'}
                    return PreparedData(context.run_id)
            if group_members and grouped in self.LAST_BATCH_FAILURES and calls.count('sql') > 2:
                if grouped != 'format':
                    raise IntegrationError('OpenCode', grouped)
                generator.describe.return_value = {'status': 'GENERATED', 'inspectedTables': [], 'setupSql': 'BAD'}
                return PreparedData(context.run_id)
            if group_members and grouped == 'reject':
                generator.describe.return_value = {'status': 'GENERATED', 'testData': {}, 'uiAccess': {}}
                return PreparedData(context.run_id)
            if group_members:
                self.assertEqual(request.count('"data_requirements":"a card"'), len(group_members))
                members = json.loads(request.split('【共享层级】')[1].splitlines()[0])[0]['members']
                self.assertEqual(tuple(members), group_members)
                if grouped == 'live' and calls.count('sql') == 1:
                    self.assertEqual(len(members), 5)
                    options.output.with_name('max-group-size.txt').write_text('2', encoding='utf-8')
                if grouped == 'truncated' and len(members) == 2:
                    raise IntegrationError('OpenCode', 'INCOMPLETE_OUTPUT')
                reuse = None
                if '【SQL 规划批次】' in request:
                    reuse = json.loads(request.split('【SQL 规划批次】')[1].splitlines()[0])[0]['reuse_id']
                project = reuse or id_allocator.allocate('project', 1)['ids'][0]
                cards = id_allocator.allocate('card', len(members))['ids']
                setup = '' if reuse else f'INSERT INTO public.project (id) VALUES ({project}); '
                setup += 'INSERT INTO public.card (id,project_id) VALUES ' + ','.join(
                    f'({card},{project})' for card in cards) + ';'
                rows = 4 if grouped == 'feedback' else count if grouped in ('isolate', 'locate') else 3
                env.resources.dry_run_pair.return_value.update(registered_rows=len(members) + 1 if grouped == 'live' else rows)
                env.scope_metadata.return_value['card']['parents'] = {'project_id': 'project'}
                generator.describe.return_value = {
                    'status': 'GENERATED', 'reason': 'shared', 'inspectedTables': ['project', 'card'],
                    'setupSql': setup, 'teardownSql': cleanup_sql(['card'] if reuse else ['card', 'project']),
                    'expectedSetupRows': len(cards) + int(not reuse),
                    'testData': {m: {'extra': {'card': [c]}} for m, c in zip(members, cards)},
                    'uiAccess': {m: {'reads': ['project'], 'writes': ['card'], 'unknown': [],
                                     'targets': {}} for m in members}}
                if grouped == 'split':
                    id_allocator.split_shared(members[0], 'board', '需修改该层')
                    generator.describe.return_value['corrections'] = [
                        dict(document_id=members[0], field='shared_states', reason='验收依赖集合',
                             value=[dict(key='user_account', mode='stable', impact='global', reason='核对总数')])]
                if grouped == 'global':
                    generator.describe.return_value['corrections'] = [
                        dict(document_id=members[0], field='shared_states', reason='跨账号生效',
                             value=[dict(key='global', mode='modify', reason='全局写入')])]
                if grouped in ('partial', 'writer'):
                    env.resources.dry_run_pair.return_value.update(registered_rows=len(members) + 1)
                    if len(members) == 4:
                        if grouped == 'writer':
                            generator.describe.return_value['uiAccess'][members[0]]['writes'] = ['project']
                        else:
                            if not prune_mismatch:
                                env.resources.dry_run_pair.side_effect = [
                                    dict(env.resources.dry_run_pair.return_value, registered_rows=n) for n in (5, 4, 1)]
                            generator.describe.return_value['corrections'] = [
                                dict(document_id=members[2], field='dependencies', value=[members[1]], reason='order'),
                                dict(document_id=members[0], field='shared_states', reason='稳定目录',
                                     value=[dict(key='board', mode='stable', impact='global', reason='核对总数')])]
                            for m in members[1:]:
                                generator.describe.return_value['uiAccess'][m]['writes'].append('board')
                if grouped == 'conflict':
                    env.scope_metadata.return_value['card']['unsupported_unique'] = True
                return PreparedData(context.run_id)
            self.assertRegex(context.evidence_dir.name, r'^[a-s]__[0-9a-f]{8}$')
            current_doc = request.split('【当前 document_id】')[1].splitlines()[0]
            self.assertTrue(context.evidence_dir.name.endswith('__' + current_doc[:8]))
            if prepare_error:
                raise IntegrationError('OpenCode', 'ORIGINAL_FAILURE')
            env.resources.dry_run_pair.return_value.update(registered_rows=1)
            self.assertIn('原始操作步骤', request)
            self.assertEqual(request.count('【评估阶段提出的数据需求】'), 1)
            self.assertIn('独立临时身份', request)
            self.assertIn('"base_scene":"project > board"', request)
            self.assertIn('"can_share_base":true', request)
            self.assertEqual(request.count('"data_requirements"'), 1)
            generator.describe.return_value = {
                'status': 'GENERATED', 'reason': 'candidate', 'inspectedTables': ['card'],
                'setupSql': "INSERT INTO public.card (id,name) VALUES (1,'test');",
                'teardownSql': cleanup_sql(), 'expectedSetupRows': 1,
                'testData': {},
                'uiAccess': {'reads': [] if no_database else ['board'], 'writes': ['card'] if needs_data else [],
                             'unknown': [], 'targets': {}}}
            if not needs_data:
                generator.describe.return_value.update(setupSql='', teardownSql='', expectedSetupRows=0,
                                                       dataSummary='无需前置造数', reason='现有界面条件足够')
            else:
                if pause_at == 'sql' and calls.count('sql') == 2:
                    self.assertIn(auxiliary_id_before_pause[0], id_allocator.reserved)
                auxiliary_id = id_allocator.allocate('card', 1)['ids'][0]
                auxiliary_id_before_pause.append(auxiliary_id)
                generator.describe.return_value['setupSql'] = (
                    "INSERT INTO public.card (id,name) VALUES (%s,'test');" % auxiliary_id)
            return PreparedData(context.run_id)

        evaluator.build_scenario_plan.side_effect = analyze
        evaluator.model.plan_scenarios.side_effect = group
        generator.prepare.side_effect = generate
        if release_error:
            env.resources.release.side_effect = RuntimeError('release failed')
        class BrowserlessDataAgent(DirectDataAgent):
            def prepare(self, request, context, **kwargs):
                return super().prepare(request + '\nNo browser probes.', context, **kwargs)

        agent = BrowserlessDataAgent(env, generator)
        with patch('tools.opencode_browser.OpenCodeBrowser.execute', side_effect=AssertionError('execution forbidden')):
            if pause_at:
                options.output.parent.mkdir()
                self.assertEqual(preprocess(options, evaluator=evaluator, data_agent=agent), 2)
                saved = json.loads(options.output.read_text(encoding='utf-8'))
                self.assertTrue(saved['paused'])
                self.assertTrue(options.output.with_name('review-report.md').is_file())
                self.assertEqual(env.resources.release.call_count, int(pause_at == 'sql'))
                if pause_at == 'sql' and not grouped:
                    saved.pop('reserved_ids')
                    options.output.write_text(json.dumps(saved), encoding='utf-8')
                options = parse_options(args + ['--resume'])
                changed = source / 'a.md'
                original = changed.read_bytes()
                changed.write_bytes(original + b'\nchanged')
                with self.assertRaisesRegex(ValueError, '断点'):
                    preprocess(options, evaluator=evaluator, data_agent=agent)
                self.assertEqual(json.loads(options.output.read_text(encoding='utf-8')), saved)
                changed.write_bytes(original)
            result = preprocess(options, evaluator=evaluator, data_agent=agent)
        self.assertFalse(env.resources.execute_setup.called)
        if limit is None and not fail_first:
            self.assertEqual(calls[:count + 2], ['analyze'] * count + ['group', 'sql'])
            evaluator.model.plan_scenarios.assert_called_once()
        else:
            evaluator.model.plan_scenarios.assert_not_called()
        if grouped in ('isolate', 'locate'):
            self.assertEqual(generator.prepare.call_count, 1 if release_error else 3 if grouped == 'isolate' else 5)
        elif grouped in ('single', 'feedback'):
            self.assertEqual(generator.prepare.call_count, 6 if grouped == 'single' else 4)
        elif grouped in self.LAST_BATCH_FAILURES:
            self.assertEqual(generator.prepare.call_count, 5 if grouped == 'format' else 4)
        elif grouped == 'reject':
            self.assertEqual(generator.prepare.call_count, 2 if release_error else 4)
        elif grouped in ('partial', 'writer'):
            expected_calls = 3 if prune_mismatch else 2
            self.assertEqual(generator.prepare.call_count, expected_calls if grouped == 'partial' else 4)
        elif grouped in ('conflict', 'global', 'truncated'):
            self.assertEqual(generator.prepare.call_count, 3)
        elif grouped == 'live':
            self.assertEqual(generator.prepare.call_count, 3)
        elif not prepare_error:
            self.assertEqual(generator.prepare.call_count, 1 if grouped else sum(d['status'] != 'BLOCKED' and 'analysis' in d
                                                             for d in json.loads(options.output.read_text(encoding='utf-8'))['documents']))
        return result, json.loads(options.output.read_text(encoding='utf-8')), env

    def test_incomplete_live_update_keeps_previous_limit(self):
        from workflow.preprocess import _group_limit
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'max-group-size.txt'
            self.assertIsNone(_group_limit(path, None))
            for value in ('', '0', '3.5', '-1'):
                path.write_text(value, encoding='utf-8')
                self.assertEqual(_group_limit(path, 5), 5)
            path.write_text('1', encoding='utf-8-sig')
            self.assertEqual(_group_limit(path, 5), 1)

    def test_live_group_size_applies_to_unstarted_members(self):
        with TemporaryDirectory() as directory:
            result, plan, env = self.run_preprocess(directory, grouped='live')
            self.assertEqual(result, 0)
            self.assertEqual([len(g['testData']) for g in plan['group_plans'].values()], [5, 2, 2])
            self.assertEqual(env.resources.dry_run_pair.call_count, 3)
            self.assertEqual(plan['scenario_plan']['max_group_size'], 2)
            self.assertEqual(len(plan['scenario_plan']['features'][0]['members']), 9)
            from runtime.resource_service import validated_documents
            self.assertEqual(len(validated_documents(plan)), 9)

    def test_resume_preserves_analysis_grouping_and_completed_sql(self):
        for phase, grouped in [('initial', False), ('sql', False), ('sql', True)]:
            with self.subTest(phase=phase, grouped=grouped), TemporaryDirectory() as directory:
                result, plan, env = self.run_preprocess(directory, grouped=grouped, pause_at=phase)
                self.assertEqual(result, 0)
                self.assertNotIn('paused', plan)
                self.assertEqual(len(plan['scenario_plan']['groups']), int(grouped))
                self.assertEqual(env.resources.release.call_count, 1 if grouped else 2)
                self.assertTrue(all(d['plan_hash'] for d in plan['documents']))

    def test_split_reuses_one_sql_session_and_exports_verified_scope(self):
        from runtime.resource_service import load_plan
        from tools.review_report import render_report
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='split')
            self.assertEqual(result, 0, manifest['documents'][0].get('error'))
            env.resources.dry_run_pair.assert_called_once()
            load_plan(Path(directory) / 'out/preprocess-plan.json')
            first = manifest['documents'][0]
            self.assertIn('user_account', first['resources']['stable_tags'])
            self.assertEqual(first['analysis']['initial_scene']['base_scene'], 'project > board')
            self.assertEqual(manifest['scenario_plan']['groups'][0]['base_scene'], 'project')
            self.assertIn('需修改该层', render_report(manifest))

    def test_truncation_preserves_one_group_and_one_preflight(self):
        from runtime.resource_service import load_plan
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='truncated')
            self.assertEqual(result, 0, manifest['documents'][0].get('error'))
            a, b = load_plan(Path(directory) / 'out/preprocess-plan.json')
        plan = a['group_plan']
        self.assertEqual(plan, b['group_plan'])
        self.assertEqual(len(plan['sql_batches']), 2)
        self.assertEqual(plan['setupSql'].count('INSERT INTO public.project'), 1)
        self.assertEqual(plan['teardownSql'].count('DELETE FROM public.card'), 1)
        self.assertEqual(plan['expectedSetupRows'], 3)
        env.resources.dry_run_pair.assert_called_once()
        env.resources.release.assert_called_once()

    def test_one_pair_per_shared_group_and_private_handoffs(self):
        from runtime.resource_service import load_plan
        from tools.review_report import render_report
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped=True)
            a, b = manifest['documents']
            self.assertEqual(result, 0, a.get('error'))
            plan_path = Path(directory) / 'out/preprocess-plan.json'
            loaded = load_plan(plan_path)
            self.assertEqual(loaded[0]['group_plan'], loaded[1]['group_plan'])
            manifest['group_plans'][a['sql_plan']['group_id']]['expectedSetupRows'] += 1
            plan_path.write_text(json.dumps(manifest), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, '组级计划哈希'):
                load_plan(plan_path)
        env.resources.dry_run_pair.assert_called_once()
        env.resources.release.assert_called_once()
        self.assertEqual(a['sql_plan']['group_id'], b['sql_plan']['group_id'])
        self.assertEqual(a['sql_plan']['testData']['shared_project'], b['sql_plan']['testData']['shared_project'])
        self.assertNotEqual(a['sql_plan']['testData'], b['sql_plan']['testData'])
        self.assertNotIn('setupSql', a['sql_plan'])
        self.assertEqual(len(manifest['group_plans']), 1)
        self.assertEqual(len(manifest['scenario_plan']['groups']), 1)
        report = render_report(manifest)
        self.assertEqual(report.count('INSERT INTO public.project'), 1)
        self.assertEqual(report.count('整组 3 行'), 2)

    def test_group_global_correction_splits_before_preflight_and_preserves_constraint(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='global')
            self.assertEqual(result, 0)
            self.assertEqual(env.resources.dry_run_pair.call_count, 2)
            self.assertTrue(manifest['documents'][0]['resources']['exclusive'])
            self.assertIn('全局独占', manifest['scenario_plan']['fallbacks'][0]['reason'])

    def test_execution_mutex_preserves_shared_preflight_and_appears_in_report(self):
        from workflow.resource_analysis import conflict_report
        from tools.review_report import render_report
        from runtime.resource_service import load_plan, build_public_plan
        from runtime.stage_four import dispatch_plan
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='serial')
            self.assertEqual(result, 0)
            env.resources.dry_run_pair.assert_called_once()
            self.assertEqual(len(manifest['group_plans']), 1)
            public = dispatch_plan(build_public_plan(load_plan(Path(directory) / 'out/preprocess-plan.json')))
            self.assertEqual(len(public['groups']), 1)
            key, = public['groups']
            expected = [[d] for d in public['groups'][key]['members']]
            self.assertEqual(public['batches'][0]['member_rounds'][key], expected)
            details = conflict_report(manifest)
            self.assertEqual(len(details['conflicts']), 1)
            self.assertEqual(details['feature_schedule']['matrix']['F1']['F1'], '×')
            self.assertIn('组内分轮', render_report(manifest))
            self.assertNotIn('批内文档无资源冲突', render_report(manifest))

    def test_sharing_conflicts_regenerate_three_members_without_serializing_the_fourth(self):
        for mode in ('partial', 'writer'):
            with self.subTest(mode=mode), TemporaryDirectory() as directory:
                result, manifest, env = self.run_preprocess(directory, grouped=mode)
                self.assertEqual(result, 0)
                first, *others = manifest['documents']
                self.assertFalse(first['resources']['exclusive'])
                self.assertNotIn('serial_fallback', first['analysis'])
                self.assertNotIn('group_id', first['sql_plan'])
                group_id, = manifest['group_plans']
                self.assertEqual({d['sql_plan']['group_id'] for d in others}, {group_id})
                plan = manifest['scenario_plan']
                self.assertEqual(plan['groups'][0]['members'], [d['document_id'] for d in others])
                self.assertEqual(plan['fallbacks'][0]['members'], [first['document_id']])
                self.assertEqual(env.resources.release.call_count, 3)
                self.assertEqual(env.resources.dry_run_pair.call_count, 3 if mode == 'partial' else 2)

                self.assertEqual(env.resources.acquire.call_count, 3)
                if mode == 'partial':
                    self.assertEqual(plan['dependencies'], [dict(before=others[0]['document_id'],
                                                                 after=others[1]['document_id'], reason='order')])

    def test_pruned_row_mismatch_replans_without_leaking_dependencies(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='partial', prune_mismatch=True)
            self.assertEqual(result, 0)
            self.assertEqual(env.resources.dry_run_pair.call_count, 4)
            self.assertEqual(manifest['scenario_plan']['dependencies'], [])

    def test_compiled_group_conflict_replans_separately(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='conflict')
        self.assertEqual(result, 0)
        self.assertEqual(env.resources.release.call_count, 3)
        self.assertIn('组内冲突', manifest['scenario_plan']['fallbacks'][0]['reason'])
        self.assertFalse(manifest.get('group_plans'))
        for doc in manifest['documents']:
            self.assertNotIn('group_id', doc['sql_plan'])
            self.assertIn('setupSql', doc['sql_plan'])

    def test_failed_member_uses_own_locks_and_rest_keep_one_lease(self):
        from runtime.resource_service import load_plan, build_public_plan
        for mode in ('isolate', 'locate'):
            with self.subTest(mode=mode), TemporaryDirectory() as directory:
                result, manifest, env = self.run_preprocess(directory, grouped=mode)
                self.assertEqual(result, 0)
                first, *others = manifest['documents']
                self.assertFalse(first['resources']['exclusive'])
                self.assertNotIn('group_id', first['sql_plan'])
                group_id, = manifest['group_plans']
                self.assertEqual({d['sql_plan']['group_id'] for d in others}, {group_id})
                self.assertEqual(manifest['scenario_plan']['fallbacks'][0]['members'], [first['document_id']])
                from runtime.stage_four import dispatch_plan
                public = dispatch_plan(build_public_plan(load_plan(Path(directory) / 'out' / 'preprocess-plan.json')))
                self.assertEqual(public['groups'][group_id]['members'], [d['document_id'] for d in others])
                self.assertEqual(public['batches'], [{'groups': [group_id], 'documents': [first['document_id']]}])
                self.assertEqual(env.resources.dry_run_pair.call_count, 2)

    def test_isolated_failure_does_not_discard_remaining_group(self):
        from runtime.resource_service import load_plan
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='isolate', prepare_error=True)
            self.assertEqual(result, 1)
            self.assertEqual(manifest['documents'][0]['status'], 'FAIL')
            ready = load_plan(Path(directory) / 'out' / 'preprocess-plan.json')
            self.assertEqual(len(ready), 18)
            self.assertEqual({d['sql_plan']['group_id'] for d in ready}, set(manifest['group_plans']))
            self.assertEqual(env.resources.dry_run_pair.call_count, 1)

    def test_unconfirmed_release_stops_member_isolation(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='isolate', release_error=True)
            self.assertEqual(result, 1)
            self.assertNotIn('fallbacks', manifest['scenario_plan'])
            env.resources.release.assert_called_once()
            env.resources.dry_run_pair.assert_not_called()

    def test_last_batch_failure_preserves_two_preceding_batches(self):
        for mode in self.LAST_BATCH_FAILURES:
            with self.subTest(mode=mode), TemporaryDirectory() as directory, patch(
                    'workflow.sql_batches.partition', side_effect=lambda weights: [(m,) for m in weights]):
                result, manifest, env = self.run_preprocess(directory, grouped=mode)
                self.assertEqual(result, 0)
                group, = manifest['group_plans'].values()
                self.assertEqual(len(group['sql_batches']), 2)
                self.assertEqual(group['expectedSetupRows'], 3)
                self.assertEqual(env.resources.dry_run_pair.call_count, 2)
                self.assertFalse(manifest['documents'][-1]['resources']['exclusive'])

    def test_release_retries_only_transport_failures(self):
        from workflow.preprocess import release_preflight
        resources, context = Mock(), Mock()
        glitch = IntegrationError('Chat2DB', 'NETWORK_ERROR')
        resources.release.side_effect = [glitch, glitch, None]
        with patch('workflow.preprocess.sleep'):
            release_preflight(resources, context)
        self.assertEqual(resources.release.call_count, 3)
        resources.release.side_effect = RuntimeError('pending probe')
        with self.assertRaisesRegex(RuntimeError, 'pending probe'):
            release_preflight(resources, context)
        self.assertEqual(resources.release.call_count, 4)

    def test_single_batch_rejection_preserves_remaining_group(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, grouped='single')
            self.assertEqual(result, 0)
            self.assertEqual(len(manifest['scenario_plan']['groups'][0]['members']), 2)
            self.assertFalse(manifest['documents'][0]['resources']['exclusive'])

    def test_batch_repair_feedback_does_not_reach_next_batch(self):
        with TemporaryDirectory() as directory, patch(
                'workflow.sql_batches.partition', side_effect=lambda weights: [(m,) for m in weights]):
            result, manifest, env = self.run_preprocess(directory, grouped='feedback')
            self.assertEqual(result, 0)
            self.assertEqual(len(manifest['group_plans']), 1)

    def test_external_collision_locks_group_without_invalidating_it(self):
        with TemporaryDirectory() as directory:
            with patch('workflow.resource_analysis.collision_tags', side_effect=lambda units:
                       {u['document_id']: {'project'} for u in units}):
                result, manifest, env = self.run_preprocess(directory, grouped=True)
            self.assertEqual(result, 0)
            self.assertEqual(len(manifest['group_plans']), 1)
            for d in manifest['documents']:
                self.assertIn('project', d['resources']['collision_tags'])
            from workflow.resource_analysis import conflict_report
            from tools.review_report import render_report
            self.assertEqual(conflict_report(manifest)['conflicts'], [])
            self.assertIn('文档级冲突对：0', render_report(manifest))

    def test_rejected_pair_falls_back_only_after_clean_release(self):
        for dirty in (False, True):
            with self.subTest(dirty=dirty), TemporaryDirectory() as directory:
                result, manifest, env = self.run_preprocess(directory, grouped='reject', release_error=dirty)
                self.assertEqual(result, int(dirty))
                self.assertFalse(manifest.get('group_plans'))
                self.assertEqual(manifest['scenario_plan']['groups'], [])
                self.assertEqual(bool(manifest['scenario_plan'].get('fallbacks')), not dirty)
                self.assertEqual(env.resources.dry_run_pair.call_count, 0 if dirty else 2)
                self.assertEqual(env.resources.release.call_count, 1 if dirty else 3)

    def test_two_pass_export_keeps_sql_and_source_identity_without_formal_setup(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory)
            self.assertFalse((Path(directory) / 'out/conflicts.json').exists())
        self.assertEqual(result, 0)
        self.assertEqual(len(manifest['documents']), 2)
        self.assertFalse(manifest['executable'])
        self.assertEqual(manifest['scenario_plan']['groups'], [])
        for item in manifest['documents']:
            self.assertEqual(item['status'], 'PLANNED')
            self.assertEqual(Path(item['evidence_dir']).name,
                             Path(item['source_path']).stem + '__' + item['document_id'][:8])
            self.assertEqual(len(item['source_hash']), 64)
            self.assertEqual(item['analysis']['scene'], scene('a card', share=True))
            self.assertEqual(item['sql_plan']['planning']['status'], 'VALIDATED')
            self.assertEqual(item['sql_plan']['validation_status'], 'PAIR_PREFLIGHT_PASSED')
            self.assertIn('INSERT INTO', item['sql_plan']['setupSql'])
            self.assertEqual(item['setup_executed'], False)
        self.assertEqual(env.resources.release.call_count, 2)

    def test_failed_document_is_recorded_and_other_documents_still_plan(self):
        with TemporaryDirectory() as directory:
            result, manifest, _ = self.run_preprocess(directory, fail_first=True)
        self.assertEqual(result, 1)
        self.assertEqual([x['status'] for x in manifest['documents']], ['FAIL', 'PLANNED'])
        self.assertIn('INVALID_SCENARIO_PLAN', manifest['documents'][0]['error'])

    def test_unconfirmed_resource_release_stops_further_sql_planning(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, release_error=True)
        self.assertEqual(result, 1)
        self.assertEqual(manifest['documents'][0]['status'], 'FAIL')
        self.assertEqual(manifest['documents'][1]['status'], 'BLOCKED')
        self.assertEqual(env.resources.acquire.call_count, 1)

    def test_no_data_documents_still_get_sql_agent_ui_scope_without_sql_execution(self):
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, needs_data=False)
        self.assertEqual(result, 0)
        self.assertTrue(all(item['sql_plan'] is None for item in manifest['documents']))
        self.assertEqual(env.resources.acquire.call_count, 2)
        env.resources.dry_run_pair.assert_not_called()
        self.assertTrue(all(item['analysis']['scope_phase'] == 'SQL_AGENT_FINAL' for item in manifest['documents']))

    def test_zero_database_document_retains_summary_for_offline_review(self):
        from tools.review_report import render_report
        from contracts.data_plan import plan_hash
        from contracts.document_scope import DOCUMENT_PLAN_FIELDS
        with TemporaryDirectory() as directory:
            result, manifest, env = self.run_preprocess(directory, needs_data=False, no_database=True)
        self.assertEqual(result, 0)
        env.resources.dry_run_pair.assert_not_called()
        for item in manifest['documents']:
            self.assertIsNone(item['sql_plan'])
            self.assertEqual(item['resources'], tag_resources())
            self.assertEqual(item['analysis']['planning_summary'],
                             {'dataSummary': '无需前置造数', 'reason': '现有界面条件足够'})
            self.assertEqual(item['plan_hash'], plan_hash({k: item[k] for k in DOCUMENT_PLAN_FIELDS}))
        report = render_report(manifest)
        self.assertIn('数据摘要：无需前置造数', report)
        self.assertIn('规划理由：现有界面条件足够', report)

    def test_prepare_and_release_errors_are_both_preserved(self):
        with TemporaryDirectory() as directory:
            result, manifest, _ = self.run_preprocess(directory, prepare_error=True, release_error=True)
        self.assertEqual(result, 1)
        self.assertIn('ORIGINAL_FAILURE', manifest['documents'][0]['error'])
        self.assertEqual(manifest['documents'][0]['release_error'], 'release failed')

    def test_limit_coverage_changes_hash_even_with_same_source_and_sql(self):
        plans = []
        for limit in (1, 2):
            with TemporaryDirectory() as directory, patch('workflow.preprocess.uuid4', return_value=
                    '11111111-1111-4111-8111-111111111111'):
                _, manifest, _ = self.run_preprocess(directory, limit=limit)
            item = manifest['documents'][0]
            self.assertEqual(len(item['case_ids']), limit)
            plans.append(item)
        self.assertEqual(plans[0]['source_hash'], plans[1]['source_hash'])
        self.assertEqual(plans[0]['sql_plan'], plans[1]['sql_plan'])
        self.assertNotEqual(plans[0]['plan_hash'], plans[1]['plan_hash'])

    def test_standalone_preflight_uses_fresh_run_id_on_resume_without_colliding_with_document_id(self):
        from workflow.preprocess import preprocess
        with TemporaryDirectory() as directory:
            _, manifest, env = self.run_preprocess(directory, prepare_error=True)
            doc_id = manifest['documents'][0]['document_id']
            first_run_id = env.resources.acquire.call_args_list[0].args[0].run_id
            self.assertNotEqual(first_run_id, doc_id)
            manifest['documents'][0].update(status='ANALYZED')
            manifest['documents'][0].pop('error', None)
            plan_path = Path(directory) / 'out' / 'preprocess-plan.json'
            plan_path.write_text(json.dumps(manifest, ensure_ascii=False), encoding='utf-8')
            env.resources.acquire.reset_mock()
            options = parse_options(['preprocess', str(Path(directory) / 'input'), '--output',
                                     str(Path(directory) / 'out'), '--resume'])
            agent = Mock(environment=env)
            agent.prepare.side_effect = RuntimeError('stop after acquire check')
            preprocess(options, evaluator=Mock(), data_agent=agent)
            second_run_id = agent.prepare.call_args.args[1].run_id
            self.assertNotEqual(second_run_id, doc_id)
            self.assertNotEqual(second_run_id, first_run_id)

    def test_main_routes_preprocess(self):
        from main import main
        with TemporaryDirectory() as directory:
            options = parse_options(['preprocess', str(SOURCE), '--output', directory])
            with patch('main.parse_options', return_value=options), \
                 patch('workflow.preprocess.preprocess', return_value=0) as run:
                self.assertEqual(main(), 0)
            self.assertEqual(run.call_args.args, (options,))

    def test_export_contains_sql_refined_resources_and_targets_without_conflict_edges(self):
        from workflow.preprocess import preprocess
        from tests.test_document_conflicts import intent, META
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ('a-read', 'b-write', 'c-users'):
                (root / (name + '.md')).write_text(
                    '# Scope\n功能点编码: scope\n## 前置条件\n看板 ID 10\n## 用例列表\n'
                    '### Check\n步骤:\n1. 检查页面\n预期:\n1. 显示正确\n', encoding='utf-8')
            options = parse_options(['preprocess', str(root), '--output', str(root / 'out'), '--conflict-report'])
            evaluator, env, generator = Mock(), Mock(), Mock()
            env.planning_catalog.return_value = CATALOG
            env.target_occupied.return_value = False
            env.state = {'id': 'test'}
            env.connect.return_value.config.data_source_id = 1
            env.registered_tables.return_value = []
            env.occupied_ids.return_value = set()
            env.table_structure.return_value = {'columns': [{'name': 'id', 'identity': 'NO', 'generated': 'NEVER'}]}
            env.resources.dry_run_pair.return_value = {'ok': True, 'registered_rows': 3, 'rolled_back': True}
            env.scope_metadata.return_value = {table: META[table] for table in ('board', 'project', 'user_account')}

            def analyze(document, *, catalog, evidence_dir):
                name = Path(document.source_path).stem
                target = (intent(kind='user_account', scope='TABLE') if name == 'c-users' else
                          intent(binding=True, value='10'))
                target.pop('mode')
                if target['scope'] == 'ROW':
                    target['case_ids'] = [case.case_id for case in document.cases]
                summary = scene('前置账号、项目、看板10' if name == 'b-write' else '')
                if name == 'c-users':
                    summary['shared_states'] = [{'key': 'user_account', 'mode': 'stable', 'reason': '用户列表分页'}]
                return {'scene': summary, 'resource_intent': [target]}
            evaluator.build_scenario_plan.side_effect = analyze
            evaluator.model.plan_features.return_value = {
                'features': [dict(name='测试', members=[1, 2, 3], reasons=['同一操作'] * 3)]}
            evaluator.model.plan_scenarios.return_value = {'groups': [], 'dependencies': []}
            sql_candidate = {'status': 'GENERATED', 'reason': 'fixture',
                'inspectedTables': ['user_account','project','board'], 'expectedSetupRows': 3,
                'setupSql': "INSERT INTO public.user_account (id,username,email) VALUES (71,'scopeuser','scope@example.test');"
                            "INSERT INTO public.project (id) VALUES (7);INSERT INTO public.board (id,project_id) VALUES (10,7);",
                'teardownSql': cleanup_sql(['board','project','user_account'])}
            def generate(request, context, *, id_allocator):
                name = context.evidence_dir.name
                mode = 'WRITE' if name.startswith('b-write') else 'READ'
                plan = dict(sql_candidate, uiAccess={'reads': [], 'writes': [], 'unknown': [],
                            'targets': {} if name.startswith('c-users') else {'main': mode}})
                if mode == 'READ':
                    plan.update(setupSql='', teardownSql='', expectedSetupRows=0)
                else:
                    user = id_allocator.allocate('user_account', 1)['ids'][0]
                    project = id_allocator.allocate('project', 1)['ids'][0]
                    plan['setupSql'] = (
                        "INSERT INTO public.user_account (id,username,email) VALUES (%s,'scopeuser','scope@example.test');"
                        "INSERT INTO public.project (id) VALUES (%s);"
                        "INSERT INTO public.board (id,project_id) VALUES (10,%s);" % (user, project, project))
                generator.describe.return_value = plan
                return PreparedData('scope-sql')
            generator.prepare.side_effect = generate
            with patch('runtime.stage_four.execute', side_effect=AssertionError('browser execution forbidden')), \
                 patch('runtime.resource_http.serve', side_effect=AssertionError('resource service forbidden')):
                self.assertEqual(preprocess(options, evaluator=evaluator, data_agent=DirectDataAgent(env,generator)), 0)
            manifest = json.loads(options.output.read_text(encoding='utf-8'))
            report = json.loads((options.output.parent / 'conflicts.json').read_text(encoding='utf-8'))
        reader, writer, users = manifest['documents']
        self.assertEqual(reader['resources'], tag_resources(observed=['board']))
        self.assertFalse(writer['resources']['exclusive'], writer['scope_notes'])
        self.assertIn('board', writer['resources']['collision_tags'])
        self.assertIn('user_account', writer['resources']['setup_tags'])
        self.assertTrue(all('conflicts_with' not in item for item in manifest['documents']))
        self.assertEqual(users['resources']['stable_tags'], ['user_account'])
        self.assertEqual(writer['target_conditions'][0]['row_id'], '10')
        self.assertEqual(manifest['recommended_order'], [item['document_id'] for item in manifest['documents']])
        self.assertFalse(manifest['executable'])
        self.assertEqual(manifest['scenario_plan'], {'groups': [], 'dependencies': [], 'sharing_reviews': [],
                         'features': [dict(name='测试', members=[d['document_id'] for d in manifest['documents']], reasons=['同一操作'] * 3)],
                         'independent': [item['document_id'] for item in manifest['documents']]})
        self.assertTrue(report['complete'])
        self.assertEqual(report['conflicts'], [[reader['document_id'], writer['document_id']],
                                               [writer['document_id'], users['document_id']]])
        self.assertFalse(env.resources.execute_setup.called)


class PreprocessIdentityTests(unittest.TestCase):
    def test_without_sandbox_account_prompt_and_real_validator_agree(self):
        with TemporaryDirectory() as directory:
            context = RunContext('11111111-1111-4111-8111-111111111111', 'doc', Path(directory))
            env = DirectEnvironment(runtime_state={'platform': '4gaboards', 'mode': 'direct', 'id': 'test',
                'app': {'baseUrl': 'http://localhost:1337', 'username': 'framework', 'password': 'secret'}})
            env.resources.acquire = Mock()
            env.registered_tables = Mock(return_value=[])
            env.connect = Mock()
            env.connect.return_value.config.data_source_id = 1
            env.ensure()
            generator = Mock()
            generator.prepare.return_value = PreparedData('fail')
            generator.describe.return_value = {'status': 'FAIL', 'reason': 'no model'}
            DirectDataAgent(env, generator).prepare('document', context)
            prompt = generator.prepare.call_args.args[0]
            self.assertNotIn('默认可用账号属于本用例', prompt)
            self.assertNotIn('created_by_id 用当前执行账号', prompt)
            self.assertIn('created_by_id', prompt)
            self.assertIn('自引用', prompt)
            env.foreign_keys = Mock(return_value=[])
            env.named_parents = Mock(return_value={})
            env.query = Mock(return_value='false')
            env.relation_snapshot = logical_snapshot(('user_account', 'created_by_id', 'user_account', 'id'))
            env.validate_worker_row('user_account', {'id': '7001', 'created_by_id': '7001'}, context=context)
            with self.assertRaisesRegex(ValueError, '关联记录不是本用例创建的数据'):
                env.validate_worker_row('user_account', {'id': '7001', 'created_by_id': '9'}, context=context)


if __name__ == '__main__':
    unittest.main()
