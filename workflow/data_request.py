"""把原始用例及评估结果装配为自然语言；不探查结构，不生成 SQL。"""

from schemas import RunContext, ScenarioCase


def build_data_request(case: ScenarioCase, requirements: str, context: RunContext, *, temporary_probes=False) -> str:
    probe_rules = ('仅当数据库表结构与样本无法确定造数所需的具体数量、枚举或页面配置阈值时，才允许通过浏览器导航、展开页面和观察；不为了确认前端校验或跳转而浏览，不执行原文被测写入，不将探查计为正式步骤或验收。\n'
                   '允许通过 api-probe 执行本用例范围内的 API 探查。')
    if temporary_probes:
        probe_rules += ('\n探查使用独立临时身份，可能临时提交业务数据，结束后清理。'
                        '这些数据不是正式前置，候选 SQL 必须自行创建所需身份和关联，不得依赖探查资源。')
    return """请为以下 E2E 用例准备测试数据。

【用例编号】{case_id}
【用例标题】{name}
【本轮运行标识】{run_id}

【原始前置条件】
{preconditions}

【原始操作步骤】
{steps}

【原始预期结果】
{expected}

【评估阶段提出的数据需求】
{requirements}

请在调用方指定的测试数据源和权限边界内探查真实数据库结构，
合并原始前置条件、操作步骤依赖与预期校验所需的数据，一次准备完整关联，不能仅依赖评估摘要。
需要预置的非绑定目标（含只读）必须按独立用例新建，不能使用以前残留的业务数据。
测试创建功能时，只准备依赖数据，被测新实体留给正式页面步骤创建。
配套生成创建 SQL、销毁 SQL，以及创建和清理的数据校验说明，并提供目标 ID、名称等定位信息。
数据必须能关联到本轮运行标识，清理不得影响其他用例的数据。
{probe_rules}
当前为准备阶段：不执行候选 SQL。
信息或权限不足时明确返回缺项，不猜测，不扩大操作范围。
""".format(
        case_id=case.case_id,
        name=case.name,
        run_id=context.run_id,
        preconditions=case.preconditions,
        steps=case.steps,
        expected=case.expected,
        requirements=requirements or "尚未提供具体数据需求，请根据原文确认",
        probe_rules=probe_rules,
    )
