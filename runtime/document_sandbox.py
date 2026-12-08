"""One document lease, with fresh mutable fixtures for each case."""
import json
from uuid import UUID

from contracts.data_plan import sql_literal
from exceptions import IntegrationNotConfigured
from runtime.case_identity import CaseIdentity


class DocumentSandbox:
    def __init__(self, environment, context):
        self.environment, self.context = environment, context
        self.previous_worker = environment.ensure().get('worker')
        self.previous_app = environment.ensure()['app']
        self.previous_account = environment.case_account
        self.target = None
        self.case = None

    def open(self):
        env, context = self.environment, self.context
        if env.query("SELECT (data_control.triggers_ready() "
                     "AND to_regprocedure('data_control.case_data_policy_version()') IS NOT NULL "
                     "AND data_control.case_data_policy_version()=4 AND to_regprocedure('data_control.quarantine_run(uuid,text)') IS NOT NULL)::text;") != 'true':
            raise IntegrationNotConfigured('用例数据保护尚未安装：请在无活跃运行时更新执行 tools/data_control.sql')
        env.resources.acquire(context)

    def open_case(self, context):
        if self.case is not None:
            raise RuntimeError('上一条用例的沙箱尚未收尾')
        self.case = context
        env = self.environment
        env.resources.acquire(context)
        user_id = str((UUID(context.run_id).int & ((1 << 63) - 1)) or 1)
        username = 'e2ec' + UUID(context.run_id).hex[:10]
        account = CaseIdentity._password()
        marker = sql_literal('E2E sandbox ' + context.run_id)
        # All inserts execute atomically under the document's owner identity.
        env.resources.execute_setup(f"""
DO $sandbox$
DECLARE p bigint; b bigint; l bigint; collapsed boolean; i integer;
BEGIN
    IF data_control.case_data_policy_version() IS DISTINCT FROM 4 THEN
        RAISE EXCEPTION 'DATA_CONTROL_CASE_POLICY_REQUIRED: update tools/data_control.sql';
    END IF;
    INSERT INTO public.user_account (id,username,email,name,password,is_admin,last_login,created_by_id)
        VALUES ({user_id},{sql_literal(username)},{sql_literal('actor-' + context.run_id + '@e2e.invalid')},
            {marker},{sql_literal(account['hash'])},false,now(),{user_id});
    INSERT INTO public.user_prefs (id,subscribe_to_own_cards) VALUES ({user_id},false);
    INSERT INTO public.project (name,created_by_id,created_at)
        VALUES ({marker},{user_id},now()) RETURNING id INTO p;
    INSERT INTO public.project_manager (project_id,user_id,created_by_id,created_at)
        VALUES (p,{user_id},{user_id},now());
    INSERT INTO public.board (project_id,position,name,created_by_id,created_at)
        VALUES (p,65535,{marker},{user_id},now()) RETURNING id INTO b;
    INSERT INTO public.board_membership (board_id,user_id,role,created_by_id,created_at)
        VALUES (b,{user_id},'editor',{user_id},now());
    FOREACH collapsed IN ARRAY ARRAY[false,true] LOOP
        INSERT INTO public.list (board_id,position,name,is_collapsed,created_by_id,created_at)
            VALUES (b,CASE WHEN collapsed THEN 131070 ELSE 65535 END,
                CASE WHEN collapsed THEN 'E2E Collapsed ' ELSE 'E2E Expanded ' END || {marker},
                collapsed,{user_id},now()) RETURNING id INTO l;
        FOR i IN 1..2 LOOP
            INSERT INTO public.card (board_id,list_id,position,name,created_by_id,created_at)
                VALUES (b,l,i*65535,'E2E fixture ' || i || ' ' || {marker},{user_id},now());
        END LOOP;
    END LOOP;
END $sandbox$;
""", context)
        target = json.loads(env.query(
            "SELECT json_build_object('user_id',p.created_by_id::text,'project_id',p.id::text,"
            "'board_id',b.id::text,'list_id',l.id::text,'list_name',l.name) "
            "FROM public.project p JOIN public.board b ON b.project_id=p.id "
            "JOIN public.list l ON l.board_id=b.id JOIN data_control.resources r "
            "ON r.table_name='project' AND r.row_id=p.id "
            f"WHERE r.run_id='{UUID(context.lease_id or context.run_id)}'::uuid "
            f"AND r.creator_run_id='{UUID(context.run_id)}'::uuid "
            f"AND NOT r.retired AND p.name={marker} ORDER BY l.position,l.id LIMIT 1;"))
        if not isinstance(target, dict) or not all(
                isinstance(target.get(key), str) and target[key].isascii() and target[key].isdecimal()
                for key in ('user_id', 'project_id', 'board_id', 'list_id')) or target['user_id'] != user_id:
            raise RuntimeError('SANDBOX_TARGET_NOT_VERIFIED')
        self.target = target
        env.case_account = {'user_id': user_id, 'password': account['password']}
        env.state['app'] = {**self.previous_app, 'username': username, 'password': account['password']}
        env.state['worker'] = {**target, 'sandbox': True}
        return target

    def finish_case(self):
        if self.case is None:
            return
        self.environment.resources.release(self.case)
        self._restore_worker()
        self.case, self.target = None, None

    def quarantine(self, reason, *, worker_stopped=True):
        try:
            return self.environment.resources.quarantine(self.context, reason, worker_stopped=worker_stopped)
        finally:
            self._restore_worker()
            self.case, self.target = None, None

    def _restore_worker(self):
        self.environment.state['app'] = self.previous_app
        self.environment.case_account = self.previous_account
        if self.previous_worker is None:
            self.environment.state.pop('worker', None)
        else:
            self.environment.state['worker'] = self.previous_worker

    def close(self):
        env = self.environment
        try:
            self.finish_case()
            if env.resources.lease_run == self.context.run_id:
                env.resources.release(self.context)
        finally:
            self._restore_worker()
