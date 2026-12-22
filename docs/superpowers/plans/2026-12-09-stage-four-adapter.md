# ④本地接入包装计划

目标：保留 OpenCodeBrowser、BrowserSession 和 CaseIdentity 的核心实现，增加可替换的资源服务客户端、文档调度器及宿主浏览器适配器。

边界：①②③仍由 preprocess 完成；④仅 GET /plan、申请 setup、按原文运行现有浏览器、确认停止后请求 teardown。409 在④排队；同文档内用例顺序执行，文档之间可并行。不会再调用评估、SQL Agent、DocumentSandbox 或旧 GraphOrchestrator。不新增迁移、DB 集成测试、共享测试链或另一套浏览器动作协议。

宿主本地适配：校验新租约在当前数据库活跃且业务归属一致，复用现有签名 Cookie、凭据初始化及资源页面核验；只绑定租约，不启动/关闭 Data Control 运行，不调用数据库清理。账号凭据在同一文档各用例间保留于内存。此适配器仍在拥有数据库权限的本机宿主侧，未来远程④需要替换此边界，不宣称权限已全面远程拆分。

CLI：`main.py execute <resource-service/connection.json> --workers 2 --output <report.json> [--runtime ...] [--headed]`。connection 是私有配置；报告不含 token、SQL 或密码。无默认付费模型试跑。

取消排队超时及对应CLI选项。RESOURCE_BUSY回队保留同一request_id和重试间隔，RESOURCE_DIRTY_LOCKED直接失败；执行使用浏览器自身预算。所有DIRTY保留文档占用、全局批次锁和重启保护，清理重试沿用原占用。当前批次由一个④派发；本轮出现DIRTY且没有本地运行任务时，剩余文档在最近一次任务完成之后完整检查一轮仍全忙，则记RESOURCE_LOCKED并输出报告退出。已检查忙锁的任务在新进展前不重复补发；不冲突任务及长任务继续运行。

失败：原文哈希、用例覆盖在 setup 前验证；未获 ACTIVE 不执行浏览器；同 request_id 重试只能用于服务端幂等申请。setup 未确认、停止失败、清理失败均报告并保留租约证据，不伪造 browser_stopped。不调用 browser.release 结束数据库身份。旧完整入口已退役。

- [x] 用例测试先覆盖 HTTP 客户端、409 排队、无排队期限、浏览器失败清理、停止失败保留、只执行计划覆盖用例及并发。
- [x] 实现独立客户端和调度包装，复用原文解析及 validate_checks。
- [x] 实现宿主浏览器/凭据适配，原核心文件保持不变。
- [x] 增加 execute 入口、README，扫描重复逻辑并回归；使用浏览器替身跑真实 HTTP/数据库联调，不调用付费模型。

验证：专项17项通过；最终全套636项，609通过、27跳过。真实原库与HTTP联调跑通两条原文用例的包装派发、租约绑定、账号密码初始化与缓存复用、归属Cookie签名以及API清理；浏览器动作使用替身，没有启动真实浏览器或调用付费模型。临时账号、偏好和批次锁全部清理，临时产物仅在系统临时目录。静态导入扫描和git diff --check通过。

审查修复：跨case凭据缓存必须同步基类self.identities，否则原认证路径无法读取secret；已有失败回归及真实BrowserSession.set_session路径测试覆盖。未发现其他有依据的高风险问题。原浏览器核心、会话核心及CaseIdentity本轮未编辑；未添加迁移或DB集成测试脚本。

后续修订统一为DIRTY保锁，删除条件解锁及重新抢锁分支；SQL结果不明后连续清理失败仍保锁。错误诊断进入API、lease.json和报告，未执行的阻塞文档不标为自身清理失败。变更测试及验证见 [DIRTY保锁计划](2026-12-09-dirty-locks.md)。没有调用真实模型、数据库或浏览器，也未处理旧DIRTY记录。
