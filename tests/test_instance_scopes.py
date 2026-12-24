import unittest

from runtime.resource_locks import ResourceOccupancy, conflict_reasons, dependency_modules, module_resources, tag_resources, member_claims
from workflow.scenario_planner import check_sharing, logical_conflict
from workflow.planning_corrections import corrected_analysis
from tools.scenario_evaluator import validate_shared_states
from workflow.resource_analysis import compile_resources, protect_collisions


def resources(project, board, key=None, scope=None, *, unknown=False):
    states = [dict(key=key, mode='modify', **(dict(impact='container', container=scope) if scope else dict(impact='global')))] if key else []
    target = dict(kind='board', scope='ROW', row_id=board, binding=False, mode='READ', key='b')
    access = dict(reads=['board'], writes=[], unknown=[])
    if unknown:
        access['unknown'].append(dict(description='side effect', impact='WRITE', tables=['board'], reason='unknown'))
    analysis = dict(resource_intent=[target], scene=dict(shared_states=states), access=access)
    rows = [dict(table='project', values=dict(id=project)),
            dict(table='board', values=dict(id=board, project_id=project))]
    return compile_resources(analysis, [target], dict(writes=rows), dict(
        project={}, board=dict(parents={'project_id': 'project'})), platform='4gaboards')[0]


