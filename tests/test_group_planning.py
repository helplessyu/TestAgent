import unittest
from unittest.mock import Mock

from adapters import load_platform
from exceptions import DataPlanRejected
from workflow.group_planning import GroupPlanning, planning_units, split_unit
from workflow.resource_analysis import parallel_batches
from runtime.resource_locks import tag_resources


class GroupPlanningTests(unittest.TestCase):
    def test_limit_preserves_nested_groups(self):
        unit = [(None, d) for d in self.docs]
        first, rest = split_unit(unit, self.group.layers, 3)
        self.assertEqual([len(first[0]), len(rest[0])], [3, 2])
        self.assertEqual([g['members'] for g in first[1]], [list('abc'), list('ab')])
        self.assertEqual(first[1][0]['base_scene'], 'project > board')
        self.assertEqual(rest[1], [dict(members=list('de'), base_scene='project')])
        self.assertEqual(split_unit(unit, self.group.layers, 1)[0], ([unit[0]], []))

    def test_cap_keeps_interleaved_subgroups_before_feature_affinity(self):
        unit = [(None, dict(document_id=m)) for m in 'abcdefgh']
        layers = [dict(members=list('abcdefgh'), base_scene='root'),
                  dict(members=list('acegh'), base_scene='root > child')]
        features = [dict(members=list('abcd')), dict(members=list('efgh'))]
        first, rest = split_unit(unit, layers, 5, features)
        self.assertEqual({tuple(g['members']) for _, groups in (first, rest) for g in groups},
                         {tuple('acegh'), tuple('bdf')})
        self.assertEqual([x[1]['document_id'] for x in unit], list('abcdefgh'))

    def test_cap_keeps_three_deep_triples_instead_of_cutting_through_them(self):
        unit = [(None, dict(document_id=m)) for m in 'abcdefghi']
        layers = [dict(members=list('abcdefghi'), base_scene='root')]
        layers.extend(dict(members=list(ids), base_scene='root > child') for ids in ('adg', 'beh', 'cfi'))
        first, rest = split_unit(unit, layers, 5)
        second, third = split_unit(*rest, 5)
        self.assertEqual([''.join(groups[0]['members']) for _, groups in (first, second, third)],
                         ['adg', 'beh', 'cfi'])

    def test_cap_groups_interleaved_features_on_equal_paths(self):
        unit = [(None, dict(document_id=m)) for m in 'abcdef']
        features = [dict(members=list('ace')), dict(members=list('bdf'))]
        first, rest = split_unit(unit, [dict(members=list('abcdef'), base_scene='root')], 3, features)
        self.assertEqual(first[1][0]['members'], list('ace'))
        self.assertEqual(rest[1][0]['members'], list('bdf'))

    def setUp(self):
        self.docs = [dict(document_id=m, status='ANALYZED', analysis={'scene': {'login_tables': ['user_account']}},
                          target_conditions=[]) for m in 'abcde']
        layers = [dict(members=list('abcde'), base_scene='project'),
                  dict(members=list('abcd'), base_scene='project > board'),
                  dict(members=list('ab'), base_scene='project > board > list')]
        units = list(planning_units([(None, doc) for doc in self.docs], layers))
        self.assertEqual(len(units), 1)
        self.assertEqual(units[0][1], layers)
        for doc, key, identity in zip(self.docs, ('edit', 'delete'), ('5', '6')):
            doc['target_conditions'].append(dict(key=key, kind='card', scope='ROW', row_id=identity, binding=False))
        self.group = GroupPlanning(self.docs, layers, load_platform('4gaboards'))
        self.env = Mock()
        self.env.scope_metadata.return_value = {
            'project': {'parents': {'created_by_id': 'user_account'}},
            'board': {'parents': {'project_id': 'project'}}, 'list': {'parents': {'board_id': 'board'}},
            'card': {'parents': {'list_id': 'list'}}, 'user_account': {},
            'user_prefs': {'parents': {'id': 'user_account'}}}
        self.data = {m: {} for m in 'abcde'}
        self.plan = {'testData': self.data, 'uiAccess': {}}
        self.footprint = {'writes': []}

        def add(key, table, identity, members, **values):
            self.footprint['writes'].append(dict(table=table, values=dict(id=identity, **values)))
            if key == 'login':
                self.data[members]['accounts'] = {'main': identity}
            elif table == 'list' and len(members) == 1:
                self.data[members]['extra'] = {'list': [identity]}
            elif table == 'list':
                self.data[members[0]]['shared'] = {'list': identity}

        for n, m in enumerate('abcde', 10):
            add('login', 'user_account', str(n), m, password='NULL')
            add('prefs', 'user_prefs', str(n), m)
            targets = {t['key']: 'WRITE' for t in self.group.docs[m]['target_conditions']}
            self.plan['uiAccess'][m] = dict(reads=['project'], writes=[], targets=targets, unknown=[])
        add('base', 'project', '1', 'abcde', created_by_id='10')
        add('board', 'board', '2', 'abcd', project_id='1')
        add('list', 'list', '3', 'ab', board_id='2')
        add('list', 'list', '4', 'c', board_id='2')
        add('edit', 'card', '5', 'a', list_id='3')
        add('delete', 'card', '6', 'b', list_id='3')

    def test_frozen_handoff_rechecks_shared_and_private_rows(self):
        refs = self.group.validate(self.plan, self.footprint, self.env)
        plan = dict(testData=refs)
        self.group.validate_handoff(plan, self.footprint, self.env, None)
        refs['a']['shared_project']['id'] = '99'
        with self.assertRaises(ValueError):
            self.group.validate_handoff(plan, self.footprint, self.env, None)

    def test_prune_plan_drops_evicted_rows_and_rewrites_audit_creator(self):
        from tools.sql_policy import validate_data_plan
        docs = [dict(document_id=m, analysis=dict(scene=dict(base_scene='project', can_share_base=True,
                                                             login_tables=['user_account'], shared_states=[])),
                     target_conditions=[]) for m in ('a', 'b', 'c')]
        layers = [dict(base_scene='project', members=['a', 'b', 'c'])]
        group = GroupPlanning(docs, layers, load_platform('4gaboards'))
        setup_sql = '\n'.join([
            "INSERT INTO public.user_account (id, email, username, password) VALUES (1, 'a@t', 'ua', NULL), (2, 'b@t', 'ub', NULL), (3, 'c@t', 'uc', NULL);",
            "INSERT INTO public.user_prefs (id) VALUES (1), (2), (3);",
            "INSERT INTO public.project (id, created_by_id) VALUES (10, 1);",
            "INSERT INTO public.board (id, project_id, created_by_id) VALUES (20, 10, 1), (21, 10, 2);",
        ])
        teardown_sql = '\n'.join([
            f"DELETE FROM public.{t} WHERE id IN (SELECT row_id FROM data_control.resources "
            f"WHERE run_id=current_setting('data_control.cleaning_run')::uuid "
            f"AND creator_run_id=current_setting('data_control.cleaning_creator')::uuid "
            f"AND table_name='{t}' AND details->>'origin'='setup' AND NOT retired);"
            for t in ('board', 'project', 'user_prefs', 'user_account')
        ])
        plan = dict(
            setupSql=setup_sql, teardownSql=teardown_sql, expectedSetupRows=9,
            inspectedTables=['user_account', 'user_prefs', 'project', 'board'],
            uiAccess={m: dict(reads=['project'], writes=[], unknown=[], targets={}) for m in ('a', 'b', 'c')},
            testData={
                'a': dict(accounts=dict(u='1'), shared=dict(project='10'), extra=dict(board=['20'])),
                'b': dict(accounts=dict(u='2'), shared=dict(project='10'), extra=dict(board=['21'])),
                'c': dict(accounts=dict(u='3'), shared=dict(project='10')),
            },
        )
        from types import SimpleNamespace
        env = SimpleNamespace(scope_metadata=lambda tables: {
            t: ({'parents': {'created_by_id': 'user_account'}} if t == 'project'
                else {'parents': {'project_id': 'project', 'created_by_id': 'user_account'}} if t == 'board'
                else {}) for t in tables})
        checked = validate_data_plan(plan, '00000000-0000-0000-0000-000000000001', set(plan['inspectedTables']),
                                     platform=load_platform('4gaboards'), allow_series=False)
        plan['testData'] = group.validate(plan, checked['sql_footprint'], env)
        reduced = [dict(base_scene='project', members=['b', 'c'])]
        plan['auxiliaryIds'] = dict(user_account=['1', '2', '3'], board=['20', '21'], project=['10'])
        pruned = group.prune_plan(plan, reduced, {'a'})
        self.assertEqual(pruned['auxiliaryIds'], dict(user_account=['2', '3'], board=['21'], project=['10']))
        self.assertEqual(pruned['expectedSetupRows'], 6)
        self.assertNotIn('(1,', pruned['setupSql'])
        self.assertNotIn('(1)', pruned['setupSql'])
        self.assertNotIn('(20,', pruned['setupSql'])
        self.assertIn('(10, 2)', pruned['setupSql'])
        survivors = GroupPlanning(docs[1:], reduced, load_platform('4gaboards'))
        rechecked = validate_data_plan(pruned, '00000000-0000-0000-0000-000000000002', set(pruned['inspectedTables']),
                                       platform=load_platform('4gaboards'), allow_series=False)
        pruned['testData'] = survivors.validate(dict(testData=survivors.handoff_inputs(pruned['testData'], demote_shared=True)),
                                                rechecked['sql_footprint'], env)
        survivors.validate_handoff(pruned, rechecked['sql_footprint'], env, None)

    def test_shared_ancestors_with_private_logins_and_two_separate_tasks(self):
        self.group.validate(self.plan, self.footprint, self.env)
        self.assertEqual(len(self.footprint['writes']), 16)

    def test_public_audit_link_only_accepts_a_member_of_that_layer(self):
        self.env.scope_metadata.return_value['board']['parents']['updated_by_id'] = 'user_account'
        board = next(row['values'] for row in self.footprint['writes'] if row['table'] == 'board')
        board['updated_by_id'] = '11'
        self.group.validate(self.plan, self.footprint, self.env)
        board['updated_by_id'] = '14'
        with self.assertRaisesRegex(ValueError, 'board id=2 updated_by_id=14 → user_account.*父行 ID：10, 11, 12, 13'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_parallel_batches_reserve_every_group_members_claims(self):
        documents = [
            {'document_id': 'a', 'group_id': 'group', 'resources': tag_resources(observed=['project'])},
            {'document_id': 'b', 'group_id': 'group', 'resources': tag_resources(setup=['card'])},
            {'document_id': 'free', 'resources': tag_resources(observed=['project'])},
            {'document_id': 'blocked', 'resources': tag_resources(stable=['card'])},
        ]
        self.assertEqual(parallel_batches(documents), [
            {'groups': ['group'], 'documents': ['free']},
            {'groups': [], 'documents': ['blocked']},
        ])

    def test_internal_rounds_keep_compatible_members_and_external_units_parallel(self):
        from tools.review_report import batch_section
        from workflow.resource_analysis import document_conflicts
        docs = [dict(document_id=k, group_id='g', resources=r) for k, r in (
            ('a', tag_resources(protected=['queue'])),
            ('b', tag_resources(runtime=['queue'])),
            ('c', tag_resources(observed=['catalog'])))]
        docs.extend([dict(document_id='free', resources=tag_resources(observed=['catalog'])),
                     dict(document_id='blocked', resources=tag_resources(observed=['queue']))])
        batches = parallel_batches(docs)
        self.assertEqual(batches, [
            dict(groups=['g'], documents=['free'], member_rounds={'g': [['a', 'c'], ['b']]}),
            dict(groups=[], documents=['blocked'])])
        self.assertEqual([p['documents'] for p in document_conflicts(docs)], [['a', 'b'], ['a', 'blocked']])
        report = '\n'.join(batch_section(batches, {d['document_id']: d['document_id'] for d in docs},
                                         {'g': list('abc')}))
        self.assertIn('建议并发 3 篇', report)
        self.assertIn('a、c → b', report)

    def test_single_target_cannot_be_a_shared_container(self):
        for index, doc in enumerate(self.docs):
            doc['target_conditions'] = [dict(kind='project', scope='ROW', binding=False, row_id=str(index+1))]
        with self.assertRaisesRegex(ValueError, '独立目标'):
            GroupPlanning(self.docs, self.group.layers, self.group.platform)
        self.assertEqual([d['target_conditions'][0]['row_id'] for d in self.docs], list('12345'))

    def test_other_members_private_parent_cannot_be_referenced(self):
        self.footprint['writes'][-1]['values']['list_id'] = '4'
        with self.assertRaisesRegex(ValueError, 'card id=6 list_id=4 → list.*父行 ID：3'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_login_can_also_be_the_target_with_dynamic_profile_key(self):
        self.env.scope_metadata.return_value['user_prefs']['parents'] = {}
        self.group.platform = load_platform('generic')
        for doc in self.group.docs.values():
            doc['analysis']['scene']['login_tables'] = ['user_account', 'user_prefs']
        self.group.docs['a']['target_conditions'].append(
            dict(key='t2', kind='user_account', scope='ROW', row_id='10', binding=False))
        project = next(row['values'] for row in self.footprint['writes'] if row['table'] == 'project')
        project.pop('created_by_id')
        handoff = self.group.validate(self.plan, self.footprint, self.env, shared_parents={'user_prefs': 'user_account'})
        self.assertEqual(handoff['a']['t2'], handoff['a']['account_main'])
        self.assertIn('user_prefs_10', handoff['a'])
        self.data['b']['accounts']['main'] = '10'
        with self.assertRaisesRegex(ValueError, '私有行'):
            self.group.validate(self.plan, self.footprint, self.env, shared_parents={'user_prefs': 'user_account'})

    def test_conflicting_shared_key_is_rejected(self):
        self.env.scope_metadata.return_value['user_prefs']['parents']['id'] = 'card'
        with self.assertRaisesRegex(ValueError, '共享主键与已有关联冲突'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_shared_key_without_foreign_key_propagates_document_and_case(self):
        from workflow.handoff import case_data_owners, ownership_metadata
        self.env.scope_metadata.return_value['user_prefs']['parents'] = {}
        targets = [dict(key='t1', kind='user_account', scope='ROW', row_id='10', case_ids=['a#1'])]
        self.group.docs['a']['target_conditions'].extend(targets)
        data = self.group.validate(self.plan, self.footprint, self.env,
                                   shared_parents=self.group.platform.shared_primary_keys)
        ownership = ownership_metadata(self.group.metadata, self.group.platform.shared_primary_keys)
        self.assertEqual(self.group.metadata['user_prefs']['parents'], {})
        owners = case_data_owners(targets, data['a'], self.footprint, ownership,
                                  self.group.platform.shared_audit_links)
        self.assertEqual(owners['user_prefs_10'], ['a#1'])
        self.assertNotIn('user_prefs_10', data['b'])
        self.data['b']['extra'] = {'user_prefs': ['10']}
        with self.assertRaisesRegex(ValueError, '跨文档'):
            self.group.validate(self.plan, self.footprint, self.env,
                                shared_parents=self.group.platform.shared_primary_keys)

    def test_shared_account_or_duplicate_task_fails(self):
        self.data['b']['accounts']['main'] = '10'
        with self.assertRaisesRegex(ValueError, '私有行'):
            self.group.validate(self.plan, self.footprint, self.env)
        self.data['b']['accounts']['main'] = '11'
        self.data['b']['extra'] = {'card': ['5']}
        with self.assertRaisesRegex(ValueError, '私有行'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_duplicate_shared_extra_identifies_member_and_private_field(self):
        self.data['a']['shared']['project'] = '1'
        self.data['a']['extra'] = {'project': ['1']}
        with self.assertRaisesRegex(ValueError, r'文档 a .*shared.*extra.project'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_shared_parent_alone_cannot_assign_private_child(self):
        del self.data['c']['extra']
        with self.assertRaisesRegex(ValueError, 'list:4'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_audit_link_is_not_enough_to_assign_a_private_row(self):
        self.env.scope_metadata.return_value['label'] = {'parents': {'created_by_id': 'user_account'}}
        self.footprint['writes'].append(dict(table='label', values=dict(id='91', created_by_id='10')))
        with self.assertRaisesRegex(ValueError, 'label:91'):
            self.group.validate(self.plan, self.footprint, self.env)

    def test_private_child_cycle_and_shared_primary_key(self):
        self.env.scope_metadata.return_value['attachment'] = {'parents': {'card_id': 'card'}}
        self.env.scope_metadata.return_value['card']['parents']['cover_id'] = 'attachment'
        self.footprint['writes'][-1]['values']['cover_id'] = '91'
        self.footprint['writes'].append(dict(table='attachment', values=dict(id='91', card_id='6')))
        data = self.group.validate(self.plan, self.footprint, self.env)
        self.assertIn('attachment_91', data['b'])
        self.assertNotIn('attachment_91', data['a'])
        self.assertIn('user_prefs_11', data['b'])
        self.assertEqual(data['b']['account_main']['id'], '11')

    def test_conflicting_corrections_split_before_sql_and_keep_individual_constraints(self):
        for doc in self.docs:
            doc['analysis']['scene'].update(base_scene='project > board > list', shared_states=[], can_share_base=True, data_requirements='')
        self.plan['corrections'] = [
            dict(document_id=m, field='shared_states', reason='验收条件',
                 value=[dict(key='project', mode='require', impact='global', value=value, reason='前置条件')])
            for m, value in [('a', True), ('b', False)]]
        with self.assertRaisesRegex(DataPlanRejected, '文档 b.*project.*所需状态不同') as caught:
            self.group.resolve(self.plan, self.env.scope_metadata.return_value)
        self.assertEqual(caught.exception.excluded, {'b'})
        for doc, value in zip(self.docs, (True, False)):
            self.assertIs(doc['analysis']['scene']['shared_states'][0]['value'], value)

    def test_missing_member_or_public_write_fails(self):
        self.plan['uiAccess']['c']['writes'] = ['board']
        with self.assertRaisesRegex(ValueError, '文档 c.*共享容器.*board'):
            self.group.resolve(self.plan, {'board': {}, 'project': {}})
        self.plan['uiAccess']['c'].update(writes=[], unknown=[
            dict(description='可能持久化', impact='WRITE', tables=[], reason='范围未知')])
        with self.assertRaisesRegex(ValueError, '文档 c.*全局独占'):
            self.group.resolve(self.plan, {'board': {}, 'project': {}})
        del self.data['e']
        with self.assertRaisesRegex(ValueError, '完整覆盖'):
            self.group.resolve(self.plan, {})
