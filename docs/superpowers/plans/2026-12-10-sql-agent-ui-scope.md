# SQL Agent 同会话判定 UI 资源范围

用户已确认：第一遍只识别身份目标与 binding，代码统一分配 row_id；SQL Agent 先规划 SQL，再在同一次最终响应中输出 UI 访问与未知风险，不增加复核模型调用。

1. 将目标身份校验与最终访问校验分开；第一遍不再输出 mode/access。保留逐用例前置和原文依据。
2. SQL 候选增加 uiAccess：reads、writes、unknown、targets。已有目标按 key 引用，仅决定 mode；新发现的 UI 对象声明 TABLE 范围，不允许另分配或替换已有 row_id。
3. 在现有候选校验/修订循环中校验 uiAccess，不另调用模型。无需造数时也走同一 SQL Agent，允许空 SQL 配对与行数 0，并保留最终 UI 分析。
4. 使用最终 UI 分析与 SQL 足迹编译资源；未知写入保护继续生效。执行入口拒绝没有 SQL Agent 最终范围标记的旧计划。
5. 更新报告和文档，先写失败回归测试，再实现；运行相关契约、预处理、OpenCode、锁及执行入口测试。测试只用本地模拟，不启动真实模型、数据库或浏览器。
