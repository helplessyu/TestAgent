import unittest
from unittest.mock import Mock

from exceptions import IntegrationError, PlanningOutputError
from schemas import ScenarioCase, ScenarioDocument
from tests.support import cleanup_sql
from tools.scenario_evaluator import ScenarioEvaluator
from tools.sql_policy import validate_data_plan
from workflow.sql_batches import SQLBatches, partition


class SQLBatchTests(unittest.TestCase):
    def test_missing_target_retries_only_current_batch(self):
        target = dict(scope='ROW', kind='list', row_id='42', key='t1', binding=False)
        group = Mock(shared=set(), docs={'a': dict(target_conditions=[]), 'b': dict(target_conditions=[target])})
        batches = SQLBatches(group, {'b'})
        calls = []

        def generate(members, hint):
            calls.append(members)
            return None, dict(status='GENERATED', testData=dict.fromkeys(members, {}),
                              uiAccess=dict.fromkeys(members, {}), setupSql='', teardownSql='',
                              expectedSetupRows=0, inspectedTables=[])

        validate = Mock(return_value={'sql_footprint': {'writes': []}})
        with self.assertRaises(PlanningOutputError) as error:
            batches.generate(generate, validate)
        self.assertRegex(error.exception.reason, '文档 b .*t1.*list.*42')
        self.assertEqual(batches.current, ('b',))
        self.assertEqual(list(batches.parts), [('a',)])
        validate.return_value['sql_footprint']['writes'] = [dict(table='list', values={'id': '42'})]
        batches.generate(generate, validate)
        self.assertEqual(calls, [('a',), ('b',), ('b',)])

    def test_failed_document_must_belong_to_current_batch(self):
        from contracts.data_plan import parse_data_plan
        raw = '{"status":"FAIL","reason":"probe failed","failed_document_id":"b"}'
        self.assertEqual(parse_data_plan(raw, group_members=('a', 'b'))['failed_document_id'], 'b')
        self.assertNotIn('failed_document_id', parse_data_plan(raw, group_members=('a', 'c')))
        group = Mock(shared=set(), docs={m: dict(target_conditions=[]) for m in 'abcd'})
        batches = SQLBatches(group, {'a', 'c'})
        self.assertEqual(batches.units, [('a',), ('b', 'd'), ('c',)])
        _, plan = batches.generate(lambda *_: (None, parse_data_plan(raw, group_members=('a',))), Mock())
        self.assertEqual(plan['failed_document_id'], 'a')

    def test_removal_keeps_deepest_path_and_drops_singletons(self):
        from workflow.group_planning import without_members
        layers = [dict(members=list('abc'), base_scene='project'),
                  dict(members=list('bc'), base_scene='project > board')]
        self.assertEqual(without_members(layers, {'a'}), [layers[1]])
        self.assertEqual(without_members(layers, {'b'}), [dict(members=list('ac'), base_scene='project')])
        self.assertEqual(without_members(layers[1:], {'c'}), [])

    def test_partition_keeps_documents_whole(self):
        self.assertEqual(partition(dict(a=7, b=8, c=7, d=10, e=6)), [('a', 'c', 'e'), ('b', 'd')])
        self.assertEqual(partition(dict(a=21, b=2)), [('a',), ('b',)])
        self.assertEqual(len(partition(dict.fromkeys(range(12), 0))), 1)

    def test_only_truncated_batch_splits_and_reuses_shared_id(self):
        group = Mock()
        group.docs = {m: dict(target_conditions=[]) for m in 'abcd'}
        group.shared = {('project', frozenset('abcd'))}
        calls = []

        def generate(members, hint):
            calls.append(members)
            if members == ('c', 'd'):
                raise IntegrationError('OpenCode', 'INCOMPLETE_OUTPUT')
            first = 'a' in members
            if not first:
                self.assertIn('501', hint)
                self.assertNotIn('INSERT INTO', hint)
            data = {m: {} for m in members}
            sql = 'INSERT INTO public.project (id) VALUES (501);' if first else ''
            sql += 'INSERT INTO public.card (id,project_id) VALUES ' + ','.join(
                f'({ord(m)},501)' for m in members) + ';'
            return object(), dict(status='GENERATED', reason='ok', testData=data, setupSql=sql,
                teardownSql=cleanup_sql(['card', 'project'] if first else ['card']),
                inspectedTables=['project', 'card'], expectedSetupRows=len(members) + first,
                uiAccess={m: {} for m in members})

        batches = SQLBatches(group)
        batches.units = [('a', 'b'), ('c', 'd')]
        _, plan = batches.generate(generate, lambda p: validate_data_plan(
            p, '11111111-1111-4111-8111-111111111111', {'project', 'card'}, allow_series=False))
        self.assertEqual(calls, [('a', 'b'), ('c', 'd'), ('c',), ('d',)])
        self.assertEqual(plan['expectedSetupRows'], 5)
        self.assertEqual(plan['setupSql'].count('public.project'), 1)
        self.assertEqual(plan['teardownSql'].count('DELETE'), 2)
        self.assertEqual(set(plan['testData']), set('abcd'))
        self.assertEqual(set(plan['uiAccess']), set('abcd'))
        batches.reject('第 4 条 INSERT 第 1 行 card.project_id 前向引用', None)
        batches.generate(generate, lambda p: validate_data_plan(
            p, '11111111-1111-4111-8111-111111111111', {'project', 'card'}, allow_series=False))
        self.assertEqual(calls[4:], [('d',)])
        batches.reject('第 3 条 INSERT 第 1 行 card.project_id 前向引用', None)
        batches.generate(generate, lambda p: validate_data_plan(
            p, '11111111-1111-4111-8111-111111111111', {'project', 'card'}, allow_series=False))
        self.assertEqual(calls[5:], [('c',)])

    def test_missing_or_null_required_column_only_invalidates_bad_batch(self):
        for values in ({}, {'position': 'NULL'}, {'position': 'null::integer'}, {'position': 'default'}):
            with self.subTest(values=values):
                group = Mock(shared=set(), docs={m: dict(target_conditions=[]) for m in 'ab'})
                batches = SQLBatches(group, {'a', 'b'})
                for key, fields in [('a', {'position': '1'}), ('b', values)]:
                    batches._accept((key,), dict(testData={key: {}}, uiAccess={key: {}},
                                    setupSql='INSERT INTO public.card (id) VALUES (1);'),
                                    [dict(table='card', values=fields)])
                batches.reject('必填字段缺失', dict(sqlstate='23502', table='card', column='position'))
                self.assertEqual(batches.current, ('b',))
                self.assertEqual(set(batches.cached), {('a',)})

    def test_new_parent_invalidates_dependent_cached_batch(self):
        group = Mock(shared={('project', frozenset('ab'))})
        group.docs = {m: dict(target_conditions=[]) for m in 'ab'}
        batches = SQLBatches(group, {'a', 'b'})
        calls = []
        def generate(members, hint):
            member, = members
            calls.append(member)
            identity = '1' if len(calls) <= 2 else '2'
            if member == 'b':
                self.assertIn('"reuse_id": "' + identity + '"', hint)
            return object(), dict(status='GENERATED', testData={member: {}}, uiAccess={member: {}},
                                  setupSql='INSERT INTO public.project (id) VALUES (' + identity + ');',
                                  teardownSql=cleanup_sql('project'), expectedSetupRows=1,
                                  inspectedTables=['project'], parent=member == 'a', identity=identity)
        def validate(plan):
            writes = [dict(table='project', values={'id': plan['identity']})] if plan['parent'] else []
            return {'sql_footprint': {'writes': writes}}
        batches.generate(generate, validate)
        batches.reject('第 1 条 INSERT 第 1 行 project.id', None)
        batches.generate(generate, validate)
        self.assertEqual(calls, list('abab'))

    def test_singleton_transport_failure_carries_member(self):
        group = Mock(shared=set(), docs={'a': dict(target_conditions=[])})
        batches = SQLBatches(group)
        with self.assertRaises(IntegrationError):
            batches.generate(Mock(side_effect=IntegrationError('OpenCode', 'HTTP_502')), Mock())
        self.assertEqual(batches.current, ('a',))

    def test_bad_shared_reference_retries_only_unfinished_batch(self):
        group = Mock(shared={('project', frozenset('ab'))})
        group.docs = {m: dict(target_conditions=[]) for m in 'ab'}
        batches = SQLBatches(group)
        batches.units = [('a',), ('b',)]
        calls = []

        def generate(members, hint):
            member, = members
            calls.append(member)
            ref = {'project': '99' if len(calls) == 2 else '1'}
            return object(), dict(status='GENERATED', testData={member: {'shared': ref}},
                                  uiAccess={member: {}}, setupSql='sql', teardownSql='cleanup',
                                  expectedSetupRows=1, inspectedTables=['project'])

        def validate(plan):
            writes = [dict(table='project', values={'id': '1'})] if 'a' in plan['testData'] else []
            return {'sql_footprint': {'writes': writes}}

        with self.assertRaisesRegex(IntegrationError, 'INVALID_DATA_PLAN'):
            batches.generate(generate, validate)
        batches.generate(generate, validate)
        self.assertEqual(calls, ['a', 'b', 'b'])

    def test_no_retry_for_cancellation_or_single_document_overflow(self):
        group = Mock(shared=set())
        group.docs = {m: dict(target_conditions=[]) for m in 'ab'}
        for code, calls in [('TIMEOUT_OR_CANCELLED', 1), ('TOOL_STOP_NOT_CONFIRMED', 1),
                            ('PROCESS_FAILED', 2), ('DOOM_LOOP', 2), ('PLANNING_TIMEOUT', 2), ('INCOMPLETE_OUTPUT', 2), ('OUTPUT_TRUNCATED', 2), ('PLANNING_STEPS_EXHAUSTED', 2)]:
            generate = Mock(side_effect=IntegrationError('OpenCode', code))
            with self.subTest(code=code), self.assertRaises(IntegrationError):
                SQLBatches(group).generate(generate, Mock())
            self.assertEqual(generate.call_count, calls)

    def test_failed_initial_candidates_saved_separately(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from tools.model_client import ModelClient
        model = ModelClient(api_key='test')
        raw = ['{"bad":', '{"wrong": true}']
        model._complete = Mock(side_effect=[{'choices': [{'finish_reason': reason, 'message': {'content': text}}]}
                                           for reason, text in zip(('length', 'stop'), raw)])
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', (ScenarioCase('s#1', 's', 'view', '', 'view', 'ok'),))
        with TemporaryDirectory() as directory:
            with self.assertRaises(IntegrationError):
                ScenarioEvaluator(model).build_scenario_plan(doc, evidence_dir=Path(directory))
            records = [json.loads(f.read_text(encoding='utf8')) for f in sorted(Path(directory).glob('*.json'))]
            self.assertEqual([r['candidate'] for r in records], raw)

    def test_initial_feedback_reports_all_table_annotations_and_missing_cases(self):
        cases = tuple(ScenarioCase(f's#{i}', 's', 'view', '', 'view', 'ok') for i in range(1, 4))
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', cases)
        table = dict(kind='card', scope='TABLE', binding=False)
        row = dict(table, scope='ROW', case_ids=[1])
        valid = dict(base_scene='', can_share_base=False, login_tables=[], data_requirements='',
                     shared_states=[], resource_intent=[row, table, table], no_row_case_ids=[2, 3])
        bad = dict(valid, resource_intent=[row, dict(table, case_ids=[2]), dict(table, case_ids=[3])],
                   no_row_case_ids=[])
        model = Mock()
        model.plan_document.side_effect = [bad, valid]
        result = ScenarioEvaluator(model).build_scenario_plan(doc)
        feedback = model.plan_document.call_args.kwargs['feedback']
        for text in ('resource_intent[1].case_ids=[2]', 'resource_intent[2].case_ids=[3]',
                     'TABLE 禁止', '遗漏用例 [2, 3]', '请把 [2, 3]', '顶层 "no_row_case_ids"'):
            self.assertIn(text, feedback)
        self.assertEqual(result['resource_intent'][0]['case_ids'], ['s#1'])
        self.assertEqual(result['no_row_case_ids'], ['s#2', 's#3'])
        self.assertEqual(bad['resource_intent'][1]['case_ids'], [2])

    def test_invalid_fields_share_one_feedback_and_only_one_retry(self):
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', (ScenarioCase('s#1', 's', 'view', '', 'view', 'ok'),))
        model = Mock()
        model.plan_document.return_value = dict(base_scene='', can_share_base='yes', login_tables=[],
            data_requirements='', shared_states=[], no_row_case_ids=[9],
            resource_intent=[dict(kind='card', scope='TABLE', binding=False, case_ids=[]),
                             dict(kind='card', scope='ROW', binding=False, case_ids=[0])])
        with self.assertRaises(IntegrationError):
            ScenarioEvaluator(model).build_scenario_plan(doc)
        self.assertEqual(model.plan_document.call_count, 2)
        feedback = model.plan_document.call_args.kwargs['feedback']
        for text in ('can_share_base', 'resource_intent[0].case_ids=[]', 'resource_intent[1]', 'no_row_case_ids=[9]'):
            self.assertIn(text, feedback)

    def test_initial_feedback_reports_all_missing_row_case_ids_and_passes_previous_candidate(self):
        import json
        from tools.model_client import ModelClient
        cases = tuple(ScenarioCase(f's#{i}', 's', 'view', '', 'view', 'ok') for i in range(1, 5))
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', cases)
        row = dict(kind='notification', scope='ROW', binding=False, requirements=[], evidence='')
        bad = dict(base_scene='', can_share_base=False, login_tables=[], data_requirements='',
                   shared_states=[], resource_intent=[dict(row), dict(row), dict(row)], no_row_case_ids=[])
        valid = dict(bad, resource_intent=[dict(row, case_ids=[1]), dict(row, case_ids=[2]), dict(row, case_ids=[3])],
                     no_row_case_ids=[4])
        model = ModelClient(api_key='test')
        payloads = []
        replies = [bad, valid]
        def complete(request):
            payloads.append(json.loads(request['messages'][1]['content']))
            return {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(replies.pop(0))}}]}
        model._complete = Mock(side_effect=complete)
        result = ScenarioEvaluator(model).build_scenario_plan(doc)
        self.assertEqual(len(payloads), 2)
        self.assertNotIn('previous_candidate', payloads[0])
        self.assertEqual(payloads[1]['previous_candidate'], bad)
        feedback = payloads[1]['validation_feedback']
        for text in ('resource_intent[0]（notification）', 'resource_intent[1]（notification）',
                     'resource_intent[2]（notification）', '遗漏用例 [1, 2, 3, 4]'):
            self.assertIn(text, feedback)
        self.assertEqual([t['case_ids'] for t in result['resource_intent']], [['s#1'], ['s#2'], ['s#3']])
        self.assertEqual(result['no_row_case_ids'], ['s#4'])

    def test_initial_feedback_once_and_no_retry_on_auth_error(self):
        doc = ScenarioDocument('s.md', 'hash', 's', 'view', (ScenarioCase('s#1', 's', 'view', '', 'view', 'ok'),))
        model = Mock()
        valid = dict(base_scene='', can_share_base=False, login_tables=[], data_requirements='',
                     shared_states=[], resource_intent=[], no_row_case_ids=[1])
        bad = dict(valid, resource_intent='bad')
        model.plan_document.side_effect = [bad, valid]
        self.assertEqual(ScenarioEvaluator(model).build_scenario_plan(doc)['resource_intent'], [])
        self.assertIn('resource_intent', model.plan_document.call_args.kwargs['feedback'])
        self.assertEqual(model.plan_document.call_args.kwargs['previous_candidate'], bad)
        model.reset_mock()
        model.plan_document.side_effect = IntegrationError('DeepSeek', 'MODEL_AUTH_FAILED')
        with self.assertRaises(IntegrationError):
            ScenarioEvaluator(model).build_scenario_plan(doc)
        model.plan_document.assert_called_once()