class InstanceScopes(unittest.TestCase):
    def test_private_intermediate_container_and_empty_prefix(self):
        state = dict(key='card', impact='container', container='list', mode='modify')
        scene = dict(base_scene='project > board', shared_states=[state])
        docs = [dict(document_id=k, analysis=dict(scene=scene),
                     target_conditions=[dict(scope='ROW', kind='card')]) for k in 'ab']
        for base in ('project', 'project > board'):
            self.assertIsNone(logical_conflict(docs, base))
        self.assertTrue(logical_conflict(docs, ''))
        docs[0]['target_conditions'][0]['kind'] = 'project'
        self.assertTrue(logical_conflict(docs, 'project'))

    def test_self_correction_requires_matching_row(self):
        original = dict(scene=dict(base_scene='', can_share_base=False, login_tables=[],
                                   data_requirements='', shared_states=[]), resource_intent=[])
        change = dict(field='shared_states', reason='test',
                      value=[dict(key='card', impact='self', mode='modify', reason='test')])
        with self.assertRaisesRegex(ValueError, 'ROW'):
            corrected_analysis(original, [change], {'card': {}})

    def test_member_keeps_unscoped_exclusive(self):
        for locks in (tag_resources([dict(key='comment', mode='modify', impact='global')], setup=['comment']),
                      tag_resources(protected=['comment'], setup=['comment'])):
            self.assertEqual(member_claims(locks)['exclusive_tags'], ['comment'])

    def test_generic_account_and_business_parent(self):
        meta = dict(person={}, session=dict(parents={'actor_id': 'person'}), ticket={},
                    reply=dict(parents={'ticket_id': 'ticket', 'author_id': 'person'}))
        rows = [dict(table=t, values=dict(id=i, **v)) for t, i, v in [
            ('person', '1', {}), ('session', '2', dict(actor_id='1')), ('ticket', '3', {}),
            ('reply', '4', dict(ticket_id='3', author_id='1'))]]
        states = [dict(key='session', impact='account', mode='modify')]
        scene = dict(login_tables=['session', 'person'], shared_states=states)
        analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[], scene=scene,
                        access=dict(reads=['reply'], writes=['session'], unknown=[]))
        locks, _ = compile_resources(analysis, [], dict(writes=rows), meta)
        self.assertEqual(locks['scopes']['exclusive']['session'], ['person:1'])
        self.assertEqual(locks['scopes']['setup']['reply'], ['ticket:3/reply:4'])

    def test_unknown_write_requires_both_explicit_boundary_and_verified_ownership(self):
        from contracts.document_scope import access_unknown
        meta = dict(user_account={}, user_prefs={})
        rows = [dict(table=t, values=dict(id='8')) for t in meta]
        state = dict(key='user_prefs', mode='modify', impact='account')
        unknown = dict(description='可能记录视图', impact='WRITE', tables=['user_prefs'], reason='仅本人')
        def compile_write():
            access = dict(reads=['user_prefs'], writes=[], unknown=access_unknown([unknown], catalog=meta))
            analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[], access=access,
                            scene=dict(shared_states=[state]))
            locks, _ = compile_resources(analysis, [], dict(writes=rows), meta, platform='4gaboards')
            return locks['scopes'].get('write', {})
        self.assertEqual(compile_write(), {})
        unknown['bounded_tables'] = ['user_prefs']
        self.assertEqual(compile_write(), {'user_prefs': ['user_account:8']})
        rows[1]['values']['id'] = '9'
        self.assertEqual(compile_write(), {})
        unknown['bounded_tables'] = ['user_account']
        with self.assertRaises(ValueError):
            compile_write()

    def test_membership_preserves_both_verified_axes(self):
        meta = dict(user_account={}, project={},
                    project_membership=dict(parents={'user_id':'user_account', 'project_id':'project'}))
        rows = [dict(table='user_account', values=dict(id='1')), dict(table='project', values=dict(id='2')),
                dict(table='project_membership', values=dict(id='3', user_id='1', project_id='2'))]
        state = dict(key='project_membership', mode='modify', impact='account')
        analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[], scene=dict(shared_states=[state]),
                        access=dict(reads=[], writes=['project_membership'], unknown=[]))
        locks, _ = compile_resources(analysis, [], dict(writes=rows), meta, platform='4gaboards')
        self.assertEqual(locks['scopes']['exclusive']['project_membership'],
                         ['project:2/project_membership:3', 'user_account:1'])

    def test_modes_preserve_auxiliary_rows_and_container_stability(self):
        meta = dict(board={}, list=dict(parents={'board_id': 'board'}))
        rows = [dict(table='board', values=dict(id='2'))]
        rows.extend(dict(table='list', values=dict(id=i, board_id='2')) for i in ('1', '99'))
        target = dict(kind='list', key='t', scope='ROW', binding=False, row_id='1', mode='WRITE')
        states = [dict(key='list', impact='self', mode='modify'),
                  dict(key='list', impact='container', container='board', mode='stable')]
        analysis = dict(resource_intent=[target], scene=dict(shared_states=states), access=dict(reads=['list']))
        locks, _ = compile_resources(analysis, [target], dict(writes=rows, cleanup_tables=['list']), meta)
        scopes = locks['scopes']
        for mode in ('setup', 'cleanup', 'read'):
            self.assertEqual(scopes[mode]['list'], ['board:2/list:1', 'board:2/list:99'])
        for mode in ('write', 'exclusive'):
            self.assertEqual(scopes[mode]['list'], ['board:2/list:1'])
        self.assertEqual(scopes['stable']['list'], ['board:2'])
        self.assertEqual(module_resources(dependency_modules(locks)), locks)

    def test_shared_sql_append_and_edit_do_not_reserve_sibling_setup(self):
        rows = [dict(table='project', values=dict(id='1')),
                dict(table='board', values=dict(id='2', project_id='1'))]
        meta = dict(project={}, board=dict(parents={'project_id': 'project'}))
        docs = []
        for mode in ('append', 'modify'):
            refs = dict(p=dict(table='project', id='1'))
            targets = []
            state = dict(key='board', mode=mode, impact='self')
            if mode == 'append':
                state.update(impact='container', container='project')
            else:
                refs['b'] = dict(table='board', id='2')
                targets.append(dict(kind='board', key='b', binding=False, scope='ROW', mode='WRITE', row_id='2'))
            scene = dict(base_scene='project', shared_states=[state])
            analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=targets, scene=scene,
                            access=dict(reads=['board', 'project'], writes=['board'], unknown=[]))
            locks, _ = compile_resources(analysis, targets, dict(writes=rows, cleanup_tables=['board']), meta, refs=refs)
            docs.append(dict(document_id=mode, status='PLANNED', resources=locks, analysis=analysis,
                             sql_plan=dict(group_id='g'), target_conditions=targets))
        plan = dict(groups=[dict(members=['append','modify'], base_scene='project')])
        check_sharing(plan, docs)
        self.assertEqual(len(plan['groups']), 1, plan.get('sharing_warning'))
        self.assertFalse(conflict_reasons(*(member_claims(d['resources']) for d in docs)))

    def test_append_compatibility_before_and_after_binding(self):
        def doc(mode, key='board', container='project', project='1'):
            state = dict(key=key, mode=mode, reason='case', impact='container' if container else 'self')
            if container:
                state['container'] = container
            states = validate_shared_states([state], {'board': {}, 'project': {}})
            targets = [] if container else [dict(kind=key, scope='ROW', key='b', binding=False,
                                                 row_id='2', mode='WRITE')]
            access = dict(reads=['project'], writes=[] if mode == 'stable' else [key], unknown=[])
            scene = dict(base_scene='project', shared_states=states)
            analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=targets, scene=scene, access=access)
            rows = [dict(table='project', values=dict(id=project))]
            if targets:
                rows.append(dict(table='board', values=dict(id='2', project_id=project)))
            locks, _ = compile_resources(analysis, targets, dict(writes=rows), dict(
                project={}, board=dict(parents={'project_id': 'project'})))
            return dict(document_id=mode, target_conditions=targets, analysis=analysis, resources=locks)
        add = doc('append')
        a = member_claims(add['resources'])
        for other, blocked in [(doc('modify', container=None), False), (doc('append'), False),
                               (doc('stable'), True), (doc('modify'), True), (doc('destroy', 'project'), True)]:
            b = member_claims(other['resources'])
            self.assertEqual(bool(logical_conflict([add, other], 'project')), blocked)
            self.assertEqual(bool(conflict_reasons(a, b)), blocked)
            self.assertEqual(bool(conflict_reasons(b, a)), blocked)
            self.assertEqual(bool(conflict_reasons(module_resources(dependency_modules(a)), b)), blocked)
        self.assertFalse(conflict_reasons(a, doc('destroy', 'project', project='3')['resources']))

    def test_project_and_board(self):
        a = resources('1', '10', 'board', 'board')
        b = resources('1', '11')
        self.assertFalse(conflict_reasons(member_claims(a), member_claims(b)))
        self.assertTrue(conflict_reasons(resources('1', '10', 'board', 'project'), b))
        delete = resources('1', '10', 'project', 'project')
        self.assertIn('project:1', str(conflict_reasons(delete, b)))
        self.assertFalse(conflict_reasons(delete, resources('2', '20')))
        self.assertEqual(module_resources(dependency_modules(a)), a)

    def test_append_conflicts_only_with_stability_of_the_same_collection(self):
        catalog = {'folder': {}, 'item': {}, 'space': {}, 'note': {}}
        add = dict(key='item', mode='append', impact='container', container='folder', reason='新增')
        stable = dict(add, mode='stable', reason='负向用例要求指定条目未被创建')
        for states in ([add, stable], [stable, add]):
            with self.assertRaisesRegex(ValueError, '未被创建.*移除 stable.*modify'):
                validate_shared_states(states, catalog)
        for other in (dict(stable, container='space'), dict(stable, key='note'),
                      dict(key='item', mode='stable', impact='self', reason='原条目未改变')):
            self.assertEqual(validate_shared_states([add, other], catalog), [add, other])
        write = dict(add, mode='modify', reason='新增后总数加一')
        self.assertEqual(validate_shared_states([write], catalog), [write])

    def test_scoped_state_contract(self):
        state = dict(key='board', mode='modify', impact='container', container='project', reason='sort')
        catalog = {'project': {}, 'board': {}}
        self.assertEqual(validate_shared_states([state], catalog), [state])
        for invalid in (dict(state, container='absent'), dict(state, impact='self'),
                        dict(key='board', mode='modify', reason='missing')):
            with self.assertRaises(ValueError):
                validate_shared_states([invalid], catalog)

    def test_cross_table_overlap_is_directional_and_symmetric(self):
        def lock(tag, path, mode='protected'):
            field = {'protected': 'exclusive', 'observed': 'read', 'stable': 'stable'}[mode]
            return dict(tag_resources(**{mode: [tag]}), scopes={field: {tag: [path]}})
        leaf = lock('card', 'project:1/board:2/list:3/card:4')
        for other, blocked in [(lock('project', 'project:1'), True),
                               (lock('project', 'project:11'), False),
                               (lock('board', 'project:1/board:2', 'observed'), False),
                               (lock('board', 'project:1/board:2', 'stable'), True),
                               (lock('card', 'project:1/board:2/list:3/card:5'), False)]:
            self.assertEqual(bool(conflict_reasons(leaf, other)), blocked)
            self.assertEqual(conflict_reasons(leaf, other), conflict_reasons(other, leaf))

    def test_group_uses_member_refs_and_unresolved_parent_falls_back(self):
        rows = [dict(table='project', values=dict(id='1')),
                dict(table='board', values=dict(id='10', project_id='1')),
                dict(table='board', values=dict(id='11', project_id='1'))]
        refs = dict(p=dict(table='project', id='1'), b=dict(table='board', id='10'))
        analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[],
                        access=dict(reads=['board'], writes=[], unknown=[]))
        def compile_member():
            return compile_resources(analysis, [], dict(writes=rows), dict(
                project={}, board=dict(parents={'project_id': 'project'})),
                platform='4gaboards', refs=refs)[0]
        scopes = compile_member()['scopes']
        self.assertEqual(scopes['setup']['board'], ['project:1/board:10', 'project:1/board:11'])
        self.assertEqual(scopes['read']['board'], ['project:1/board:10'])
        rows[1]['values']['project_id'] = '2'
        self.assertNotIn('board', compile_member().get('scopes', {}).get('setup', {}))

    def test_sibling_sql_foreign_keys_do_not_leak_into_member_reads(self):
        rows = [
            dict(table='user_account', values=dict(id='1')),
            dict(table='user_account', values=dict(id='2')),
            dict(table='project', values=dict(id='10', created_by_id='1')),
            dict(table='board', values=dict(id='20', project_id='10', created_by_id='2')),
            dict(table='label', values=dict(id='30', board_id='20')),
            dict(table='card_label', values=dict(id='40', label_id='30')),
        ]
        metadata = dict(
            user_account={},
            project=dict(parents={'created_by_id': 'user_account'}),
            board=dict(parents={'project_id': 'project', 'created_by_id': 'user_account'}),
            label=dict(parents={'board_id': 'board'}),
            card_label=dict(parents={'label_id': 'label'}),
        )
        refs_a = {'account_a': dict(table='user_account', id='1'), 'shared_project': dict(table='project', id='10')}
        refs_b = {'account_b': dict(table='user_account', id='2'), 'shared_project': dict(table='project', id='10'),
                  'board_20': dict(table='board', id='20'), 'label_30': dict(table='label', id='30'),
                  'card_label_40': dict(table='card_label', id='40')}
        analysis_a = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[],
                          scene=dict(base_scene='project', can_share_base=True, login_tables=['user_account'],
                                     shared_states=[]),
                          access=dict(reads=['project'], writes=[], unknown=[]))
        analysis_b = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[],
                          scene=dict(base_scene='project', can_share_base=True, login_tables=['user_account'],
                                     shared_states=[dict(key='card', mode='modify', impact='container', container='board'),
                                                    dict(key='user_prefs', mode='modify', impact='account')]),
                          access=dict(reads=['project', 'board', 'label'], writes=[], unknown=[]))
        footprint = dict(writes=rows, cleanup_tables=list(metadata))
        res_a, _ = compile_resources(analysis_a, [], footprint, metadata, platform='4gaboards', refs=refs_a)
        res_b, _ = compile_resources(analysis_b, [], footprint, metadata, platform='4gaboards', refs=refs_b)
        self.assertNotIn('label', res_a['observed_tags'])
        self.assertEqual(res_a['scopes']['read']['user_account'], ['user_account:1'])
        self.assertEqual(res_a['scopes']['setup']['label'], ['project:10/board:20/label:30'])
        docs = [dict(document_id='a', status='PLANNED', analysis=analysis_a, target_conditions=[],
                     sql_plan=dict(group_id='g'), resources=res_a),
                dict(document_id='b', status='PLANNED', analysis=analysis_b, target_conditions=[],
                     sql_plan=dict(group_id='g'), resources=res_b)]
        review = {'groups': [dict(base_scene='project', members=['a', 'b'])]}
        self.assertEqual(check_sharing(review, docs), set())

    def test_destroy_cascade_scopes_writes_and_blocks_global_pre_sql(self):
        rows = [dict(table='project', values=dict(id='1')),
                dict(table='board', values=dict(id='10', project_id='1'))]
        metadata = dict(
            project={},
            board=dict(parents={'project_id': 'project'}),
            card=dict(parents={'board_id': 'board'}),
            attachment=dict(parents={'card_id': 'card'}),
            audit_log={},
        )
        analysis = dict(scope_phase='SQL_AGENT_FINAL', resource_intent=[],
                        scene=dict(shared_states=[dict(key='board', mode='destroy', impact='container', container='board')]),
                        access=dict(reads=['board'], writes=['board', 'card', 'attachment', 'audit_log'], unknown=[]))
        scopes = compile_resources(analysis, [], dict(writes=rows), metadata)[0]['scopes']
        self.assertEqual(scopes['write']['card'], ['project:1/board:10'])
        self.assertEqual(scopes['write']['attachment'], ['project:1/board:10'])
        self.assertNotIn('audit_log', scopes['write'])

        catalog = {
            'project': {'foreign_keys': []},
            'board': {'foreign_keys': [{'on_delete': 'CASCADE', 'table': 'project', 'columns': ['project_id'], 'keys': ['id']}]},
            'card': {'foreign_keys': [{'on_delete': 'CASCADE', 'table': 'board', 'columns': ['board_id'], 'keys': ['id']}]},
            'attachment': {'foreign_keys': [{'on_delete': 'CASCADE', 'table': 'card', 'columns': ['card_id'], 'keys': ['id']}]},
        }
        deleter = dict(document_id='del', target_conditions=[], analysis=dict(
            scene=dict(base_scene='project', can_share_base=True, login_tables=[],
                       shared_states=[dict(key='board', mode='destroy', impact='container', container='board')])))
        global_card = dict(document_id='glb', target_conditions=[], analysis=dict(
            scene=dict(base_scene='project > board', can_share_base=True, login_tables=[],
                       shared_states=[dict(key='card', mode='modify', impact='global')])))
        local_card = dict(document_id='loc', target_conditions=[], analysis=dict(
            scene=dict(base_scene='project > board', can_share_base=True, login_tables=[],
                       shared_states=[dict(key='card', mode='append', impact='container', container='board')])))
        self.assertIn('card：业务模块独占', logical_conflict([deleter, global_card], 'project', catalog=catalog))
        self.assertIsNone(logical_conflict([deleter, local_card], 'project', catalog=catalog))

        catalog['card']['foreign_keys'][0]['on_delete'] = 'NO ACTION'
        self.assertIn('card', logical_conflict([deleter, global_card], 'project', catalog=catalog))
        deleter['platform'] = '4gaboards'
        state = deleter['analysis']['scene']['shared_states'][0]
        for parent, column in [('attachment', 'cover_attachment_id'), ('user_account', 'created_by_id')]:
            state.update(key=parent, container=parent)
            catalog[parent] = {}
            catalog['card']['foreign_keys'] = [dict(table=parent, columns=[column])]
            self.assertIsNone(logical_conflict([deleter, global_card], 'project', catalog=catalog))

    def test_nested_append_and_bounded_self(self):
        rows = [dict(table='project', values=dict(id='1'))]
        target = dict(kind='project', key='p', binding=False, scope='ROW', mode='WRITE', row_id='1')
        states = [dict(key='item', mode='append', impact='container', container='folder'),
                  dict(key='folder', mode='append', impact='container', container='project'),
                  dict(key='project', mode='modify', impact='self')]
        tables = ['project', 'item']
        risk = dict(description='side effect', reason='verified', impact='WRITE', tables=tables, bounded_tables=tables)
        analysis = dict(resource_intent=[target], scene=dict(shared_states=states),
                        access=dict(reads=['item'], writes=[], unknown=[risk]))

        def scopes():
            return compile_resources(analysis, [target], dict(writes=rows),
                                     dict(project={}, folder={}, item={}))[0]['scopes']

        result = scopes()
        self.assertEqual(result['append']['item'], ['project:1'])
        self.assertEqual(result['read']['item'], ['project:1'])
        self.assertEqual(result['write']['project'], ['project:1'])
        risk['bounded_tables'] = ['project']
        self.assertNotIn('item', scopes().get('append', {}))
        risk['bounded_tables'] = tables
        states[1]['container'] = 'item'
        self.assertNotIn('append', scopes())

    def test_unique_collision_overrides_scope(self):
        docs = []
        for identity in ('1', '2'):
            row = dict(table='project', values=dict(id=identity, name="'shared'"))
            plan = dict(scope_metadata=dict(project=dict(unique=[['name']])), sql_footprint=dict(writes=[row]))
            docs.append(dict(document_id=identity, sql_plan=plan, target_conditions=[],
                             resources=resources(identity, '1' + identity)))
        protect_collisions(docs)
        self.assertTrue(conflict_reasons(*[doc['resources'] for doc in docs]))

    def test_verified_paths_follow_ownership_not_audit(self):
        meta = dict(project=dict(parents={'created_by_id': 'user_account'}),
                    board=dict(parents={'project_id': 'project'}), list=dict(parents={'board_id': 'board'}),
                    card=dict(parents={'list_id': 'list', 'board_id': 'board'}), user_account={}, user_prefs={})
        rows = [dict(table=t, values=dict(id=i, **v)) for t, i, v in [
            ('user_account', '9', {}), ('user_prefs', '9', {}), ('project', '1', dict(created_by_id='9')),
            ('board', '2', dict(project_id='1')), ('list', '3', dict(board_id='2')),
            ('card', '4', dict(list_id='3', board_id='2'))]]
        target = dict(kind='card', scope='ROW', row_id='4', binding=False, mode='WRITE', key='c')
        states = [dict(key='card', mode='modify', impact='self'),
                  dict(key='user_prefs', mode='modify', impact='account')]
        analysis = dict(resource_intent=[target], scene=dict(shared_states=states))
        def compile_doc():
            return compile_resources(analysis, [target], dict(writes=rows), meta, platform='4gaboards')[0]
        scopes = compile_doc()['scopes']['exclusive']
        self.assertEqual(scopes['card'], ['project:1/board:2/list:3/card:4'])
        self.assertEqual(scopes['user_prefs'], ['user_account:9'])
        rows[-1]['values']['board_id'] = '8'
        self.assertNotIn('card', compile_doc().get('scopes', {}).get('exclusive', {}))

    def test_group_siblings_use_real_private_leaf_ids(self):
        rows = [dict(table='project', values=dict(id='1')),
                dict(table='board', values=dict(id='2', project_id='1'))]
        rows.extend(dict(table='list', values=dict(id=i, board_id='2')) for i in ('3', '4'))
        meta = dict(project={}, board=dict(parents={'project_id': 'project'}), list=dict(parents={'board_id': 'board'}))
        docs = []
        for i in ('3', '4'):
            target = dict(kind='list', scope='ROW', row_id=i, binding=False, mode='WRITE', key='target')
            states = [dict(key='list', mode='modify', impact='self')]
            analysis = dict(resource_intent=[target], scene=dict(shared_states=states))
            refs = dict(p=dict(table='project', id='1'), b=dict(table='board', id='2'), t=dict(table='list', id=i))
            locks, _ = compile_resources(analysis, [target], dict(writes=rows), meta, refs=refs)
            docs.append(dict(document_id=i, status='PLANNED', resources=locks, analysis=analysis,
                             sql_plan=dict(group_id='g'), target_conditions=[target]))
        plan = dict(groups=[dict(members=['3', '4'], base_scene='project > board')])
        check_sharing(plan, docs)
        self.assertEqual(len(plan['groups']), 1)
        self.assertFalse(conflict_reasons(*(member_claims(doc['resources']) for doc in docs)))

    def test_same_instance_writes_and_account_isolation(self):
        def write(path):
            return dict(tag_resources(runtime=['user_prefs']), scopes={'write': {'user_prefs': [path]}})
        a = write('user_account:1')
        self.assertTrue(conflict_reasons(a, a))
        self.assertFalse(conflict_reasons(a, write('user_account:2')))

    def test_wildcard_and_release(self):
        a = resources('1', '10', 'board', 'board')
        index = ResourceOccupancy()
        index.add(a)
        self.assertFalse(index.conflicts(resources('2', '20')))
        self.assertTrue(index.conflicts(resources('2', '20', 'board')))
        self.assertTrue(index.conflicts(resources('2', '20', unknown=True)))
        index.remove(a)
        self.assertFalse(index.by_tag)
        self.assertFalse(index.by_root)
