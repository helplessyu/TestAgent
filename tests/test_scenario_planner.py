import json
import unittest
from unittest.mock import Mock

from exceptions import IntegrationError
from runtime.resource_locks import tag_resources
from tools.model_client import ModelClient
from tools.review_report import render_report
from workflow.scenario_planner import check_sharing, plan_scenarios


def document(identity, base='project > board', *, share=True, states=()):
    return {'document_id': identity, 'scenario_id': 'same', 'title': '测试', 'status': 'ANALYZED',
            'source_path': identity + '.md', 'analysis': {'resource_intent': ['not-for-model'],
            'scene': {'document': 'same', 'base_scene': base, 'can_share_base': share,
                      'data_requirements': '独立账号', 'shared_states': list(states)}}}


def features(n):
    return [dict(name='卡片管理', members=list(range(1, n + 1)), reasons=['验证卡片操作'] * n)]


def review(number=1, decision='SHARE', *reasons):
    return dict(candidate_id=f'C{number}', decision=decision, reasons=list(reasons or ['目标独立，可以共用容器']))


class ScenarioPlannerTests(unittest.TestCase):
    def test_descendants_cannot_rejoin_partitioned_roots(self):
        from workflow.scenario_planner import _group_summary, _sharing_candidates
        docs = [document(k, 'project > board' if k in 'abf' else 'project') for k in 'abcdef']
        for doc, row in zip(docs, '123123'):
            doc['target_conditions'] = [dict(scope='ROW', kind='card', row_id=row)]
        summaries = [_group_summary(i, d) for i, d in enumerate(docs, 1)]
        candidates = _sharing_candidates(summaries, docs)
        self.assertEqual([c['members'] for c in candidates], [[1, 2, 3], [4, 5, 6], [1, 2]])

    def test_salvaged_parents_survive_removed_crossing_child_only_with_valid_approval(self):
        from workflow.scenario_planner import _group_summary, _label_candidates, _review_groups, _salvage
        docs = [document(k) for k in 'abcd']
        summaries = [_group_summary(i, d) for i, d in enumerate(docs, 1)]
        candidates = [dict(base_scene='project', members=[1, 2]), dict(base_scene='project', members=[3, 4]),
                      dict(base_scene='project > board', members=[2, 3])]
        groups = [dict(c, independent_logins=True) for c in candidates]
        _label_candidates(candidates, summaries)
        for child, count in [(review(3), 2), (review(3, 'SHARE', ' '), 0), (review(3, 'REJECT', '拒绝'), 0)]:
            reply = dict(features=features(4), groups=groups, dependencies=[], reviews=[review(), review(2), child])
            kept = _salvage(reply, docs, summaries)
            plan = _review_groups(kept, docs, candidates, reply, strict=False)
            self.assertEqual(len(plan['groups']), count)

    def test_salvage_reviews_free_members_once_with_valid_dependencies_only(self):
        docs = [document(k, 'project > board' if k in 'ab' else 'project') for k in 'abcd']
        bad = dict(groups=[dict(self.group, members=[1, 2])], dependencies=[self.edge, self.edge],
                   reviews=[review(1, 'REJECT', '项目有风险'), review(2)])
        extra = dict(groups=[dict(self.group, members=[3, 4], base_scene='project')],
                     dependencies=[], reviews=[review(3)])
        for retry in (bad, IntegrationError('mock', 'HTTP_502')):
            self.model.plan_scenarios.reset_mock()
            self.model.plan_scenarios.side_effect = [bad, retry, extra]
            plan = plan_scenarios(docs, self.model)
            self.assertEqual(self.model.plan_scenarios.call_count, 3)
            self.assertEqual(plan['independent'], [])
            self.assertEqual(len(plan['dependencies']), 1)
            self.assertIn('warning', plan)

    def test_prefilter_then_review_only_uncovered_subset_once(self):
        destroy = dict(key='project', mode='destroy', impact='container', container='project', reason='删除')
        docs = [document('x', 'project', states=[destroy]), document('a'), document('b'),
                document('c', 'project'), document('d', 'project')]
        self.model.plan_scenarios.side_effect = [
            dict(groups=[dict(self.group, members=[2, 3])], dependencies=[],
                 reviews=[review(1, 'REJECT', '项目有风险'), review(2)]),
            dict(groups=[dict(self.group, members=[4, 5], base_scene='project')],
                 dependencies=[], reviews=[review(3)])]
        plan = plan_scenarios(docs, self.model)
        first, extra = self.model.plan_scenarios.call_args_list
        self.assertEqual(first.args[1][0]['members'], [2, 3, 4, 5])
        self.assertEqual([d['index'] for d in extra.args[0]], [4, 5])
        self.assertEqual(plan['independent'], ['x'])
        self.assertCountEqual([g['members'] for g in plan['groups']], [['a', 'b'], ['c', 'd']])
        self.assertEqual([r['candidate_id'] for r in plan['sharing_reviews']], ['C1', 'C2', 'C3'])

    def test_missing_candidate_review_retries_and_records_why_each_level_was_rejected(self):
        reasons = ['看板统计需隔离', '项目级验收也依赖成员总数']
        self.model.plan_scenarios.side_effect = [
            dict(groups=[], dependencies=[]),
            dict(groups=[], dependencies=[], reviews=[review(1, 'REJECT', *reasons)])]
        plan = plan_scenarios(self.docs, self.model)
        self.assertIn('C1', self.model.plan_scenarios.call_args.kwargs['feedback'])
        self.assertEqual(plan['groups'], [])
        self.assertEqual(plan['sharing_reviews'][0]['decision'], 'REJECT')
        report = render_report(dict(documents=self.docs, scenario_plan=plan))
        for text in ('共享候选审核', '拒绝', *reasons):
            self.assertIn(text, report)

    def test_incomplete_or_contradictory_review_does_not_authorize_sharing(self):
        for reviews in ([], [review(), review()], [review(1, 'SHARE', ' ')], [review(2)],
                        [review(1, 'REJECT', '看板受影响', '项目受影响')]):
            self.model.plan_scenarios.return_value = dict(groups=[self.group], dependencies=[self.edge], reviews=reviews)
            plan = plan_scenarios(self.docs, self.model)
            self.assertEqual(plan['groups'], [])
            self.assertEqual(len(plan['dependencies']), 1)
            self.assertEqual(plan['sharing_reviews'][0]['decision'], 'UNREVIEWED')
            self.assertIn('warning', plan)

    def test_reject_cannot_name_disjoint_private_rows_as_shared_containers(self):
        for doc in self.docs[:2]:
            doc['target_conditions'] = [dict(kind='list', scope='ROW', row_id=None)]
        invalid = dict(review(1, 'REJECT', '同一列表', '同一列表'), affected_containers=['list', 'list'])
        self.model.plan_scenarios.side_effect = [
            dict(groups=[], dependencies=[], reviews=[invalid]),
            dict(groups=[self.group], dependencies=[], reviews=[review()])]
        plan = plan_scenarios(self.docs, self.model)
        self.assertIn('affected_containers', self.model.plan_scenarios.call_args.kwargs['feedback'])
        self.assertEqual(plan['sharing_reviews'][0]['decision'], 'SHARE')

    def test_conflicts_shorten_only_the_affected_candidate(self):
        docs = []
        for n, state in enumerate([dict(key='list', impact='self'), dict(key='user_prefs', impact='account'),
                                   dict(key='list', impact='container', container='board'),
                                   dict(key='board', impact='container', container='project')]):
            for i in range(2):
                doc = document(str(2*n+i), f'project > board > leaf{n}', states=[dict(state, mode='modify')])
                doc['target_conditions'] = [dict(scope='ROW', kind='list', row_id=None)]
                docs.append(doc)
        pairs = [[i, i+1] for i in range(1, 9, 2)]
        self.model.plan_features.side_effect = None
        self.model.plan_features.return_value = dict(features=[dict(name='f', members=p, reasons=['x','y']) for p in pairs])
        outer = dict(review(1, 'REJECT', '不同子组的看板独立', '独立项目授权'), affected_containers=['board', 'project'])
        self.model.plan_scenarios.return_value = dict(
            groups=[dict(self.group, members=p, base_scene=f'project > board > leaf{n}') for n, p in enumerate(pairs[:3])],
            reviews=[outer] + [review(i) for i in range(2, 5)], dependencies=[])
        plan = plan_scenarios(docs, self.model)
        self.assertEqual([r['decision'] for r in plan['sharing_reviews']], ['REJECT','SHARE','SHARE','SHORTEN'])
        self.assertEqual([g['base_scene'] for g in plan['groups']], ['project','project > board > leaf0','project > board > leaf1'])
        self.assertEqual(plan['independent'], ['6', '7'])
        self.model.plan_scenarios.assert_called_once()
        report = render_report(dict(documents=docs, scenario_plan=plan))
        self.assertIn('project:G/board:G', report)
        self.assertIn('模型建议', report)

    def test_shortening_keeps_isolated_targets_and_explains_both_levels(self):
        self.docs[0]['target_conditions'] = [dict(kind='list', scope='ROW', row_id=str(i)) for i in (4, 5)]
        self.model.plan_scenarios.return_value = dict(groups=[dict(self.group, base_scene='project')],
            reviews=[review(1, 'SHORTEN', '看板顺序可能受影响', '项目内可用不同看板')], dependencies=[])
        plan = plan_scenarios(self.docs, self.model)
        summaries, candidates = self.model.plan_scenarios.call_args.args
        self.assertEqual(summaries[0]['isolated_targets'], [dict(kind='list', scope='ROW', count=2)])
        self.assertEqual(candidates[0]['paths'], ['project > board', 'project'])
        self.assertEqual(plan['sharing_reviews'][0]['shared_path'], 'project')
        report = render_report(dict(documents=self.docs, scenario_plan=plan))
        self.assertIn('独立目标 list × 2', report)
        self.assertIn('项目内可用不同看板', report)
        self.assertNotIn('warning', plan)

    def test_unreviewed_branch_does_not_remove_an_unrelated_valid_group(self):
        docs = [document(k, path) for k, path in zip('abcd', ['left', 'left', 'right', 'right'])]
        self.model.plan_scenarios.return_value = dict(groups=[
            dict(self.group, base_scene='left'), dict(self.group, members=[3, 4], base_scene='right')],
            dependencies=[], reviews=[review()])
        plan = plan_scenarios(docs, self.model)
        self.assertEqual([g['members'] for g in plan['groups']], [['a', 'b']])
        self.assertEqual(plan['independent'], ['c', 'd'])
        self.assertEqual([r['decision'] for r in plan['sharing_reviews']], ['SHARE', 'UNREVIEWED'])

    def test_reject_requires_reason_for_parent_as_well(self):
        self.model.plan_scenarios.return_value = dict(groups=[], dependencies=[],
            reviews=[review(1, 'REJECT', '看板顺序冲突')])
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(self.model.plan_scenarios.call_count, 2)
        self.assertEqual(plan['sharing_reviews'][0]['decision'], 'UNREVIEWED')

    def setUp(self):
        self.docs = [document('a'), document('b', 'project > board > list'), document('c', '', share=False)]
        self.group = {'members': [2, 1], 'base_scene': 'project > board', 'independent_logins': True}
        self.edge = {'before': 2, 'after': 3, 'reason': '需要前一文档实际提交的回执'}
        self.model = Mock()
        self.model.plan_features.side_effect = lambda docs, **kw: {'features': features(len(docs))}
        self.model.plan_scenarios.return_value = {'reviews': [review()], 'groups': [self.group], 'dependencies': [self.edge]}

    def test_cross_feature_group_preserves_classification_and_dependency(self):
        self.model.plan_features.side_effect = lambda docs, **kw: {'features': [
            dict(name='筛选', members=[1, 3], reasons=['按标签筛选', '按成员筛选']),
            dict(name='删除', members=[2], reasons=['验证删除'])]}
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(self.model.plan_scenarios.call_args.args[1][0]['members'], [1, 2])
        self.model.plan_features.assert_called_once()
        self.assertNotIn('warning', plan)
        self.assertEqual(plan['groups'][0]['members'], ['a', 'b'])
        self.assertEqual(plan['features'][0]['members'], ['a', 'c'])
        self.assertEqual(plan['dependencies'][0]['before'], 'b')

    def test_feature_service_failure_keeps_independent_sharing_review(self):
        self.model.plan_features.side_effect = IntegrationError('DeepSeek', 'HTTP_502')
        plan = plan_scenarios(self.docs, self.model)
        self.model.plan_scenarios.assert_called_once()
        self.assertIn('HTTP_502', plan['warning'])
        self.assertEqual(plan['independent'], ['c'])

    def test_sharing_cannot_override_valid_features(self):
        self.model.plan_scenarios.return_value['features'] = []
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(plan['features'][0]['members'], ['a', 'b', 'c'])
        self.assertNotIn('warning', plan)

    def test_missing_member_reason_triggers_repair(self):
        valid = {'features': features(3)}
        invalid = dict(valid, features=[dict(features(3)[0], reasons=['缺少两篇'])])
        self.model.plan_features.side_effect = [invalid, valid]
        plan = plan_scenarios(self.docs, self.model)
        self.assertIn('reasons', self.model.plan_features.call_args.kwargs['feedback'])
        self.assertEqual(plan['features'][0]['members'], ['a', 'b', 'c'])

    def test_invalid_partition_keeps_reviewed_sharing(self):
        for members in ([1, 2, 2, 3], [1, 2, 4], [True, 2, 3]):
            self.model.plan_features.side_effect = lambda docs, **kw: {'features': [dict(name='功能', members=members, reasons=['依据'] * len(members))]}
            plan = plan_scenarios(self.docs, self.model)
            self.assertIn('warning', plan)
            self.assertEqual(plan['groups'][0]['members'], ['a', 'b'])
            self.assertEqual([f['members'] for f in plan['features']], [['a'], ['b'], ['c']])

    def test_root_conflict_preserves_compatible_members_and_nested_path(self):
        for first in (True, False):
            docs = [document('a'), document('b'), document('c', 'project')]
            destroy = dict(key='project', mode='destroy', impact='container', container='project', reason='删除')
            docs.insert(0 if first else 3, document('x', 'project', states=[destroy]))
            child = dict(self.group, members=[2, 3] if first else [1, 2])
            outer = dict(self.group, members=[2, 3, 4] if first else [1, 2, 3], base_scene='project')
            self.model.plan_scenarios.return_value = dict(groups=[outer, child], dependencies=[], reviews=[review(), review(2)])
            plan = plan_scenarios(docs, self.model)
            self.assertEqual([g['members'] for g in plan['groups']], [['a', 'b', 'c'], ['a', 'b']])
            self.assertEqual(plan['independent'], ['x'])
            self.assertEqual(plan['sharing_reviews'][0]['members'], ['a', 'b', 'c'])

    def test_two_stage_plan_preserves_distinct_documents_and_reports_dependencies(self):
        client = ModelClient(api_key='test')
        self.docs[0]['checks'] = [['操作', '预期']]
        client._complete = Mock(side_effect=[
            {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(response)}}]}
            for response in ({'features': features(3)}, self.model.plan_scenarios.return_value)])
        plan = plan_scenarios(self.docs, client)
        first, second = [call.args[0] for call in client._complete.call_args_list]
        self.assertEqual(first['thinking']['type'], 'enabled')
        self.assertEqual(second['thinking']['type'], 'disabled')
        business = json.loads(first['messages'][1]['content'])
        self.assertEqual(set(business), {'documents'})
        self.assertEqual(business['documents'][0], dict(index=1, title='测试', checks=[['操作', '预期']]))
        self.assertEqual(json.loads(second['messages'][1]['content'])['features'][0]['members'], [1, 2, 3])
        payload = client._complete.call_args.args[0]['messages'][1]['content']
        self.assertIn('共享造数组 G 可跨 F', client._complete.call_args.args[0]['messages'][0]['content'])
        self.assertIn('"data_requirements"', payload)
        self.assertNotIn('not-for-model', payload)
        self.assertNotIn('database_catalog', payload)
        self.assertEqual(json.loads(payload)['candidates'], [dict(candidate_id='C1', paths=['project > board', 'project'], base_scene='project > board', members=[1, 2])])
        self.assertEqual(plan['groups'], [dict(self.group, members=['a', 'b'])])
        self.assertEqual(plan['independent'], ['c'])
        self.assertEqual(plan['dependencies'], [dict(self.edge, before='b', after='c')])
        report = render_report({'documents': self.docs, 'scenario_plan': plan})
        for text in ('候选造数', '登录账号按文档和角色独立', '需要前一文档实际提交的回执', 'a.md', 'b.md'):
            self.assertIn(text, report)

    def test_candidates_compress_identical_members_and_keep_nested_subsets(self):
        paths = ['root > space > parent'] * 2 + ['root > space > parent > child'] * 4
        docs = [document(str(i), path) for i, path in enumerate(paths)]
        self.model.plan_scenarios.return_value = dict(groups=[], dependencies=[], reviews=[
            review(1, 'REJECT', '父级冲突', '空间冲突', '根冲突'),
            review(2, 'REJECT', '子项冲突', '父级冲突', '空间冲突', '根冲突')])
        plan = plan_scenarios(docs, self.model)
        self.model.plan_scenarios.assert_called_once()
        self.assertEqual([dict(base_scene=c['base_scene'], members=c['members'])
                          for c in self.model.plan_scenarios.call_args.args[1]], [
            dict(base_scene=paths[0], members=[1, 2, 3, 4, 5, 6]),
            dict(base_scene=paths[-1], members=[3, 4, 5, 6])])
        self.assertEqual(plan['groups'], [])
        self.assertEqual(len(plan['independent']), 6)

    def test_candidates_preserve_branches_and_ignore_ineligible_and_singleton_paths(self):
        paths = ['root > left', 'root > right', 'root > left > leaf', 'root > right', 'other']
        docs = [document(str(i), path) for i, path in enumerate(paths)]
        docs.append(document('excluded', paths[0], share=False))
        self.model.plan_scenarios.return_value = {'groups': [], 'dependencies': []}
        plan_scenarios(docs, self.model)
        self.assertEqual([dict(base_scene=c['base_scene'], members=c['members'])
                          for c in self.model.plan_scenarios.call_args.args[1]], [
            dict(base_scene='root', members=[1, 2, 3, 4]),
            dict(base_scene=paths[0], members=[1, 3]), dict(base_scene=paths[1], members=[2, 4])])

    def test_ambiguous_row_keeps_ancestors_without_changing_the_initial_scene(self):
        docs = [document(key, 'root > branch > leaf') for key in 'abc']
        docs[0]['target_conditions'] = [dict(kind='branch', scope='ROW', key=k) for k in 'xy']
        self.model.plan_scenarios.return_value = {'groups': [], 'dependencies': []}
        plan_scenarios(docs, self.model)
        summaries, candidates = self.model.plan_scenarios.call_args.args
        self.assertEqual(summaries[0]['base_scene'], 'root')
        self.assertEqual(docs[0]['analysis']['scene']['base_scene'], 'root > branch > leaf')
        self.assertEqual([dict(base_scene=c['base_scene'], members=c['members']) for c in candidates], [dict(base_scene='root', members=[1, 2, 3]),
                                      dict(base_scene='root > branch > leaf', members=[2, 3])])
        self.model.plan_scenarios.return_value['groups'] = [dict(self.group, base_scene='root > branch')]
        self.assertIn('warning', plan_scenarios(docs, self.model))

    def test_group_requires_independent_logins_and_cannot_add_sharing_instructions(self):
        for extra in ({'independent_logins': False}, {'independent_logins': 'true'},
                      {'independent_logins': True, 'reason': '共用登录用户'}, {}):
            self.check_rejected({'groups': [dict(members=[1, 2], base_scene='project', **extra)]})

    def test_five_documents_share_only_safe_ancestors(self):
        paths = ['project > board > list'] * 3 + ['project > board', 'project']
        docs = [document(key, path) for key, path in zip('abcde', paths)]
        self.model.plan_scenarios.return_value = {'dependencies': [],
            'reviews': [review(), review(2), review(3, 'SHORTEN', '第三篇列表单独准备', '看板可共用')], 'groups': [
            dict(self.group, members=[1, 2], base_scene=paths[0]),
            dict(self.group, members=[1, 2, 3, 4, 5], base_scene='project'),
            dict(self.group, members=[1, 2, 3, 4])]}
        plan = plan_scenarios(docs, self.model)
        self.assertEqual([g['members'] for g in plan['groups']], [list('abcde'), list('abcd'), list('ab')])
        self.assertEqual(plan['independent'], [])
        self.assertEqual(plan['dependencies'], [])

        for doc in docs:
            doc.update(status='PLANNED', resources=tag_resources(runtime=['card']))
        for doc, key, row in zip(docs, ('edit', 'delete'), ('10', '11')):
            doc['target_conditions'] = [dict(key=key, kind='card', scope='ROW', mode='WRITE', row_id=row)]
        check_sharing(plan, docs)
        self.assertEqual(len(plan['groups']), 3)
        docs[1]['target_conditions'][0]['row_id'] = '10'
        check_sharing(plan, docs)
        self.assertEqual(plan['groups'], [])
        self.assertEqual(plan['independent'], list('abcde'))

    def test_single_read_target_keeps_only_safe_parent(self):
        self.model.plan_scenarios.return_value = {'reviews': [
            review(), review(2, 'SHORTEN', '看板隔离', '项目可共享')], 'groups': [
            dict(self.group, members=[1, 2, 3], base_scene='project')], 'dependencies': []}
        docs = [document(key) for key in 'abc']
        docs[0]['target_conditions'] = [dict(kind='board', scope='ROW', mode='READ', row_id='42')]
        plan = plan_scenarios(docs, self.model)
        for doc in docs:
            doc.update(status='PLANNED', resources=tag_resources())
        check_sharing(plan, docs)
        self.assertEqual([g['base_scene'] for g in plan['groups']], ['project'])
        self.assertEqual(plan['independent'], [])

    def test_final_sharing_checks_status_table_writes_and_runtime_locks(self):
        self.model.plan_scenarios.return_value = {'reviews': [review()], 'groups': [self.group], 'dependencies': []}
        for update in ({'status': 'FAIL'}, {'status': 'BLOCKED'},
                       {'target_conditions': [dict(scope='TABLE', kind='board', mode='WRITE', row_id=None)]},
                       {'resources': {'runtime_tags': ['board']}},
                       {'resources': {'exclusive_tags': ['project']}}, {'resources': {'exclusive': True}}):
            with self.subTest(update=update):
                docs = [document('a'), document('b')]
                plan = plan_scenarios(docs, self.model)
                self.assertEqual(len(plan['groups']), 1)
                for doc in docs:
                    doc.update(status='PLANNED', resources=tag_resources(runtime=['card']))
                if 'resources' in update:
                    update['resources'] = {**tag_resources(), **update['resources']}
                docs[1].update(update)
                check_sharing(plan, docs)
                self.assertEqual(plan['groups'], [])
                self.assertIn('sharing_warning', plan)
                self.assertEqual(plan['independent'], ['a', 'b'] if docs[1]['status'] == 'PLANNED' else ['a'])

    def test_compiled_pruning_removes_path_writers_before_recomputing_conflict_degree(self):
        docs = [document(m) for m in 'abcdef']
        for doc, resources in zip(docs, [
                tag_resources(runtime=['project'], protected=['flag']),
                tag_resources(observed=['flag'], protected=['notice']),
                tag_resources(runtime=['notice']), tag_resources(runtime=['notice']),
                tag_resources(runtime=['notice']), tag_resources(exclusive=True)]):
            doc.update(status='PLANNED', resources=resources, sql_plan={'group_id': 'g'})
        plan = {'groups': [dict(members=list('abcdef'), base_scene='project')]}
        self.assertEqual(check_sharing(plan, docs), {'a', 'b', 'f'})
        self.assertIn('notice', plan['sharing_warning'])
        self.assertIn('公共路径', plan['sharing_warning'])

    def test_conflict_degree_is_recomputed_after_each_removal(self):
        from workflow.scenario_planner import compatible_members
        # Removing d lowers c's degree. The next removal must be b, not c.
        edges = {'ab', 'bc', 'cd', 'de'}
        kept = compatible_members(list('abcde'), lambda ms: any(set(edge) <= set(ms) for edge in edges))
        self.assertEqual(kept, list('ace'))

    def test_compiled_conflicts_outside_shared_path_revoke_group(self):
        for left, right in [(tag_resources(protected=['account']), tag_resources(protected=['account'])),
                            (tag_resources(protected=['account']), tag_resources(runtime=['account'])),
                            (tag_resources(protected=['account']), tag_resources(observed=['account'])),
                            (tag_resources(protected=['account']), tag_resources(setup=['account'])),
                            (tag_resources(stable=['archive']), tag_resources(runtime=['archive']))]:
            docs = [document('a'), document('b')]
            self.model.plan_scenarios.return_value = {'reviews': [review()], 'groups': [self.group], 'dependencies': []}
            plan = plan_scenarios(docs, self.model)
            for doc, resources in zip(docs, (left, right)):
                doc.update(status='PLANNED', resources=resources)
            check_sharing(plan, docs)
            self.assertEqual(plan['groups'], [])
            self.assertIn('组内', plan['sharing_warning'])

    def test_crossing_branches_or_repeated_members_are_rejected(self):
        self.docs[2] = document('c')
        for members in ([2, 3], [1, 2]):
            outer = dict(self.group, base_scene='project')
            self.model.plan_scenarios.return_value = {
                'reviews': [review(1, 'REJECT', '看板不兼容', '第三篇需独立项目')],
                'groups': [outer, dict(self.group, members=members)], 'dependencies': []}
            plan = plan_scenarios(self.docs, self.model)
            self.assertEqual(plan['groups'], [dict(outer, members=['a', 'b'])])
            self.assertIn('warning', plan)

    def test_single_success_does_not_call_model(self):
        self.docs[1].update(status='FAIL')
        plan = plan_scenarios(self.docs[:2], self.model)
        self.assertEqual(plan['independent'], ['a'])
        self.model.plan_scenarios.assert_not_called()

    def test_exact_paths_can_still_be_kept_separate(self):
        self.model.plan_scenarios.return_value = dict(groups=[], dependencies=[],
            reviews=[review(1, 'REJECT', '看板冲突', '项目删除会干扰验收')])
        plan = plan_scenarios([document('a'), document('b')], self.model)
        self.assertEqual(plan['independent'], ['a', 'b'])
        self.assertNotIn('warning', plan)

    def test_group_size_guidance_does_not_truncate_compatible_documents(self):
        stable = {'key': 'user_account', 'mode': 'stable', 'reason': '翻页'}
        docs = [document(str(i), states=[stable]) for i in range(11)]
        self.model.plan_scenarios.return_value = {
            'reviews': [review()], 'groups': [dict(self.group, members=list(range(1, 12)))], 'dependencies': []}
        plan = plan_scenarios(docs, self.model)
        self.assertEqual(plan['groups'][0]['members'], [d['document_id'] for d in docs])

    def test_bad_references_or_cycles_never_produce_partial_merges(self):
        for members in ([1, 1], [1, 3], [1, 4], [True, 2], [1]):
            self.check_rejected({'groups': [dict(self.group, members=members)]})
        for invalid in ({'groups': [dict(self.group, base_scene='board')]},
                        {'dependencies': [dict(self.edge, after=2)]}, {'dependencies': [dict(self.edge, before=0)]}):
            self.check_rejected(invalid)

    def check_rejected(self, invalid):
        with self.subTest(invalid=invalid):
            self.model.plan_scenarios.return_value = {'groups': [], 'dependencies': [], **invalid}
            plan = plan_scenarios(self.docs, self.model)
            self.assertIn('跨文档规划无效', plan['warning'])
            self.assertEqual(plan['independent'], ['a', 'b', 'c'])
            self.assertEqual(plan['groups'], [])
            self.assertEqual(plan['dependencies'], [])

    def test_retry_network_failure_preserves_valid_first_group(self):
        self.model.plan_scenarios.side_effect = [
            {'reviews': [review()], 'groups': [self.group], 'dependencies': [self.edge, self.edge]},
            IntegrationError('DeepSeek', 'HTTP_502')]
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(plan['groups'][0]['members'], ['a', 'b'])
        self.assertIn('HTTP_502', plan['warning'])

    def test_invalid_sibling_and_duplicate_edge_preserve_valid_plan(self):
        self.model.plan_scenarios.return_value = {
            'reviews': [review()], 'groups': [self.group, dict(self.group, members=[2, 3])],
            'dependencies': [self.edge, self.edge]}
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(plan['groups'][0]['members'], ['a', 'b'])
        self.assertEqual(len(plan['dependencies']), 1)
        self.assertIn('warning', plan)

    def test_duplicate_dependency_is_rejected_even_with_another_reason(self):
        for edge in (dict(self.edge, reason='另一条理由'), dict(self.edge, before=3, after=2)):
            self.model.plan_scenarios.return_value = {'reviews': [review()], 'groups': [self.group, self.group],
                                                      'dependencies': [self.edge, edge]}
            plan = plan_scenarios(self.docs, self.model)
            self.assertEqual(len(plan['groups']), 1)
            self.assertEqual(plan['dependencies'], [dict(self.edge, before='b', after='c')])
            self.assertIn('warning', plan)

    def test_persistent_modifications_cannot_share_a_lease(self):
        for key in ('user_account', 'registration_enabled'):
            change = {'key': key, 'mode': 'modify', 'reason': '第一次修改'}
            self.docs[0] = document('a', states=[change])
            self.docs[1] = document('b', states=[dict(change, reason='独立目标，仅执行互斥')])
            self.check_rejected({'groups': [self.group]})

    def test_failed_calls_without_reply_keep_features(self):
        for error in (ValueError('invalid'), IntegrationError('mock', 'HTTP_502')):
            self.model.plan_scenarios.side_effect = [TypeError('invalid'), error]
            plan = plan_scenarios(self.docs, self.model)
            self.assertEqual(plan['features'][0]['members'], ['a', 'b', 'c'])
            self.assertEqual(plan['independent'], ['a', 'b', 'c'])
            self.assertIn('warning', plan)

    def test_bad_revision_keeps_first_valid_collection(self):
        for failure in (ValueError('broken'), IntegrationError('mock', 'HTTP_502'), {}):
            self.model.plan_features.side_effect = [{'features': features(2)}, failure]
            plan = plan_scenarios(self.docs, self.model)
            self.assertEqual([f['members'] for f in plan['features']], [['a', 'b'], ['c']])
            self.assertEqual(len(plan['dependencies']), 1)
            self.assertIn('warning', plan)

    def test_mutex_does_not_override_persistent_or_stable_claims(self):
        lock = dict(key='state.channel', mode='mutex', reason='独立目标')
        for mode in ('modify', 'stable', 'require'):
            state = dict(lock, mode=mode, value=True)
            for claims in ([state], [lock, state]):
                self.docs[0] = document('a', states=claims)
                self.docs[1] = document('b', states=[lock])
                self.check_rejected({'groups': [self.group]})

    def test_partial_features_repair_preserves_dependency_analysis(self):
        client = ModelClient(api_key='test')
        invalid = {'features': features(2) + [{}, {'members': [4]}]}
        client._complete = Mock(side_effect=[
            {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(reply)}}]}
            for reply in (invalid, invalid, self.model.plan_scenarios.return_value)])
        plan = plan_scenarios(self.docs, client)
        retry = json.loads(client._complete.call_args_list[1].args[0]['messages'][1]['content'])
        self.assertEqual(retry['previous_candidate'], invalid)
        for message in ('第 2 项', '第 3 项', '遗漏文档 [3]'):
            self.assertIn(message, retry['validation_feedback'])
        self.assertEqual([f['members'] for f in plan['features']], [['a', 'b'], ['c']])
        self.assertEqual(plan['dependencies'][0]['after'], 'c')
        self.assertIn('warning', plan)

    def test_distinct_keys_and_multiple_reasons_in_one_document_are_allowed(self):
        change = {'key': 'user_account', 'mode': 'modify', 'reason': '新增'}
        self.docs[0] = document('a', states=[change, dict(change, reason='删除')])
        self.docs[1] = document('b', states=[dict(change, key='notifications')])
        plan = plan_scenarios(self.docs, self.model)
        self.assertEqual(plan['groups'][0]['members'], ['a', 'b'])

    def test_incompatible_state_requirements_never_share_a_base(self):
        state = {'key': 'registration', 'mode': 'require', 'reason': '注册'}
        self.docs[0] = document('a', states=[dict(state, value=False)])
        self.docs[1] = document('b', states=[dict(state, value=True)])
        self.check_rejected({'groups': [self.group]})

    def test_stability_and_global_effects_block_candidate_sharing(self):
        state = {'key': 'user_account', 'mode': 'modify', 'reason': '新增'}
        self.docs[0] = document('a', states=[dict(state, mode='stable')])
        for key in ('user_account', 'global'):
            self.docs[1] = document('b', states=[dict(state, key=key)])
            self.check_rejected({'groups': [self.group]})

    def test_network_failure_falls_back_without_model_retry_or_silent_merge(self):
        self.model.plan_scenarios.side_effect = IntegrationError('DeepSeek', 'HTTP_429')
        plan = plan_scenarios(self.docs, self.model)
        self.model.plan_scenarios.assert_called_once()
        self.assertEqual(plan['features'][0]['members'], ['a', 'b', 'c'])
        self.assertIn('HTTP_429', plan['warning'])
        self.assertEqual(plan['independent'], ['a', 'b', 'c'])
        self.assertIn('执行依赖未知', render_report({'documents': self.docs, 'scenario_plan': plan}))

    def test_validation_failure_retries_once_with_specific_feedback_and_recovers(self):
        client = ModelClient(api_key='test')
        invalid = {'groups': [
            self.group,
            {'members': [1, 2], 'base_scene': 'project > board > list', 'independent_logins': True},
        ], 'dependencies': []}
        fixed = {'reviews': [review()], 'groups': [self.group], 'dependencies': []}
        client._complete = Mock(side_effect=[
            {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps({'features': features(3)})}}]},
            {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(invalid)}}]},
            {'choices': [{'finish_reason': 'stop', 'message': {'content': json.dumps(fixed)}}]},
        ])
        plan = plan_scenarios(self.docs, client)
        self.assertEqual(client._complete.call_count, 3)
        retry_payload = json.loads(client._complete.call_args_list[-1].args[0]['messages'][1]['content'])
        self.assertIn('project > board > list', retry_payload['validation_feedback'])
        self.assertIn('成员 1', retry_payload['validation_feedback'])
        self.assertEqual(plan['groups'], [dict(self.group, members=['a', 'b'])])
        self.assertNotIn('warning', plan)

    def test_persistent_validation_failure_reports_specific_reason_in_warning(self):
        invalid = {'groups': [{'members': [1, 2], 'base_scene': 'project > board > list', 'independent_logins': True}],
                   'dependencies': []}
        self.model.plan_scenarios.return_value = invalid
        plan = plan_scenarios(self.docs, self.model)
        self.assertIn('跨文档规划无效', plan['warning'])
        self.assertIn('project > board > list', plan['warning'])
        self.assertIn('成员 1', plan['warning'])
        self.assertEqual(plan['groups'], [])
        self.assertEqual(plan['independent'], ['a', 'b', 'c'])
