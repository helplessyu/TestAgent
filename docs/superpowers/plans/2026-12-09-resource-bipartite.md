# 文档—资源二分图实现计划

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 正式计划以文档 resources 表示资源关系，不展开文档冲突边；在线只查询活跃资源占用。

**Architecture:** 保留 resources、推荐顺序及④ setup/409 排队协议。用读写计数、整表/单行聚合计数和独占计数替换遍历 running；在原互斥区内同步租约与索引。

**Tech Stack:** Python 标准库、unittest，无新依赖。

**Spec:** 本聊天用户确认的方案 B；正式清单删除 conflicts_with，报告按需展示冲突。

## 约束与审查重点

- 当前工作区包含本聊天连续实现的未提交改动，继续原地修改，不提交或搬迁既有工作。
- 不访问模型、数据库或浏览器，不修改数据库结构；不增加兼容开关或第二套调度器。
- 同一文档不能持有多个运行；SETTING_UP、ACTIVE、CLEANING及所有DIRTY持有占用；重试清理沿用原占用，脏索引只登记一次。
- 首次保存失败且SQL尚未执行可撤销预留；只有CLEAN或ROLLED_BACK成功持久化后才释放占用。
- 陈旧租约、重复 setup/teardown 不改变新运行的占用。
- table/row 包含规则、唯一键资源、重复资源和空范围必须与 conflicts() 等价。

## Task 1：线性大小的计划

- [x] 更新计划/HTTP/预处理测试，要求无 conflicts_with、失败项不进推荐顺序、独占排末尾且稳定。
- [x] 运行测试确认旧实现失败。
- [x] 将 annotate_conflicts 替换为 recommend_order；两次线性遍历按 exclusive 分区，不生成边。
- [x] 清理旧接口、测试和文档中的正式冲突列表约定，运行专项测试。

## Task 2：活跃资源索引

- [x] 添加以旧 conflicts 为参考的穷举/随机对拍及增删计数测试；补租约持久化失败与重复释放回归。
- [x] 运行测试确认缺少索引的失败。
- [x] 在 runtime/resource_locks.py 实现 ResourceOccupancy 的 conflicts/add/remove，在服务原互斥区内使用。
- [x] 409 区分 RESOURCE_BUSY 与 RESOURCE_DIRTY_LOCKED；保留同文档运行检查，不展开阻塞文档列表。
- [x] 验证专项、全套回归和 diff；独立代码审查。

## 执行记录

- 用户已明确授权按 B 修改，采用当前会话内直接实施；本次不创建分支或提交。

- Task 1：先见缺少 recommend_order 和仍输出冲突边的失败；修改后专项52项通过。
- Task 2：先见缺少 ResourceOccupancy 和遍历 running 的失败；索引及生命周期接入后专项58项通过。
- 最终专项59项通过；全套528项，506通过、22跳过；git diff --check通过。独立只读审查未发现本轮实质问题。
- 1000/2000/10000份独占文档的最小示例分别约113KB/228KB/1.15MB，无展开冲突边；10000活跃读占用下的空闲/冲突查询验证通过。
- 正式代码中已无 annotate_conflicts、conflicts_with 或遍历 running 判冲突的残留。旧纯函数 conflicts 保留为规则参考及人工报告工具，对拍测试使用它验证索引。
- 未调用模型、数据库或真实浏览器。未提交改动。
