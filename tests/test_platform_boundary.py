from unittest import TestCase
from unittest.mock import Mock, patch

from tools.direct_environment import DirectEnvironment
from tools.sql_policy import validate_data_plan
from tests.support import cleanup_sql


class PlatformBoundaryTests(TestCase):
    def test_generic_environment_does_not_require_account_credentials(self):
        with patch('tools.direct_environment._settings', return_value={}):
            env = DirectEnvironment()
            state = env.ensure()
            self.assertEqual(state['platform'], 'generic')
            self.assertEqual(env.platform.name, 'generic')
            with self.assertRaisesRegex(Exception, '平台适配'):
                env.test_user_context()

    def test_generic_sql_does_not_interpret_account_table_names(self):
        plan = {'setupSql': 'INSERT INTO public.user_account (id,value) VALUES (1,2);',
                'teardownSql': cleanup_sql('user_account'), 'expectedSetupRows': 1}
        checked = validate_data_plan(plan, '11111111-1111-4111-8111-111111111111', {'user_account'})
        self.assertNotIn('target_users', checked)

    def test_generic_sql_can_batch_any_table_when_generic_checks_allow_it(self):
        plan = {'setupSql': 'INSERT INTO public.user_account (id) SELECT 100+i FROM generate_series(1,50) AS g(i);',
                'teardownSql': cleanup_sql('user_account'), 'expectedSetupRows': 50}
        checked = validate_data_plan(plan, '11111111-1111-4111-8111-111111111111', {'user_account'})
        self.assertEqual(checked['expected_rows'], 50)

    def test_platform_selection_is_explicit_and_unknown_values_are_rejected(self):
        with patch('tools.direct_environment._settings', return_value={'E2E_PLATFORM': '4gaboards',
                    'E2E_USERNAME': 'actor', 'E2E_PASSWORD': 'secret'}):
            self.assertEqual(DirectEnvironment().platform.name, '4gaboards')
        with patch('tools.direct_environment._settings', return_value={'E2E_PLATFORM': 'typo'}):
            with self.assertRaisesRegex(ValueError, 'E2E_PLATFORM'):
                DirectEnvironment().platform

    def test_generic_model_request_does_not_force_account_schema(self):
        from adapters import load_platform
        self.assertEqual(load_platform('generic').planning_rules(Mock()), '')
        self.assertIn('user_prefs', load_platform('4gaboards').planning_rules(Mock(ensure=lambda: {})))

    def test_platform_is_preserved_when_environment_is_freshened(self):
        env = DirectEnvironment(runtime_state={'mode': 'direct', 'platform': '4gaboards',
            'app': {'baseUrl': 'http://localhost', 'username': 'a', 'password': 'b'}})
        self.assertEqual(env.fresh().platform.name, '4gaboards')

    def test_generic_core_table_name_is_not_implicitly_reserved(self):
        from adapters import load_platform
        plan = {'setupSql': 'INSERT INTO public.core (id,value) VALUES (1,2);',
                'teardownSql': cleanup_sql('core'), 'expectedSetupRows': 1}
        run = '11111111-1111-4111-8111-111111111111'
        self.assertEqual(validate_data_plan(plan, run, {'core'})['tables'], ['core'])
        with self.assertRaisesRegex(ValueError, '系统表'):
            validate_data_plan(plan, run, {'core'}, platform=load_platform('4gaboards'))

    def test_installed_platform_mismatch_is_actionable(self):
        env = DirectEnvironment(runtime_state={'mode': 'direct', 'platform': 'generic',
                                               'app': {'baseUrl': 'http://localhost'}})
        env.query = Mock(side_effect=['true', '4gaboards'])
        with self.assertRaisesRegex(Exception, 'tools.install_data_control'):
            env.require_relation_policy()

    def test_frozen_plan_cannot_run_with_another_platform(self):
        from adapters import load_platform
        from runtime.resource_database import ResourceDatabase
        env = Mock()
        env.platform = load_platform('generic')
        env.query.return_value = 'true'
        with self.assertRaisesRegex(ValueError, 'E2E_PLATFORM'):
            ResourceDatabase(env).validate([{'platform': '4gaboards'}])
        env.validate_relations.assert_not_called()

    def test_application_id_function_is_trusted_only_by_selected_adapter(self):
        import json
        index = {'table': 'entity', 'columns': ['id'], 'defaults': {'id': True},
                 'id_default': 'next_id()', 'identity': False, 'supported': True}
        for platform, expected in [('generic', False), ('4gaboards', True)]:
            with self.subTest(platform=platform):
                env = DirectEnvironment()
                env.state = {'platform': platform}
                env.relation_snapshot = {}
                env.foreign_keys = Mock(return_value=[])
                env.query = Mock(side_effect=[json.dumps([index]), '[]'])
                self.assertEqual(env.scope_metadata({'entity'})['entity']['id_allocator'], expected)

    def test_builtin_browser_rejects_another_platforms_public_plan(self):
        from adapters import load_platform
        from runtime.leased_browser import build_leased_browser
        platform = load_platform('generic')
        platform.build_browser = Mock()
        env = Mock(platform=platform)
        with patch('runtime.leased_browser.DirectEnvironment', return_value=env):
            with self.assertRaisesRegex(Exception, 'E2E_PLATFORM'):
                build_leased_browser({}, {'platform': '4gaboards'}, None)
        platform.build_browser.assert_not_called()
