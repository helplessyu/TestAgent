"""INSERT plans on the original database; Data Control owns tracking and cleanup."""
import copy
import json
from functools import partial
from exceptions import DataPlanRejected, IntegrationError, PlanningOutputError, setup_result_uncertain
from tools.sql_policy import data_control_teardown_sql, validate_data_plan
from runtime.state_store import write_json
from runtime.debug_trace import debug_event


class DirectDataAgent:
    preparation_only = False

    def __init__(self, environment, generator):
        self.environment = environment
        self.generator = generator
        self.plans = {}

    def prepare(self, request, context, *, board_id=None, list_id=None):
        resource_plan = context.resource_plan
        write_scopes = resource_plan['writes'] if resource_plan is not None else None
        if write_scopes == []:
            raise DataPlanRejected('此用例的资源清单没有声明造数写入范围。')
        if resource_plan is not None:
            request += ('\n【本用例已占用的数据库范围】' + json.dumps(resource_plan, ensure_ascii=False)
                        + '\nwhere 为空表示整表，其余字段须同时匹配。新增行必须落在 writes 声明内。')
        print('阶段：数据 Agent 探查目标库并生成 SQL 配对。', flush=True)
        env = self.environment
        row_validator = partial(env.validate_worker_row, context=context)
        env.resources.acquire(context)
        board_target = None
        scope_args = {'resource_plan': resource_plan} if resource_plan is not None else {}
        if board_id is not None:
            target_args = {'list_id': list_id} if list_id is not None else {}
            board_target = env.boards.list_context(board_id, **scope_args, **target_args)
            if board_target:
                request += ('\n【当前页面定位提示】' + json.dumps(board_target, ensure_ascii=False)
                            + '\n按原文需要创建或引用本用例的其他看板和列表，不限制在此列表内。')
        request += ("\n【通用目标执行约束】按当前用例需求新增最少数据，不固定数量或业务表。"
                    "仅使用目标库已有 public 表和明确列清单的 INSERT，默认使用 VALUES (...)。"
                    "当原用例需要大量同类记录且 50 <= N <= 2000 时，可以使用 "
                    "INSERT INTO public.table (columns) SELECT expressions FROM generate_series(1,N) AS g(i)。"
                    "数量按用例要求满足条件即可，例如至少1000张可准备1000或1001张；2000是允许上限，不是默认造数目标。"
                    "序列仅支持原有常量、i、i::bigint、i::text、base+i、i*step、base+i*step、'前缀'||i（或i::text，可再拼字符串后缀）。"
                    "base/step为整数常量；裸i按int4，i::bigint按int8，常量按大小提升类型，每步乘加及最终结果不得溢出。"
                    "外键、隐式关联及写入范围限定列必须使用固定常量；user_account/user_prefs/attachment禁用序列。"
                    "序列行不能作为同一候选后续INSERT的新建父记录依据，父记录用VALUES；优先省略id使用表默认值，显式序列id须均为正且不重复。"
                    "整份setupSql累计最多5000行，含VALUES和所有序列。"
                    "禁止UPDATE、DDL、CTE、其他INSERT SELECT、事务控制、子查询、业务表SELECT、JOIN、WHERE、UNION和未开放函数/表达式。"
                    "VALUES 支持字符串/数字/布尔/NULL/DEFAULT/current_timestamp/current_date、now()、gen_random_uuid()，"
                    "以及 text/uuid/json/jsonb/timestamp/timestamptz/date/integer/bigint/numeric/boolean 等内置类型转换。"
                    "本用例需要的业务数据及关联数据全部新建，只能引用本用例已创建的数据。"
                    "生成 SQL 前自行用 db table 查询目标表和所需关联表，识别必填外键以及原文需要的业务关联。"
                    "缺少父记录时先为它准备必要前置，把父记录和子记录放入同一份 SQL 候选，先父后子并统一新 ID；"
                    "不要等插入失败再发现依赖，也不要为未使用的可空字段额外造数；不得用旧数据满足外键。"
                    "仅新建本用例专属业务记录，禁止写入全站单例或系统级配置表；若任务没有可合法新建的用例级业务行，或无法在此规则下准备，直接返回 FAIL 说明原因。expectedSetupRows 是全部INSERT实际新增行数（序列计N），须为1至5000的整数。"
                    "dataSummary 说明准备了什么；testData 提供浏览器可识别的名称、计数、业务身份，不能包含凭据。")
        request += ('\n【统一归属与清理】后台和页面新增记录由数据库触发器在同一事务中登记主键，'
                    '业务字段保持合法值，无需为归属写入 UUID；不得生成 DELETE 清理语句。'
                    '新增 attachment 时，dirname 仅允许字母、数字、下划线或连字符（如 gen_random_uuid()::text 或无空格目录名），不得包含空格或路径符号。'
                    'teardownSql 完整使用宿主提供的调用：' + data_control_teardown_sql(context.run_id))
        request += ('\n【临时账号】默认可用账号属于本用例，可按原文修改或删除；多操作人也只能使用本用例账号。'
                    '\n新增 user_account 使用唯一用户名/邮箱和 password=NULL；用于登录的 username 必须为 3–16 字符，使用简短唯一值，不拼接完整 UUID（数据库列为 text，不代表应用层没有长度限制）；同时准备 user_prefs、所需权限及成员关系，created_by_id 用当前执行账号。'
                    '\n密码由宿主凭据工具按明确 user_id 初始化；填写密码与建立浏览器登录态相互独立，不得猜哈希、返回凭据或覆盖未知密码；ID 冲突或前置不足返回 FAIL。')
        planner = self.generator
        planner_kwargs = {'board_target': board_target} if board_target else {}
        tables = []
        attempts = 2
        for attempt in range(1, attempts + 1):
            stage, plan, preflight = 'format_error', None, None
            status, reason = 'VALIDATED', ''
            try:
                prepared = planner.prepare(request, context, **planner_kwargs)
                plan = planner.describe(prepared)
                if plan.get('status') == 'FAIL':
                    status, reason = 'FAIL', plan['reason']
                else:
                    stage = 'policy_error'
                    tables = plan.get('inspectedTables', [])
                    if not tables:
                        raise ValueError('造数目标表需要用 db table 核实真实结构')
                    validate_data_plan(plan, context.run_id, set(tables),
                                       write_scopes=write_scopes, row_validator=row_validator)
                    stage = 'db_dry_run_error'
                    preflight = env.resources.dry_run_setup(plan['setupSql'], context)
                    if not preflight['ok']:
                        raise ValueError(json.dumps(preflight, ensure_ascii=False))
                    if preflight['registered_rows'] != plan['expectedSetupRows']:
                        raise ValueError('预检登记新增行数 %s 与 expectedSetupRows %s 不符'
                                         % (preflight['registered_rows'], plan['expectedSetupRows']))
            except PlanningOutputError as error:
                status, reason = 'REJECTED', error.reason
            except ValueError as error:
                if stage == 'format_error':
                    raise
                status, reason = 'REJECTED', str(error)
            except IntegrationError as error:
                write_json({'attempt': attempt, 'status': 'ERROR', 'error_stage': stage,
                            'reason': error.code, 'repaired': False},
                           context.evidence_dir / ('data-candidate-%d.json' % attempt))
                raise
            record = {'attempt': attempt, 'status': status, 'error_stage': stage if status == 'REJECTED' else None,
                      'reason': reason, 'plan': plan, 'preflight': preflight,
                      'repaired': status == 'VALIDATED' and attempt > 1}
            write_json(record, context.evidence_dir / ('data-candidate-%d.json' % attempt))
            if status == 'REJECTED':
                debug_event('data.policy', '候选未通过规划或事务预检', record,
                            status='FAIL', source='tools/direct_data.py · DirectDataAgent.prepare')  # DEBUG_TRACE
                if attempt == attempts:
                    raise DataPlanRejected('数据 Agent 未能通过规划校验与事务预检：' + reason) from None
                print('阶段：数据 Agent 根据校验反馈自主修订候选。', flush=True)
                feedback = {'error_stage': stage, 'reason': reason}
                if plan is not None:
                    feedback['previous_candidate'] = {key: plan.get(key) for key in
                                                      ('setupSql', 'teardownSql', 'expectedSetupRows')}
                request += ('\n【上一候选的校验反馈】' + json.dumps(feedback, ensure_ascii=False)
                            + '\n请自主修订，保持原用例、权限和归属边界。不要执行 SQL。')
                continue
            plan = copy.deepcopy(plan)
            plan['planning'] = {'attempts': attempt, 'repaired': record['repaired'], 'status': status}
            if status == 'VALIDATED':
                plan['preflight'] = preflight
                debug_event('data.policy', '候选通过校验与回滚预检，尚未正式执行', record,
                            status='PASS', source='tools/direct_data.py · DirectDataAgent.prepare')  # DEBUG_TRACE
            break
        self.plans[prepared.reference] = {"plan": plan, "tables": tables,
                                          "setup_started": False, "context": context,
                                          "write_scopes": write_scopes,
                                          "frozen": {key: copy.deepcopy(plan.get(key)) for key in
                                                     ("setupSql", "teardownSql", "expectedSetupRows")}}
        plan["execution"] = {"data_source_id": env.connect().config.data_source_id,
                              "environment_id": env.state["id"]}
        self._save(prepared)
        return prepared

    def describe(self, prepared):
        return copy.deepcopy(self.plans[prepared.reference]["plan"])

    def _save(self, prepared):
        item = self.plans[prepared.reference]
        write_json(item["plan"], item["context"].evidence_dir / "lifecycle.json")
        write_json({"run_id": item["context"].run_id, "case_id": item["context"].case_id,
              "source_hash": getattr(item["context"], "source_hash", None),
              "environment_id": item["plan"]["execution"]["environment_id"],
              "data_source_id": item["plan"]["execution"]["data_source_id"],
              "setup_started": item["setup_started"], "frozen": item["frozen"],
              "tables": item["tables"]},
             item["context"].evidence_dir / "sql-resources.json")

    def setup(self, prepared, context):
        env, item = self.environment, self.plans[prepared.reference]
        plan = item["plan"]
        try:
            worker = env.ensure().get('worker')
            row_validator = partial(env.validate_worker_row, context=context)
            if item['setup_started']:
                raise ValueError('本方案已开始执行，不能重复造数')
            if any(plan.get(key) != value for key, value in item["frozen"].items()):
                raise IntegrationError("数据创建", "FROZEN_SQL_CHANGED")
            checked = validate_data_plan(plan, context.run_id, set(item['tables']),
                                         write_scopes=item['write_scopes'], row_validator=row_validator)
            if checked.get('target_users'):
                plan['target_users'] = checked['target_users']
            plan["validation_status"] = "LOCAL_CHECKS_PASSED"
            before = env.stats(context.run_id, lease_id=context.lease_id)
            if before['ownedRows'] and not (isinstance(worker, dict) and worker.get('sandbox') is True):
                raise ValueError("已有本轮标识的数据，未重复创建")
            plan['execution']['before_setup'] = before
        except Exception as error:
            plan["validation_error"] = type(error).__name__
            self._save(prepared)
            raise
        item["setup_started"] = True
        plan["execution"]["setup_status"] = "STARTED"
        self._save(prepared)
        print("阶段：Chat2DB 按当前场景正式创建测试数据。", flush=True)
        try:
            plan['execution']['setup'] = env.resources.execute_setup(item['frozen']['setupSql'], context)
            after = env.stats(context.run_id, lease_id=context.lease_id)
            plan["execution"]["after_setup"] = {**after, 'total_owned_rows': after['ownedRows'],
                                                'ownedRows': after['ownedRows'] - before['ownedRows']}
            if plan["execution"]["after_setup"]["ownedRows"] != plan["expectedSetupRows"]:
                raise IntegrationError("数据创建", "ROW_COUNT_MISMATCH")
        except Exception as error:
            plan['execution']['setup_status'] = 'UNCERTAIN' if setup_result_uncertain(error) else 'FAIL'
            plan['execution']['setup_error'] = error.code if isinstance(error, IntegrationError) else type(error).__name__
            self._save(prepared)
            raise
        plan["execution"]["setup_status"] = "PASS"
        self._save(prepared)
        debug_event('data.setup', '造数执行及独立行数检查完成',
                    {'expected_rows': plan['expectedSetupRows'], 'execution': plan['execution']},
                    status='PASS', source='tools/direct_data.py · DirectDataAgent.setup')  # DEBUG_TRACE

    def teardown(self, prepared, context):
        item, env = self.plans[prepared.reference], self.environment
        if not item["setup_started"]:
            return
        print("阶段：销毁本轮数据。", flush=True)
        try:
            result = env.resources.cleanup_data_control(context)
            if isinstance(result, dict) and result.get('status') == 'CLEAN':
                item['plan']['execution']['teardown'] = {**result, 'method': 'data_control'}
            else:
                raise RuntimeError('DATA_CONTROL_CLEANUP_NOT_VERIFIED')
        finally:
            self._save(prepared)

    def verify_cleanup(self, prepared, context):
        env, item = self.environment, self.plans[prepared.reference]
        execution = item["plan"]["execution"]
        execution["after_teardown"] = env.stats(context.run_id, lease_id=context.lease_id)
        execution["verification_scope"] = "registered_rows_only"
        clean = execution["after_teardown"]["ownedRows"] == 0
        execution["cleanup_status"] = "CLEAN" if clean else "DIRTY"
        self._save(prepared)
        debug_event('data.cleanup', 'Data Control 本用例登记数据残留检查完成', {'execution': execution},
                    status='PASS' if clean else 'FAIL', source='tools/direct_data.py · DirectDataAgent.verify_cleanup')  # DEBUG_TRACE
        return clean

    def test_data(self, prepared):
        item = self.plans[prepared.reference]
        plan = item['plan']
        data = {"created_row_count": plan["execution"]["after_setup"]["ownedRows"],
                "run_id": item["context"].run_id,
                "summary": plan.get("dataSummary", plan.get("reason", "")),
                "resources": plan.get("testData", {})}
        if plan.get('target_users'):
            data['target_users'] = plan['target_users']
        return data
