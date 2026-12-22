from tests.support import cleanup_sql
from unittest import TestCase
from unittest.mock import Mock
from tests import test_opencode_browser as native
from tools.sql_policy import validate_data_plan
from adapters import load_platform

RUN='11111111-1111-4111-8111-111111111111'

class CaseBoundaryTests(TestCase):
    setUp=native.NativeBrowserTests.setUp
    run_native=native.NativeBrowserTests.run_native
    run_on_page=native.NativeBrowserTests.run_on_page
    ready=native.NativeBrowserTests.ready
    check=native.NativeBrowserTests.check

    def test_owned_recipient_can_be_selected_after_ready(self):
        self.tools.set_session=Mock(return_value={'browser_started':True})
        def work():
            self.adapter._dispatch('browser_session',{'mode':'authenticated','user_id':'71'})
            self.check(1);self.check(2)
        self.assertEqual(self.run_native(work).status,'PASS')
        self.tools.set_session.assert_called_once()

    def test_another_owned_board_is_a_valid_page(self):
        self.adapter.environment.query=Mock(return_value='true')
        self.assertEqual(self.run_on_page('http://127.0.0.1:1337/boards/99').status,'PASS')

    def test_login_redirect_can_satisfy_original_expectations(self):
        self.assertEqual(self.run_on_page('http://127.0.0.1:1337/login').status,'PASS')

    def test_other_case_board_is_still_rejected(self):
        self.adapter.environment.query=Mock(return_value='false')
        self.assertEqual(self.run_on_page('http://127.0.0.1:1337/boards/99').status,'FAIL')

    def test_account_format_is_not_an_ownership_marker(self):
        plan={'setupSql':"INSERT INTO public.user_account (id,username,email) VALUES (71,'alice','alice@example.test');",
              'teardownSql':cleanup_sql('user_account'),'expectedSetupRows':1}
        check=Mock()
        result=validate_data_plan(plan,RUN,{'user_account'},row_validator=check,platform=load_platform('4gaboards'))
        self.assertEqual(result['target_users'][0]['username'],'alice')
        check.assert_called_once()

    def test_preferences_can_reference_an_owned_user_from_an_earlier_plan(self):
        plan={'setupSql':'INSERT INTO public.user_prefs (id) VALUES (71);',
              'teardownSql':cleanup_sql('user_prefs'),'expectedSetupRows':1}
        check=Mock()
        self.assertEqual(validate_data_plan(plan,RUN,{'user_prefs'},row_validator=check)['expected_rows'],1)
        check.assert_called_once()
