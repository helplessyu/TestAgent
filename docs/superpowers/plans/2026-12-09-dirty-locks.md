# DIRTY 保锁与无法推进退出实施计划

> 使用 executing-plans 与 test-driven-development 顺序实施，最后集中做一次独立审查。用户已批准本聊天中的设计，在当前工作区修改，不提交其他未提交工作。

**目标：**所有 DIRTY 保留文档占用；冲突申请明确失败，④在本轮发生 DIRTY 且队列无法推进时完整探测一轮后退出。

**设计：**保留现有 ResourceOccupancy，并增加同类型的 dirty_occupancy 与租约 ID 集合，避免重复计数。只有 CLEAN / ROLLED_BACK 持久化成功才释放。④保持无排队超时，以最近一次完成任务之后派发的 RESOURCE_BUSY 文档集合判定一轮检查是否完成；每次派发记录进展序号，旧请求晚到的忙锁不计入新一轮。正常长任务仍等待。此兜底假设该④是当前批次唯一执行端，不据此判断远端真正死锁。

**约束：**保持 setup/UI 分工清理、原 Cookie/触发器/业务表结构、SQL 与文件安全边界及批次重启保护；不调用模型、浏览器或真实数据库。删除旧解锁字段、重新抢锁分支及对应旧测试/说明，临时文件只进系统临时目录。

## 1. 服务端与诊断

涉及 runtime/resource_service.py、resource_database.py；测试 tests/test_resource_service.py、test_resource_database.py、test_resource_http.py。

- [x] 先改失败测试：setup/teardown 的各种 DIRTY 均保锁，冲突/同文档返回 RESOURCE_DIRTY_LOCKED；不冲突继续执行。
- [x] 覆盖反复清理失败、CLEANING 期间仍留脏索引、成功与重复清理只释放一次、日志失败保锁及同 request_id 不返回过时 ACTIVE。
- [x] 删除解锁布尔字段和重新抢锁逻辑；按租约幂等维护脏索引，持久化成功后释放两个索引。
- [x] SQL/文件诊断同时落盘，错误 API 仅传递白名单诊断字段，不透传任意异常信息。

## 2. ④派发、清理旧实现与验证

涉及 runtime/stage_four.py、tests/test_stage_four.py、README 及既有相关计划。

- [x] 先加失败测试：脏锁不回队、诊断进入报告和 lease.json；stop=False 后忙锁完整检查一轮退出；不冲突任务及长任务继续运行。
- [x] 删除旧解锁透传；集中保存最终文档结果，包含申请阶段拒绝和无法推进结果，清理未开始的文档标 NOT_REQUIRED。
- [x] 最后一次文档完成后清空忙锁检查集合；本轮出现 DIRTY、没有运行任务、剩余文档均已返回 RESOURCE_BUSY 时标 RESOURCE_LOCKED 并退出。
- [x] 扫描并删除旧解锁相关代码/断言/说明，保持排队无超时；运行专项、全套回归、diff 检查及一次独立审查。

验证记录：新规则先观察到旧实现的诊断缺失、错误码与忙锁循环失败；修改后专项53项通过。另补充交错RPC请求无法排空的失败回归，修改后通过。独立审查发现旧BUSY响应晚于CLEAN完成时可能误计为新一轮忙锁，增加派发进展序号及同批/跨批返回回归，先失败后通过；修正复核未发现重要问题。最终全套551项，529通过、22按原配置跳过；git diff --check通过，旧解锁字段及重新抢锁逻辑在代码、测试、README与计划中已无引用。未调用模型、真实数据库或浏览器，未处理旧残留或更改业务表；setup/UI清理分工保持原协议。
