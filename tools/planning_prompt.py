"""Data-planning instructions and the evidence carried into an optional browser phase."""
import json


def planning_prompt(request, context, target, board_target, *, browser_enabled=False, evidence=(), missing=None):
    rules = ('使用项目 chat2db-cli 技能和给定目标，自主按需查询；无需启动运行时或先查版本。'
             'SQL 子集、依赖归属、清理和账号规则见 request。'
             '只准备执行前必须真实存在的前置目标数据和依赖；所有现场构造的临时值、无匹配或无效输入都留给测试 Agent，不能为它们预先插入记录而破坏负向条件。'
             '同一用例所需真实基座仍须准备；API 探查、身份、样本、关联和清理只接受本用例登记的资源，不能把负向页面的不存在放行规则用于这些工具。'
             '缺少应用格式依据时可自主调用 api-probe；创建样例不代表修改/删除格式。'
             '【规划期浏览器判断依据】先用 chat2db_cli 查真实表结构、约束与样本；'
             '只要数据库证据已足以写出合法 setupSql，不得为前端校验提示、页面跳转、'
             '界面样式或表单交互规则请求浏览器，这些留给正式测试阶段验证。'
             '仅当 SQL 所需的具体数量、枚举值或配置阈值在数据库证据中确实查不到，'
             '且必须观察真实页面或前端请求响应才能确定该值时，才符合浏览器升级准则。'
             '探查记录保留至用例清理，计入场景数量；expectedSetupRows 仅统计后续 SQL 实际新增行（含序列生成行）。'
             '收到 PROBE_UNCERTAIN：停止调用所有工具，立即返回 FAIL；其他必要依据无法取得也返回 FAIL。'
             '只返回一个 JSON 对象：'
             '{"status":"READY","reason":"中文依据","setupSql":"...","teardownSql":"...",'
             '"expectedSetupRows":1,"dataSummary":"中文摘要","testData":{}}，'
             '或 {"status":"FAIL","reason":"中文具体原因"}。')
    if browser_enabled:
        rules += ('【第二阶段】沿用第一阶段的真实工具证据和本用例探查记录，不重复造数或已完成的探索。'
                  '本阶段重新加载 chat2db-cli 技能；先加载 agent-browser 技能，再调用 '
                  'browser_cli args=["skills","get","core"] 读取规划摘要，完整指南由宿主留证。'
                  '仅补足 missing 中的必要事实，取到后立即停止浏览并提交方案；不得再次请求升级。'
                  '浏览器可导航、展开面板、滚动、截图、读取元素或 network requests / network request <id>。'
                  '仅观察本用例目标，不创建/修改/删除业务数据，不执行原文被测写入，探查不计为验收。'
                  '当前显示条数不等于分页上限；须有页面配置、请求响应或实际分页行为依据，不猜测字段。')
    else:
        rules += ('【第一阶段】仅开放 chat2db_cli 和 api-probe。'
                  '符合上述两项准则时，说明缺少的具体值及页面验证目标，返回 '
                  '{"status":"NEED_BROWSER","reason":"查表后仍缺依据的原因",'
                  '"missing_fact":"SQL 所需的具体数量、枚举或阈值",'
                  '"browser_goal":"通过哪个页面或请求确认该值",'
                  '"inspected_tables":["已成功查询结构的真实表名"]}。'
                  '不能用前端提示、跳转或样式作为 missing_fact，也不能未经查表直接请求升级。')
    return rules + '\n' + json.dumps({'run_id': context.run_id, 'case_id': context.case_id,
        'source_hash': context.source_hash, 'request': request, 'board_target': board_target,
        'target': target, 'missing': missing, 'evidence': list(evidence)}, ensure_ascii=False)
