import copy
import unittest
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from tools.review_report import generate_report, render_report
from runtime.resource_locks import tag_resources
from workflow.resource_analysis import conflict_report


class ReviewReportTests(unittest.TestCase):
    def test_cluster_report_rejects_mismatched_baseline(self):
        from tools.cluster_report import render_experiment
        baseline = {'plan': {'features': [dict(name='测试', members=['other'], reasons=['依据'])]}}
        with self.assertRaisesRegex(ValueError, '集合成员'):
            render_experiment({'documents': [self.document()]}, {'features': []}, baseline)

    def test_cluster_report_requires_pair_and_protects_inputs(self):
        with self.assertRaisesRegex(ValueError, 'baseline'):
            generate_report('plan.json', clusters='clusters.json')
        with self.assertRaisesRegex(ValueError, '覆盖'):
            generate_report('plan.json', 'base.json', clusters='clusters.json', baseline='base.json')

    def test_example_counts_shared_setup_once_and_handles_no_sql(self):
        from tools.cluster_report import _example
        docs = [dict(self.document(), document_id=k, title=k, sql_plan={'group_id': 'shared'} if k != 'c' else None,
                     resources=tag_resources()) for k in 'abc']
        feature = dict(name='业务集合', members=list('abc'), reasons=['验收'] * 3)
        plan = dict(documents=docs, input_errors=[], skipped_files=[], scenario_plan=dict(features=[feature]),
                    group_plans={'shared': {'preflight': {'registered_rows': 10}}})
        report = _example(plan)
        self.assertIn('预检登记 10 行', report)
        self.assertIn('无需造数', report)

    def document(self):
        return {'document_id': 'abc', 'scenario_id': 'demo', 'status': 'PLANNED',
                'case_ids': ['demo#1'], 'source_path': 'demo.md',
                'analysis': {'scene': {'document': 'demo', 'base_scene': 'project > board',
                            'can_share_base': True, 'data_requirements': '需要用户', 'login_tables': ['auth_session'],
                            'shared_states': [{'key': 'user_account', 'mode': 'modify', 'reason': '修改用户名'}]}},
                'target_conditions': [{'key': 'login', 'kind': 'user_account', 'scope': 'ROW',
                                       'mode': 'READ', 'row_id': '1', 'evidence': '登录'}],
                'resources': tag_resources(protected=['user_account'], setup=['user_account']),
                'sql_plan': {'setupSql': 'INSERT exact;', 'teardownSql': 'DELETE exact;',
                             'preflight': {'ok': True, 'rolled_back': True, 'registered_rows': 1},
                             'sql_footprint': {'writes': [{'table': 'user_account', 'count': 1,
                                  'values': {'id': '1', 'email': "'a|b@example.test'"}}]},
                             'scope_metadata': {'user_account': {'unique': [['id'], ['email']]}}}}

    def test_sql_and_business_tags_without_mutating_input(self):
        manifest = {'documents': [self.document()], 'input_errors': []}
        before = copy.deepcopy(manifest)
        report = render_report(manifest)
        for text in ('INSERT exact;', 'DELETE exact;', 'a\\|b@example.test',
                     '模块独占', 'UI 写入', 'auth_session', '需要用户', 'project &gt; board', 'user_account', '修改用户名', '回滚'):
            self.assertIn(text, report)
        self.assertEqual(manifest, before)

    def test_initial_scene_keeps_original_intent_separate_from_assigned_targets(self):
        doc = self.document()
        doc['analysis']['resource_intent'] = [{'key': 'login', 'binding': False, 'row_id': None}]
        report = render_report({'documents': [doc]})
        initial, assigned = report.split('#### 目标分配与 UI 访问范围')
        for field in ('login_tables', 'base_scene', 'can_share_base', 'data_requirements', 'shared_states', 'resource_intent'):
            self.assertIn(f'| {field} |', initial)
        self.assertIn('| data_requirements | 用例数据需求 | 需要用户 |', initial)
        self.assertIn('"row_id": null', initial)
        self.assertIn('| login | user_account | ROW | READ | 1 |', assigned)

    def test_conflicts_include_tag_overlap_and_failed_docs_are_excluded(self):
        a = self.document()
        b = dict(self.document(), document_id='b', scenario_id='second',
                 resources=tag_resources(stable=['user_account']))
        failed = {'document_id': 'c', 'scenario_id': 'failed', 'status': 'FAIL',
                  'error': '完整错误\nline 2', 'case_ids': []}
        report = render_report({'documents': [a, b, failed], 'input_errors': []})
        self.assertIn('冲突对：1；无冲突可并行对：0', report)
        self.assertIn('批次完整性：不完整（1 篇失败，以下冲突与分批仅统计成功文档）', report)
        self.assertIn('完整错误\nline 2', report)
        self.assertIn('user_account：业务模块独占', report)

    def test_unfinished_and_missing_metadata_remain_explicitly_unknown(self):
        a = self.document()
        a['sql_plan'].pop('scope_metadata')
        report = render_report({'documents': [a, {'document_id': 'b', 'status': 'ANALYZED'}]})
        self.assertIn('未编译', report)
        self.assertIn('批次完整性：不完整（1 篇未完成，以下冲突与分批仅统计成功文档）', report)

    def test_identity_only_draft_does_not_invent_ui_read_modes(self):
        doc = self.document()
        doc['status'] = 'ANALYZED'
        doc.pop('sql_plan')
        doc.pop('resources')
        doc['target_conditions'][0].pop('mode')
        report = render_report({'documents': [doc]})
        self.assertIn('尚未完成', report)
        self.assertIn('未编译', report)

    def test_generate_preserves_plan_and_lists_compatible_pairs(self):
        a = self.document()
        b = dict(self.document(), document_id='b', scenario_id='other',
                 resources=tag_resources(observed=['other']))
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'preprocess-plan.json'
            path.write_text(json.dumps({'documents': [a, b]}), encoding='utf-8')
            original = path.read_bytes()
            output = generate_report(path)
            self.assertIn('冲突对：0；无冲突可并行对：1', output.read_text(encoding='utf-8'))
            self.assertEqual(path.read_bytes(), original)
            with self.assertRaisesRegex(ValueError, '不能覆盖'):
                generate_report(path, path)

    def test_exclusive_documents_conflict_without_overlapping_names(self):
        a = self.document()
        b = dict(self.document(), document_id='b', scenario_id='exclusive',
                 resources=tag_resources(exclusive=True))
        report = render_report({'documents': [a, b]})
        self.assertIn('全局独占声明', report)
        self.assertIn('冲突对：1；无冲突可并行对：0', report)

    def test_feature_is_not_a_lock(self):
        docs = [dict(self.document(), document_id=k, scenario_id=k, resources=resources, sql_plan=None)
                for k, resources in zip('abc', [tag_resources(stable=['member']),
                    tag_resources(runtime=['member']), tag_resources(observed=['label'])])]
        scenario = dict(features=[dict(name='筛选', members=['a', 'c'], reasons=['成员筛选', '标签筛选']),
                                  dict(name='成员管理', members=['b'], reasons=['删除成员'])], dependencies=[])
        report = conflict_report(dict(documents=docs, scenario_plan=scenario, input_errors=[], skipped_files=[]))
        self.assertEqual(report['feature_schedule']['matrix']['F1']['F2'], '×')
        self.assertEqual(report['batches'][0]['documents'], ['a', 'c'])
        docs.reverse()
        report = conflict_report(dict(documents=docs, scenario_plan=scenario, input_errors=[], skipped_files=[]))
        self.assertEqual(report['batches'][0]['documents'], ['c', 'b'])

    def test_internal_conflict_keeps_members_in_separate_execution_batches(self):
        docs = [dict(self.document(), document_id=k, scenario_id=k, resources=r, sql_plan=None)
                for k, r in zip('ab', [tag_resources(stable=['member']), tag_resources(runtime=['member'])])]
        scenario = dict(features=[dict(name='成员管理', members=['a', 'b'], reasons=['查询', '修改'])])
        manifest = dict(documents=docs, scenario_plan=scenario, input_errors=[], skipped_files=[])
        report = conflict_report(manifest)
        self.assertEqual(len(report['batches']), 2)
        schedule = report['feature_schedule']
        self.assertEqual(schedule['internal_conflicts'][0]['documents'], ['a', 'b'])
        self.assertEqual(schedule['matrix']['F1']['F1'], '×')
        rendered = render_report(manifest)
        self.assertIn('D1 a（F1）', rendered)
        self.assertIn('D2 b（F1）', rendered)
        self.assertNotIn('功能集合建议批次', rendered)

    def test_feature_matrix_uses_all_members_and_respects_advisory_edges(self):
        docs = [dict(self.document(), document_id=k, scenario_id=k, resources=resources, sql_plan=None)
                for k, resources in zip('abcde', [tag_resources(), tag_resources(stable=['card']),
                    tag_resources(runtime=['card']), tag_resources(), tag_resources(exclusive=True)])]
        scenario = dict(features=[dict(name=k, members=list(k), reasons=['业务归类'] * len(k)) for k in ('ab', 'c', 'd', 'e')],
                        dependencies=[dict(before='d', after='c', reason='提交回执')])
        manifest = dict(documents=docs, scenario_plan=scenario, input_errors=[], skipped_files=[])
        plan = conflict_report(manifest)['feature_schedule']
        self.assertEqual(plan['batches'], [['F1', 'F3'], ['F2'], ['F4']])
        self.assertEqual(plan['dependencies'], [dict(before='F3', after='F2', reason='提交回执')])
        self.assertEqual(plan['matrix']['F2']['F1'], '×')
        report = render_report(manifest)
        self.assertIn('## 业务功能分类', report)
        self.assertIn('D1 a（F1）、D2 b（F1）、D4 d（F3）', report)
        self.assertIn('| F3 | F2 | 提交回执 |', report)
        self.assertNotIn('功能集合资源冲突矩阵', report)
        self.assertNotIn('功能集合建议批次', report)
        docs[3]['status'] = 'FAIL'
        partial = conflict_report(manifest)['feature_schedule']
        self.assertEqual(partial['incomplete'], ['F3'])
        self.assertEqual(partial['blocked'], ['F2'])
        self.assertEqual(partial['matrix']['F1']['F3'], '?')
        docs[3]['status'] = 'PLANNED'
        scenario['dependencies'] = [dict(before='a', after='c', reason='提交'),
                                    dict(before='c', after='b', reason='回执')]
        self.assertEqual(conflict_report(manifest)['feature_schedule']['blocked'], ['F1', 'F2'])

    def test_unit_matrix_aggregates_members_and_includes_standalone_documents(self):
        docs = []
        for name, group, resources in [
                ('A1', 'ga', tag_resources()), ('A2', 'ga', tag_resources(stable=['card'])),
                ('B1', 'gb', tag_resources()), ('B2', 'gb', tag_resources(runtime=['card'])),
                ('C', None, tag_resources()), ('D', None, tag_resources(exclusive=True))]:
            docs.append(dict(self.document(), document_id=name, scenario_id=name, resources=resources,
                             sql_plan={'group_id': group, 'testData': {}} if group else None))
        report = render_report({'documents': docs})
        self.assertIn('## 组级并行关系表', report)
        self.assertIn('### 组级冲突矩阵', report)
        self.assertIn('| G1 | — | × | ✓ | × |', report)
        self.assertIn('| G2 | × | — | ✓ | × |', report)
        self.assertIn('| D1 | ✓ | ✓ | — | × |', report)
        self.assertIn('| D2 | × | × | × | — |', report)
        self.assertIn('可并行 2 对，冲突 4 对', report)
        self.assertIn('| D1 | C | 1 | G1、G2 | D2 |', report)
        self.assertIn('| D2 | D | 1 | 无 | G1、G2、D1 |', report)

    def test_execution_inventory_counts_actual_shared_instances_and_group_blockers(self):
        first = dict(self.document(), resources=tag_resources())
        second = dict(self.document(), document_id='b', scenario_id='second',
                      resources=tag_resources(runtime=['card']))
        outside = dict(self.document(), document_id='c', scenario_id='outside', sql_plan=None,
                       resources=tag_resources(stable=['card']))
        outside['analysis']['scene']['shared_states'] = [
            {'key': 'card', 'mode': 'stable', 'reason': '验收期间卡片数量保持不变'}]
        shared = {'table': 'project', 'id': '42'}
        data = {'abc': {'parent': shared, 'alias': shared}, 'b': {'parent': shared}}
        group = {'testData': data, 'reason': '共享项目', 'setupSql': 'INSERT;', 'teardownSql': 'DELETE;',
                 'preflight': {'registered_rows': 1}}
        for doc in first, second:
            doc['sql_plan'] = {'group_id': 'group-1', 'testData': data[doc['document_id']]}
        report = render_report({'documents': [first, second, outside], 'group_plans': {'group-1': group},
            'scenario_plan': {'groups': [], 'independent': ['c'],
                              'dependencies': [{'before': 'abc', 'after': 'c', 'reason': '读取前置结果'}]}})
        for expected in ('## 执行场景 S′、辅助 API 与造数复用', '组级 SQL 1 套，独立 SQL 0 套，无需造数 1 篇',
                         '组内共享复用：计划新建 1 行公共数据，被成员文档共用 2 次（少建 1 行；同文档多次引用只计 1 次）。',
                         '| 造数方式 |', '组级（G1）', '| G1 | project | 42 |',
                         'outside · card · 验收期间卡片数量保持不变', '建议前置文档',
                         '涉及组级租约的阻塞', '| D1 | G1 |',
                         '共 2 个批次，单批最高可并行 2 篇（可并行批次 1 个，单跑批次 1 个）',
                         '| 可并行（2 篇） | G1（2 篇）：demo、second | 无 | 批内文档无资源冲突，可同时并行 |',
                         '| 单跑（1 篇） | 无 | D1 outside | 保持稳定（card），须与其他批次错开 |',
                         '可并行 · 第 1 批（同批 2 篇）', '串行单跑 · 第 2 批（保持稳定：card）'):
            self.assertIn(expected, report)
        self.assertIn('辅助 API', report)
        self.assertIn('### G1 组级 SQL 与回滚预检', report)
        self.assertIn('[G1](#sql-G1)', report)
        self.assertLess(report.index('## 编号与文档对照'), report.index('## 组级并行关系表'))
        self.assertIn('### D1 未归类', report)
        self.assertNotIn('组级 SQL 与回滚预检 group-1', report)
        self.assertIn('POST /groups/group-1/setup', report)
        self.assertIn('POST /groups/group-1/teardown', report)
        self.assertNotIn('/documents/abc/setup', report)
        self.assertIn('POST /documents/c/setup', report)
        self.assertIn('依赖模块', report)

    def test_enhanced_scenarios_match_service_and_omits_failed_documents(self):
        from tests.test_resource_service import document
        from runtime.resource_service import ResourceService, load_plan
        with TemporaryDirectory() as directory:
            root = Path(directory)
            doc = document(root)
            failed = {'document_id': 'failed', 'status': 'FAIL', 'error': 'private', 'case_ids': []}
            path = root / 'plan.json'
            path.write_text(json.dumps({'mode': 'preprocess', 'version': 1, 'documents': [doc, failed]}))
            expected = ResourceService(load_plan(path), None, root / 'state').public_plan()
            report = generate_report(path).read_text(encoding='utf-8')
            public = json.loads(report.split('## 附录 · 增强测试场景 S′ JSON')[1].split('```json')[1].split('```')[0])
            self.assertNotIn('浏览器端公开清单', report)
            self.assertEqual(public, expected)
            self.assertEqual(public['documents'][0]['cases'][0]['steps'], '打开列表')
            self.assertNotIn('sql_plan', json.dumps(public))
            self.assertNotIn('private', json.dumps(public))
            pending = dict(doc)
            del pending['plan_hash']
            preview = render_report({'mode': 'preprocess', 'version': 1, 'documents': [pending]})
            self.assertIn('S′ 校验未通过', preview)
            self.assertNotIn('## 附录 · 增强测试场景 S′ JSON', preview)
            Path(doc['source_path']).write_text('changed')
            self.assertNotIn('## 附录 · 增强测试场景 S′ JSON', generate_report(path).read_text(encoding='utf-8'))

    def test_exclusive_reasons_explain_shared_states_and_rule_protections(self):
        first = self.document()
        first['resources'] = tag_resources(protected=['system_notification', 'user_account'], setup=['user_account'])
        first['scope_notes'] = ['唯一索引无法精确编译，按业务模块互斥：system_notification']
        second = dict(self.document(), document_id='b', scenario_id='intro',
                      analysis={'scene': {'document': 'intro', 'base_scene': '', 'can_share_base': False,
                                          'data_requirements': '', 'login_tables': [], 'shared_states': []}},
                      resources=tag_resources(protected=['system_notification'], runtime=['system_notification']),
                      scope_notes=['唯一索引无法精确编译，按业务模块互斥：system_notification'])
        report = render_report({'documents': [first, second]})
        for expected in ('独占依据',
                         'user_account（共享状态修改）：修改用户名',
                         'system_notification（规则保护）：唯一索引无法精确编译，按业务模块互斥',
                         'intro · system_notification · 唯一索引无法精确编译，按业务模块互斥'):
            self.assertIn(expected, report)

    def test_feature_tags_and_instance_vs_module_scopes_in_report(self):
        shared_res_1 = tag_resources(
            setup=['workspace', 'folder', 'item', 'account'],
            runtime=['item'],
            observed=['workspace', 'folder', 'item', 'account'],
            protected=['item'],
        )
        shared_res_1['scopes'] = {
            'setup': {'workspace': ['workspace:101'], 'folder': ['workspace:101/folder:11'],
                      'item': ['workspace:101/folder:11/item:21'], 'account': ['account:301']},
            'write': {'item': ['workspace:101/folder:11/item:21']},
            'read': {'workspace': ['workspace:101'], 'folder': ['workspace:101/folder:11'],
                     'item': ['workspace:101/folder:11/item:21'], 'account': ['account:301']},
            'exclusive': {'item': ['workspace:101/folder:11/item:21']},
        }
        shared_res_2 = tag_resources(
            setup=['workspace', 'folder', 'item', 'account'],
            runtime=['item'],
            observed=['workspace', 'folder', 'item', 'account'],
            protected=['item'],
        )
        shared_res_2['scopes'] = {
            'setup': {'workspace': ['workspace:101'], 'folder': ['workspace:101/folder:12'],
                      'item': ['workspace:101/folder:12/item:22'], 'account': ['account:302']},
            'write': {'item': ['workspace:101/folder:12/item:22']},
            'read': {'workspace': ['workspace:101'], 'folder': ['workspace:101/folder:12'],
                     'item': ['workspace:101/folder:12/item:22'], 'account': ['account:302']},
            'exclusive': {'item': ['workspace:101/folder:12/item:22']},
        }
        unscoped_res = tag_resources(
            setup=['workspace', 'item', 'account'],
            runtime=['item', 'audit_log'],
            observed=['workspace', 'item', 'account'],
        )
        unscoped_res['scopes'] = {
            'setup': {'workspace': ['workspace:202'], 'item': ['workspace:202/item:31'], 'account': ['account:401']},
            'read': {'workspace': ['workspace:202'], 'account': ['account:401']},
        }
        g1 = dict(self.document(), document_id='d1', scenario_id='doc-one', resources=shared_res_1,
                  sql_plan={'group_id': 'grp-1', 'testData': {'ws': {'table': 'workspace', 'id': '101'}}})
        g2 = dict(self.document(), document_id='d2', scenario_id='doc-two', resources=shared_res_2,
                  sql_plan={'group_id': 'grp-1', 'testData': {'ws': {'table': 'workspace', 'id': '101'}}})
        d3 = dict(self.document(), document_id='d3', scenario_id='doc-three', resources=unscoped_res)
        group = {'testData': {'d1': {'ws': {'table': 'workspace', 'id': '101'}},
                              'd2': {'ws': {'table': 'workspace', 'id': '101'}}},
                 'reason': '共享工作区', 'setupSql': 'INSERT;', 'teardownSql': 'DELETE;',
                 'preflight': {'ok': True, 'rolled_back': True, 'registered_rows': 5}}
        manifest = {
            'documents': [g1, g2, d3],
            'group_plans': {'grp-1': group},
            'scenario_plan': {
                'features': [
                    {'name': '主题一', 'members': ['d1', 'd3'], 'reasons': ['归类1', '归类3']},
                    {'name': '主题二', 'members': ['d2'], 'reasons': ['归类2']},
                ],
                'dependencies': [],
            },
        }
        report = render_report(manifest)
        for expected in (
            'G1（2 篇）：doc-one（F1）、doc-two（F2）',
            'D1 doc-three（F1）',
            '| G1 | doc-one（F1）、doc-two（F2） |',
            'workspace:101（共享，含 folder×1、item×1）',
            '无（全实例隔离）',
            'workspace:202',
            'UI 写：audit_log、item',
            'doc-three（F1） · item · 全模块（UI 写、UI 读）',
            '以下 2 篇：doc-one（F1）、doc-two（F2）',
        ):
            self.assertIn(expected, report)
        self.assertNotIn('功能集合建议批次', report)


if __name__ == '__main__':
    unittest.main()
