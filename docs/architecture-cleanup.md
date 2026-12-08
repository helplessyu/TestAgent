# 架构清理记录

基线：Codex 修改前快照 `41049ef77a9c958858c6471a03537ba34d5a6e49`，包含当时未跟踪的源文件；不是仓库初始提交。

## 行数统计

共删除 **2180 行**，新增 **648 行**，净减少 **1532 行**。

| 范围 | 删除行 | 新增行 | 净减少行 |
| --- | ---: | ---: | ---: |
| 业务代码 | 1214 | 233 | 981 |
| 文档、提示词与配置 | 88 | 154 | -66 |
| 测试 | 878 | 261 | 617 |

按文本行差异计算，包含空行、测试、文档与配置。文件拆分和重命名按原路径删除、新路径新增计入。排除 Git 内部文件、依赖、历史运行产物及移出的数据库导出；统计仅包含基线源文件和本次新增的七个源文件/文档。

## 完成范围

- 删除旧 Python 浏览器、专用提示词与测试、旧 SQL skill 和浏览器历史配置。
- 删除共享数据执行模式、CLI 开关、公共 SQL 准备协议、row-count 工具、摘要快照与共享报告展示。
- 保留逐用例沙箱、Data Control、并行、两个浏览器后端及两个 SQL 生成器。
- 拆出用例归属查询，合并文档用例遍历，OpenCode 使用独立公共工具协议。
- 报告复用已有原子 JSON 写入，删除两个无调用方的业务查询方法和无用导入。
- 测试临时目录及集成证据目录统一使用系统临时目录。
- 移出两份历史 SQL 和三份数据库导出 JSON；安装器不再向项目目录导出旧数据库函数。
- 清除项目源目录中的旧 Python 缓存；依赖目录未清理。

## 验证

278 项单元测试：0 失败、0 错误、13 项真实集成测试跳过。全部 Python 源文件可解析，静态导入检查未发现无用导入，退役 API/模块扫描无残留。真实应用、模型与数据库集成未执行；数据库结构及数据未修改。

复核修复了文档执行共用后并行日志的变量引用问题，并增加两条用例均执行完成的回归测试。报告的文档运行字段改为 `document_run`；`--shared-data` / `--no-shared-data` 已删除。

## 文件明细

- `.env.example`：-2 / +1
- `.gitignore`：-0 / +7
- `.opencode/skills/sql-data-plan/SKILL.md`：-40 / +0
- `README.md`：-13 / +14
- `tools/scenario_evaluator.py`：-12 / +1
- `cli.py`：-5 / +2
- `config.py`：-5 / +2
- `docs/architecture-cleanup.md`：-0 / +100
- `docs/superpowers/plans/2026-11-19-case-owned-data.md`：-1 / +1
- `docs/superpowers/plans/2026-11-24-architecture-cleanup.md`：-0 / +31
- `legacy/__init__.py`：-1 / +0
- `legacy/browser_agent.py`：-250 / +0
- `legacy/browser_tools.py`：-141 / +0
- `legacy/context_dedup.py`：-82 / +0
- `legacy/model_client.py`：-63 / +0
- `legacy/prompts/browser.txt`：-25 / +0
- `main.py`：-8 / +3
- `prompts/scenario_data.txt`：-7 / +0
- `runtime/assembly.py`：-3 / +0
- `runtime/document_run.py`：-0 / +9
- `runtime/html_report.py`：-82 / +11
- `runtime/parallel_run.py`：-7 / +4
- `runtime/report.py`：-16 / +12
- `runtime/resource_plan.py`：-88 / +1
- `tests/support.py`：-0 / +50
- `tests/test_account_parallel.py`：-2 / +24
- `tests/test_browser_phases.py`：-1 / +1
- `tests/test_case_data_lifecycle.py`：-1 / +2
- `tests/test_case_identity.py`：-4 / +4
- `tests/test_case_owned_references.py`：-3 / +3
- `tests/test_context_dedup.py`：-155 / +0
- `tests/test_data_control.py`：-1 / +1
- `tests/test_direct_browser.py`：-1 / +0
- `tests/test_direct_environment.py`：-1 / +0
- `tests/test_dirty_continue.py`：-3 / +3
- `tests/test_document_sandbox.py`：-4 / +4
- `tests/test_document_scope.py`：-0 / +121
- `tests/test_inspect_many.py`：-209 / +0
- `tests/test_opencode_browser.py`：-3 / +3
- `tests/test_opencode_sql.py`：-21 / +4
- `tests/test_parallel_integration.py`：-5 / +4
- `tests/test_report_status.py`：-85 / +21
- `tests/test_data_control_only_policy.py`：-11 / +6
- `tests/test_run_metrics.py`：-2 / +2
- `tests/test_scenario_data.py`：-358 / +0
- `tests/test_scenario_plan.py`：-3 / +3
- `tests/test_target_users.py`：-2 / +2
- `tests/test_tool_bridges.py`：-3 / +3
- `tools/board_queries.py`：-26 / +2
- `tools/case_data_queries.py`：-0 / +95
- `tools/chat2db_cli.py`：-15 / +2
- `tools/direct_data.py`：-17 / +7
- `tools/direct_environment.py`：-112 / +7
- `tools/install_data_control.py`：-5 / +0
- `tools/model_client.py`：-7 / +3
- `tools/opencode_browser.py`：-3 / +3
- `tools/opencode_browser_bridge.py`：-22 / +0
- `tools/opencode_sql.py`：-51 / +9
- `tools/opencode_tool_bridge.py`：-0 / +22
- `tools/testerarmy_screenshots.py`：-1 / +0
- `workflow/data_lifecycle.py`：-8 / +0
- `workflow/nodes/test.py`：-9 / +1
- `workflow/runner.py`：-14 / +4
- `workflow/scenario_data.py`：-158 / +33
