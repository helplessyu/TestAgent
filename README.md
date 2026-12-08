# 场景评估模块与双 Agent E2E

原始 Markdown → 场景判断 → 工具能力检查 → 后台统一准备数据 → OpenCode＋现成 agent-browser skill 界面准备 → 正式测试 → 清理 → 报告。TesterArmy 作为可选后端。

外层由 LangGraph 编排一个评估模块与两个 Agent：场景评估模块判断可执行性与数据需求，数据 Agent 统一由 OpenCode 规划并调用 Chat2DB 数据库工具，测试 Agent 默认调用 OpenCode，加载现成 agent-browser skill 并使用真实 CLI；TesterArmy/e2e 原生 Agent 可选。测试 Agent 在 execute_test 节点内自主循环，不按 case_id 或业务页面匹配固定脚本。数据候选经过程序校验和 PostgreSQL 回滚预检；没有额外验证 Agent 或自动重跑整条用例。

## 运行

使用 Python 3.10+，安装 requirements.lock 中依赖，并安装 agent-browser 及浏览器：

```powershell
npm install -g agent-browser
agent-browser install
.\.venv\Scripts\python.exe -B -X utf8 main.py data/scenarios/admin/fc-admin-users-pagination.md --limit 1 --output artifacts/run/report.json
```

不传场景路径时，默认递归读取项目内的 `data/`（当前文件位于 `data/scenarios/`）：

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py --limit 1 --output artifacts/run/report.json
```

换场景时只替换 Markdown 路径，例如 `data/scenarios/notification/fc-notification-actions.md`。原始文档的前置条件、步骤和预期会完整交给 Agent；如果存在互相矛盾的条件，Agent 应报告失败并说明具体缺项。

模型配置参考 `.env.example`，环境变量优先于 `.env`。场景判断直连 DeepSeek；浏览器测试与 SQL 生成使用 OpenCode 配置，Chat2DB 仅提供数据库 HTTP 接口。TesterArmy 使用其原有直连模型配置。测试 Agent 会将当前用例、隔离网页文本快照、元素状态和动作反馈发送给模型。项目已移除共享脱敏模块，工具返回、模型输入、日志及报告中的文本不再经过统一脱敏。截图仅保存为人工复核证据，当前不作为视觉模型输入。

DeepSeek 的场景判断和文档规划遇到网络错误（含响应读取中断）或 HTTP 429、500、502、503、504 时，最多重试两次，分别等待 1 秒和 2 秒，每次请求仍受 `DEEPSEEK_TIMEOUT` 限制并单独计入调用统计。认证、请求参数、JSON 格式及评估结果校验错误不重试。此机制只覆盖直连 DeepSeek 的模型请求，不重试 Chat2DB SQL、应用 API 写入或整条用例。

当前直接测试原 4gaBoards，默认地址 `http://127.0.0.1:1337`。在 `.env` 设置 `E2E_BASE_URL`、`E2E_USERNAME`、`E2E_PASSWORD`，使用原应用的现有账号；`CHAT2DB_DATASOURCE_ID` 指向原数据库。不会复用已删除副本中的临时账号。无需隔离容器或数据库副本；原应用、Chat2DB 和模型服务须可用。数据查询经 Chat2DB SQL API 完成，Python 无需调用 Docker。

所有业务表统一由 OpenCode 编写 `setupSql` 中的 INSERT，包括 JSON/JSONB 字段；宿主只按通用 SQL 子集、写入范围及列级关联归属规则校验，不代写业务 JSON。`setupSql` 必须非空，`expectedSetupRows` 为全部 INSERT 实际新增行数（含序列生成行）。JSON 内的私有业务协议及隐含引用目前没有专用校验，信息不足时模型应返回 FAIL。

已移除：数据库克隆、pg_dump/pg_restore、整库备份与还原、全库指纹比较。后台造数和页面操作产生的新增记录统一由数据库触发器登记到 data_control 账本；业务写入与登记同事务提交。业务表不增加列、不修改约束或索引；允许安装框架触发器。触发器检查新增/修改的父记录归属，并阻止修改、删除历史数据及其他用例数据，已有账号的登录时间等记账更新除外。浏览器 CLEAN 仅表示进程和代理停止，数据回收另见 data-control.json。

## 按文档并行

每个执行名额保留独立的框架账号配置，用于初始化和调度预检。每条用例开始时另建临时普通登录账号、偏好、独立项目、看板、展开/折叠列表及基础卡片，所有管理和成员关系也引用本用例新建的账号；浏览器使用临时账号执行，用例结束后整套回收。相邻用例不复用账号或可修改业务数据。单 worker 使用相同隔离方式。一份文档清理完成后，执行槽位才可交给下一份文档。账号按执行名额分配，进程池可以复用操作系统进程。

先用 `.env` 中的管理员账号准备两套可重复使用的测试数据，再运行用例。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m tools.provision_workers --workers 2
.\.venv\Scripts\python.exe -B -X utf8 main.py data/scenarios/list --workers 2 --no-debug
```

账号文件默认保存到 `.runs/worker-accounts.json`，该目录已被 Git 忽略。文件包含登录密码，报告只记录账号名称和资源 ID。`--worker-accounts` 可指定其他账号文件，`--runtime` 可覆盖应用配置。并行预检会核对应用与数据库身份，以及每个账号的项目管理权限、看板编辑权限和执行账号之间的项目隔离。

预置工具为每个账号准备一个项目、一个看板、展开和折叠两个列表，每个列表有两张卡片。重复运行会复用已保存的账号和仍存在的基础数据。第一个专用账号有管理员权限，其余账号为普通账号；这些账号和预置项目仅用于框架预检，浏览器的实际业务身份在每条用例中新建；当前调度不按场景角色选择账号。创建普通账号的项目期间临时授予管理员权限，并在完成或失败时恢复。

已移除按场景 ID 的并行白名单。使用 `--workers N` 时，所有有效文档（包括账号管理、跨项目和未知场景）按空闲账号槽位统一派发，不再因场景类型等待全部 worker 空闲，也没有延后串行队列或模型并行性预检。仅允许操作本用例自建数据，既有账号及全站 core 配置不属于待测目标对象；权限或前置条件不足会如实记录失败。

沙箱初始化使用固定 SQL，不调用模型；文档持有 Data Control 租约，账号、项目、看板、列表、卡片及额外待测目标对象归各自用例所有。前置目标数据统一在后台准备，被测创建、修改、删除动作仍由页面执行。数据库触发器读取当前连接的运行/用例身份，登记所有纳管表的新增主键并检查归属，不依赖 Waterline create/createEach。应用 Hook 仅验证签名 Cookie 并在连接池取连接时传递归属，不再执行登记。旧请求及继承其上下文的延迟任务在运行结束后写入会被拒绝；未携带归属的外部任务不能默认视为本用例数据。清理按登记主键及外键顺序执行；DIRTY 保留账本和失败证据，断点恢复先清理旧运行再重跑未完成用例。

隔离边界按用例归属判断，不绑定初始账号、看板、列表或最终页面。资源页面统一核验看板、卡片和项目 ID：本用例有效登记的资源允许访问；既有业务行、其他用例登记过的资源（包括已删除记录）拒绝访问；业务表不存在且其他用例台账无登记的值允许作为负向页面输入。自有资源删除后仍可验收，但已回收台账不能授权访问被复用的现存 ID。超出 bigint 范围的数字不可能匹配业务主键或账本，不送数据库做溢出转换；查询失败或返回不明确时拒绝放行。正式浏览器导航、规划浏览器和两种后端的页面验收共用该规则，登录页等非资源页面按原文验收。账号名称和邮箱按业务格式及唯一约束准备，不以固定前缀判断归属；用户偏好可关联本用例前面已创建的用户。运行预算、原文步骤约束、凭据保密及独立证据校验保留。


### 执行账号与临时用户（待测目标对象）

启用本版本前，在没有活跃运行时执行 `.\.venv\Scripts\python.exe -B -X utf8 -m tools.install_data_control`。安装器单事务安装策略版本 4，核验全部纳管业务表的登记/保护触发器及 core 写保护触发器，删除不再使用的显式登记函数；不调用模型，不备份或导出数据库。应用需重启加载仅传递连接归属的新版 Hook，Hook 协议为 4，数据库身份协议仍为 2；宿主拒绝旧版 Hook。稳定框架账号不作为待测目标对象，默认临时账号可以按原步骤修改、改密或删除。

需要额外用户时，在后台数据准备阶段创建本用例临时用户并显式指定新 ID。用户名和邮箱按业务需求与应用约束取唯一值，不强制固定前缀或 UUID。`user_prefs` 可引用本用例任一已创建用户，不要求同一份 SQL；所有关联由实际外键及归属账本校验。宿主从 INSERT 提取 `target_users` 供浏览器定位，Data Control 按登记主键回收，修改用户名或邮箱不会丢失归属。

默认 agent-browser 后端启动时只准备租约、会话描述和来源代理，不启动 Chrome、不登录、不导航。测试 Agent 读取原文后自行决定起始页面和身份：`browser_cli open /login` 等合法页面命令按需启动匿名浏览器，并在导航前写入归属签名 Cookie。读取技能指南不启动 Chrome。默认沙箱账号、项目及看板是可用资源，不表示已经登录或已经打开看板。

`browser_session(mode=authenticated,user_id=...)` 显式登录本用例账号；`mode=anonymous` 请求新的匿名会话。真正改变认证身份时先确认旧浏览器停止，再建立隔离的新会话并重新写入归属 Cookie；工具不会自动打开首页或看板，后续页面由 Agent 导航。需要管理员、成员或 Viewer 时，数据阶段提前创建账号、`user_prefs` 和权限关系，认证工具不补造账号或成员关系。登录、退出若是被测步骤，仍必须通过原文要求的 UI 执行。

现场证据统一核验应用来源（协议、主机、端口），看板、卡片及项目页面按本用例归属核验；账号页面不要求停留在看板。用户列表、个人设置及编辑弹窗的具体功能仍由原文预期和页面证据验收。全站配置写入不属于自建待测目标对象模式支持范围。

`fill_identity_secret(selector,user_id,field)` 为指定本用例账号填写 `password` 或 `new_password`，不切换身份、不登录、不导航、不重启浏览器。首次需要密码时只为归属有效、未删除、已有本用例 `user_prefs` 且 `password IS NULL` 的账号初始化随机密码，不覆盖未知密码。明文仅留宿主内存，经标准输入填写；新密码可重复填写确认。改密后如需建立已登录前置，可指定同一 `user_id` 并调用 `browser_session(mode=authenticated,use_new_password=true)`。

`browser-state.json`、工具回执和两阶段交接的会话信息只包含 `browser_started`、`browser_initialized`、`host_login_user_id`。最后一个字段记录本浏览器会话最近一次宿主成功登录的账号；新浏览器会话为 `None`，宿主登录失败时不写入，页面导航、点击、填表和退出均不自动清空或更新。它不表示页面实时登录态，Agent 根据真实现场判断登录结果。两阶段仍共用现场、保留独立预算；最后确认浏览器停止，再由 Data Control 回收本用例数据。无法确认停止时仍保留 DIRTY。

启动前发现缺少前置目标数据时，可直接记录前置 FAIL，宿主保存失败说明，不为此启动 Chrome 或伪造页面证据。初始化 Cookie/视口时遇到命令超时或启动失败，宿主先回收并确认旧会话停止，再换新 session 重试初始化一次；两次初始化共用原阶段截止时间。关闭命令最多等待 5 秒；Windows 使用本会话持有的 Job Object 回收 daemon、CLI 和 Chrome 子进程，另用最多 5 秒核验进程树为空，不按进程名批量结束浏览器。其他平台没有强制回收兜底，关闭失败即中止。初始化再次失败、非瞬时初始化错误、宿主登录失败或无法确认旧会话停止时，标记 `BROWSER_SESSION_ABORTED`，立即取消当前正式执行或规划探查的 OpenCode 阶段，拒绝继续使用该会话；正常收尾仍核验停止和数据回收，未确认则保留 DIRTY。恢复不重放登录、导航、表单提交或其他业务动作。`browser-state.json` 记录 ABORTED，调试日志保留恢复及中止原因。

无需业务库和模型的真实浏览器检查：设置 `E2E_LOCAL_BROWSER=1`，运行 `python -B -X utf8 -m unittest tests.test_browser_session.LocalBrowserEntryTests tests.test_browser_recovery -v`。测试仅使用临时本地页面、自建休眠子进程及专属 Chrome 会话，验证强制回收后可换新会话、不会终止另一会话的进程，并在结束时回收所有测试进程。

断点恢复重连旧 session 时，新实例不拥有旧 daemon 的进程树；新建的关闭命令 Job 不能作为旧会话已停止的证明。旧会话必须获得正常关闭确认，否则报 `BROWSER_STOP_NOT_CONFIRMED` 并阻止继续清理业务数据。阶段取消保留具体中止原因（如 `INITIALIZATION_FAILED`、`HOST_LOGIN_FAILED`），各阶段重新开始时清空旧原因；命令时间预算耗尽归为 `BROWSER_COMMAND_TIMEOUT`，不再误记为启动失败。

所有业务数据与关联数据必须为本用例新建。造数模型继续使用顺序 INSERT；生成 SQL 前先读取目标表结构和结构化 `foreign_keys`，按必填字段及原文需求识别关联对象，缺少父记录时继续检查父表结构，并在同一份候选中先创建父记录、再创建子记录。不能等写入失败后才发现依赖，也不为未使用的可空关联额外造数。`reference-ids` 只返回当前文档租约和当前用例共同拥有的未回收记录，无用例上下文时返回空列表，`board-list` 只返回宿主传入的用例目标。程序按实际外键定义核对归属，数据库触发器对后台及页面 INSERT、UPDATE 再次检查；用户外键不再豁免，账号审计字段及 user_prefs.id 的已知隐式关联也受保护。其他未声明外键的业务关系仍依赖原文约束和页面核验，无法自动识别全部文本或 JSON 内的隐含引用。复合外键、跨 schema 外键及非 id 外键尚不支持，无法核验时拒绝造数。

以上身份工具暂用于默认 agent-browser 路径；Tester Army 保留原有接口。动态角色不会隔离全站配置、用户总数或外部服务副作用，也不改变已确认的全量并行调度策略。

无模型集成检查可运行：

```powershell
$env:E2E_PARALLEL_INTEGRATION='1'
$env:E2E_TARGET_USER_INTEGRATION='1'
.\.venv\Scripts\python.exe -B -X utf8 -m unittest tests.test_parallel_integration tests.test_target_users.LiveTargetUserTests -v
```

检查使用真实 Windows 子进程、应用 API 登录和数据库沙箱，替换模型与浏览器操作；不代表完整网页 E2E 已通过。覆盖双进程重叠执行、账号槽位复用以及 CLEAN/DIRTY 失败后继续派发。DIRTY 为测试故意注入：四份文档仍全部执行，批次标记 DIRTY 并释放调度锁；测试夹具最后仅回收自己生成的数据，原始 DIRTY 报告保存在系统临时目录的 `parallel-smoke-*`。执行期间阻断真实模型构造、SQL 生成和 OpenCode 调用。

身份功能可单独验证（全程不调用模型）：

```powershell
$env:E2E_IDENTITY_INTEGRATION='1' # 真实 API：角色、待测用户登录、改密及回收
$env:E2E_IDENTITY_BROWSER='1'    # 专用无头浏览器：匿名登录、私密密码填充、管理员切换
.\.venv\Scripts\python.exe -B -X utf8 -m unittest tests.test_case_identity -v
```

动态模型资源规划、表和记录范围冲突调度、同账号预登录会话池已删除。旧的 `e2e-resources` 调度声明会报输入错误，需要迁移到账号池配置。造数 SQL 的合法性、数据库外键和 Data Control 数据归属与回收仍由现有执行器管理。

并行入口需要在 `.env` 或环境变量中设置与应用 hook 一致的 `DATA_CONTROL_SIGNING_KEY`。`--limit` 限制整个批次用例数，设置时仍逐份文档执行以计算剩余额度。文档失败但清理为 CLEAN 或 NOT_REQUIRED 时继续派发；执行异常也依据文档实际收尾结果判定。清理为 DIRTY 或 worker 子进程崩溃时记录失败并继续独立文档；进程池提交失败时停止新派发并记录未启动文档。批次收尾后释放调度锁，批次初始化或收尾失败时保留锁。既有环境/账号预检及旧 `e2e-resources` 声明拒绝规则继续保留。

附件回收可选配置 `E2E_ATTACHMENT_ROOT`，必须指向应用真实附件存储在 Python 所在主机上的专用映射目录（例如容器附件卷的主机映射），不能填写下载或证据目录。启用前需在无活跃运行时更新执行 `tools/data_control.sql`，增加文件回收确认函数。框架在浏览器停止后，仅删除本轮登记且未被其他数据引用的附件子目录，包含缩略图；拒绝路径越界、符号链接及目录联接，成功后才允许数据库回收。未配置、目录核验失败或确认失败时保留 DIRTY，不宣称附件已清理。携带连接归属的页面请求创建的用户、偏好、会话及关联记录同样由触发器登记；这不等于外部服务或文件系统副作用全部可回收。

## 显示浏览器窗口

运行命令加 `--headed`（也支持 `--head`），即可直接观察 Agent 的浏览器页面、登录和后续操作。两个浏览器后端都接入了此开关；默认不显示窗口。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py data/scenarios/admin/fc-admin-users-filter.md --limit 1 --browser-backend agent-browser --headed --no-debug --output artifacts/headed/report.json
```

窗口在进入浏览器执行阶段时打开；前面的评估和数据库准备阶段不会打开浏览器。测试结束后仍会关闭专用浏览器并执行原有数据清理。此开关不改变测试步骤或判断规则。

## Tester Army 试接入（可选测试后端）

当前测试节点直接启动 Tester Army 的 `e2e run`，由它的内置 Agent 负责观察页面、选择动作、工具调用和等待；无需启动 OpenCode。`e2e` skill 是接入和使用指南，运行时代码调用其 CLI/SDK。浏览器采用 attempt 级持久上下文；现有账号密码短于原生凭据模块的脱敏下限时，在交给 Agent 前用原生 Playwright 登录，密码不进入模型或 runner 的操作日志，不修改账号密码。

使用已安装的 `../testerarmy_e2e` 项目（本机 `e2e 0.21.2`、`@e2e-dev/web 0.15.2`），或用 `TESTERARMY_HOME` 指定包含相应 node_modules 的目录。Node.js 要满足这些包的要求；模型复用 `DEEPSEEK_API_KEY`、`DEEPSEEK_BASE_URL`、`DEEPSEEK_MODEL`，需要直连密钥，不能直接复用 Chat2DB 中保存的凭据。浏览器复用该项目的 `.browsers`。本次未安装或升级依赖。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py data/scenarios/card/fc-card-open-detail.md --limit 1 --browser-backend testerarmy --no-debug --output artifacts/testerarmy/report.json
```

默认 OpenCode＋现成 skill 执行方式可用 `--browser-backend agent-browser`。数据判断、SQL 创建/销毁、Graph 和最终报告契约继续沿用。

项目仍负责：传入原文、提供受控数据工具；以独立进程、预算和证据目录运行测试；核对最终报告身份及逐项覆盖；确认停止后走 SQL 销毁，不恢复整库。e2e 原生报告在每轮 `testerarmy/output/report.json`，控制台在 `testerarmy/console.txt`。

前置条件、操作步骤依赖和预期校验所需的、必须预先存在的业务记录合并后，在浏览器启动前由后台统一创建、验证并返回目标定位信息。所有现场构造的临时输入与负向输入（如未注册邮箱/用户名、无匹配搜索词、无效 token/邀请码、不存在或超范围的 ID、超长文本及非法格式）交由测试 Agent 按原文生成和使用，不为它们提前插入记录。若还需要真实基座、有效 token 或邀请记录等，仍独立准备；无效条件依据实际应用响应核验，不以随机生成代替已查库证明。修改和删除使用本用例专属待测目标对象；测试创建功能时只准备依赖，不提前创建被测实体，页面创建后的记录由既有触发器登记并统一回收。不复用以前残留的业务数据。后台准备失败或数据需求不明时停止，不进入浏览器测试。

不存在放行仅用于负向资源页面；身份托管、密码初始化、API 造数探查、父记录关联、样本查询、数据库与附件清理继续要求本用例归属。测试假账号登录失败通过匿名网页表单执行，不调用宿主登录假用户；页面放行也不代表测试通过，仍须有符合原文的实际证据。

浏览器前置准备作为独立任务执行，与正式测试复用同一个浏览器会话，仅完成登录、导航、展开区域等界面条件，并核对后台提供的目标。缺少业务数据则记录 FAIL，禁止通过页面补造或遍历其他对象替代。完成后进入正式步骤，结束由宿主按登记主键统一回收。

`testerarmy/preparation.json` 单独记录界面准备结果及现场观察；准备失败不执行正式步骤，READY 也不能代替正式预期通过。正式任务只开放 `record_check`，两个阶段均不开放造数工具。后台准备结果见 `data-plan.json`、`setup-execution.json` 及最终 JSON 的 `data_result`。

为兼容逐项预期，配置中注册一个 `record_check` 只读工具：Agent 在预期发生时提交编号、判断与观察，工具保存当时由 e2e 采集的现场树。证据不足的 FAIL 项标为 `confirmed=false`，可以在后续取得证据后补全，旧证据保留为独立文件；已经确认的 PASS/FAIL 不允许覆盖。没有独立编写观察—模型—动作循环。退出码为零但缺项、没有证据或报告身份不符，都不能变成 PASS。逐项判断仍由模型提出，现场证据供复核，不构成独立业务正确性证明。

默认单 worker、不自动重试、关闭回放缓存，避免复用上轮数据或重复业务写入。保留应用运行锁及 origin 代理，不复制或恢复数据库；浏览器通过带代理的专用 Chromium provider 提供给 e2e。超时停止进程树；无法确认停止时保留 DIRTY，不执行冲突清理；封存旧归属后继续独立用例，批次收尾释放调度锁。

Tester Army 的模型用量保留在原生报告中；当前 Python 侧模型汇总不包含这部分，不能用汇总数字比较两种后端成本。业务端到端需原 4gaBoards、其数据库及 Chat2DB 在线。

截图会在前置准备开始/完成、正式操作前后、逐项预期核验时采集，失败运行保留原生失败现场；不截图每次模型调用。`screenshot-index.json` 关联本轮运行身份、原生 PNG、阶段及观察说明，HTML「截图证据」按记录顺序展示阶段注释，可点击原图；逐项核验也链接相应图片。图像二进制不会写入页面结构 JSON 或正式任务参数。原生凭据/像素保护限制截图时会记录原因，报告说明缺失原因；不绕过保护、不用截图失败掩盖业务结果，不回填历史截图。

## agent-browser 后端（默认 OpenCode＋现成 skill）

OpenCode 在前置准备阶段通过原生 skill 工具加载原样复用的 agent-browser SKILL.md，然后读取已安装 CLI 的核心指南；同一用例的正式执行直接接收已核验摘要，不再要求重复加载两次工具。
浏览器在宿主登录后交给该 Agent；它通过 browser_cli 直接调用现有 CLI，自主观察、规划和执行。
浏览器阶段的 Python 只转发已约束的 CLI 参数、采集前置和逐项预期现场证据，最后确认进程/回调/浏览器停止。

`record_preparation` 保存前置准备；以当前页快照确认原文要求的登录/匿名、目标页面和必要界面状态，身份/角色/成员关系结合 `test_data` 交接信息与当前页表现确认即可，仅原文要求或页面有矛盾时针对性核查。条件确认后立即记录 READY，缺少必要前置时记录 FAIL。具体属性、局部 HTML 及网络诊断指引放在正式执行任务中，正式权限预期仍按原步骤实测。宿主收到该工具完成事件及同轮 `step_finish` 后，确认停止执行器并验收已有事件，不再等待额外的纯文本收尾轮。截图、准备结果、技能/指南校验和工具桥关闭仍须确认；`execution.json` 用 `completion=record_preparation` 标识该结束方式，完整日志与用量仍保留。`record_check` 对应原始预期编号，由宿主采集当前截图和文本快照。
原文预期缺项、无有效证据、前置未实际加载 skill/核心指南、正式阶段未通过指南继承校验或执行器未完整返回时，不能判为通过。
浏览器用例由程序依次执行“前置准备”和“正式执行与验收”两个任务，共用同一浏览器会话与用例沙箱。每个阶段独立使用 BROWSER_MAX_TURNS / BROWSER_TIMEOUT（默认各 40 轮、600 秒），因此整个用例的预算上限是两阶段之和；前置未确认 READY 时不启动正式任务。阶段记录保存在 opencode-browser/preparation 与 opencode-browser/execution，交接信息保存在 handoff.json。窗口仍由 --headed / --head 控制。
OpenCode 每个模型步骤的实际用量进入现有阶段统计，未返回字段不估算。

## 按场景造数与清理

OpenCode 根据当前场景自主调用数据库工具探查结构，生成 SQL 候选及浏览器可识别的数据摘要；Chat2DB 仅提供底层数据库 HTTP 接口。数量与业务表由原用例决定。模型输出经 JSON 解析、字段契约和本地 SQL 策略校验，关联与归属由宿主核验；不再通过 Chat2DB 模型生成、格式纠正或执行 SQL。

正式提交前，数据 Agent 最多提出两份候选。正常结束的答复若为空、不是单个对象或字段契约不合法，使用独立的规划输出错误反馈；流截断、工具协议、权限、网络、超时等错误不会误入格式修订。本地 SQL 策略拒绝也会反馈，由模型自行修改候选，程序不代写 SQL。每轮仍使用新会话。

本地校验通过后，原始 INSERT 候选直接交给 `data_control.dry_run_setup`，在异常子事务内调用正式入口 `apply_setup`；不再改写为 RETURNING 或显式登记调用。触发器登记新增记录，预检强制检查延迟约束并计算登记行数增量，再以专用哨兵回滚业务行及账本。候选的非空、类型、唯一键、外键、CHECK 及行数错误可反馈修订；身份、权限、能力、锁和连接问题直接失败。诊断仅返回 SQLSTATE、表/列/约束名及受控解释。

预检通过不代表正式写入已经成功，也不保证序列值回退或外部副作用被撤销。预检在读取登记基线之前获取共享回收锁，并持有至外层事务结束；该锁阻止独占回收，不串行化共享写入，同用例仍依赖生命周期顺序。正式执行不自动重新规划或重复提交。`data-candidate-N.json` 记录 `attempt`、`error_stage`、`status`、`repaired`；`lifecycle.json` 中的 `planning.repaired` 仅表示修订后通过规划与预检，正式执行结果另看 `execution.setup_status`。确定失败保存为 `FAIL`，网络/超时或未验证响应保存为 `UNCERTAIN`，错误码保存在 `setup_error`；状态分类与工作流报告共用。

升级登记机制须在没有活跃测试和批次时运行 `.\.venv\Scripts\python.exe -B -X utf8 -m tools.install_data_control`，安装器会核验预检函数可用。真实数据库回滚测试可设置 `E2E_PREFLIGHT_INTEGRATION=1` 后运行 `python -m unittest tests.test_planning_repair.PostgreSQLPreflightTests -v`；测试只使用自建记录，不调用模型。

造数默认使用已有 public 表、明确列清单的 `INSERT ... VALUES`。同类批量数据允许 `INSERT INTO public.table (columns) SELECT expressions FROM generate_series(1,N) AS g(i)`，其中 `50 <= N <= 2000`；整份候选（含 VALUES）累计最多 5000 行。数量按原用例需要确定，至少 1000 张可准备 1000 或 1001 张，2000 不是默认目标。仅支持原有常量（SELECT 不支持 DEFAULT）、`i`、`i::bigint`、`base+i`、`i*step`、`base+i*step`、`'前缀'||i` / `'前缀'||i::text` 及可选字符串后缀，也支持 `i::text`。整数常量按大小归为 int4/int8，乘加中间结果按 PostgreSQL 类型提升规则检查两端溢出；显式 id 须为正且不重复，优先省略 id 使用表默认值。

`user_account`、`user_prefs`、`attachment` 禁用序列；所有关联列和写入范围限定列保持固定常量。序列变量列以非字面量标记交给现有归属和范围检查，每句仅校验一次代表行，正式执行前仍重新校验，不跨调用缓存；生成行不进入 `created_rows`，不能作为同一候选后续 INSERT 的新建父记录依据，父记录用 VALUES 创建。`expectedSetupRows` 统计全部 INSERT 实际新增行数，序列按 N 累计，并与回滚预检的登记数核对。数据库执行原始紧凑 SQL，统一由 Data Control 按登记主键管理归属和清理，不在业务字段中强制写入 UUID，也不生成 DELETE。禁止其他查询来源、JOIN、WHERE、UNION、任意子查询、未开放函数、修改既有数据、DDL、CTE 和事务控制。无法在此子集内可靠准备时返回失败。

数据阶段和浏览器阶段共用运行锁；不备份或恢复整库。无法确认浏览器停止或 SQL 清理失败时保留 DIRTY 和残留登记。后台和页面新增统一由数据库触发器登记，修改、删除及级联操作受用例归属检查；附件仍按映射存储目录处理，无法确认回收时不宣称 CLEAN。

旧隔离容器及网络的定向删除脚本位于 `../scenarios/e2e_runner/scripts/remove-isolation.ps1`，仅处理本框架标签与名称同时匹配的资源，保留原应用、原数据库、Redis、命名卷及共用镜像。Docker 引擎不可用时脚本明确失败，不能视为已删除。

## 测试数据管控（Data Control）

每轮在 `data_control.runs` 建立运行记录。后台 `apply_setup` 和页面连接身份 Hook 仅设置运行/用例上下文，所有实际新增均由触发器向 `data_control.resources` 登记运行 UUID、创建者 UUID、表名、主键与附件元数据。不再存在后台 INSERT 改写器、固定沙箱逐条显式登记或 Waterline 创建包装器。core 写入在活跃测试期间被保护；migration 和 migration_lock 不纳管。

默认浏览器路径使用已核验的签名请求归属，串行和并行都使用 tagged 运行。旧 owner 封存后，新到达的签名请求由应用 hook 拒绝；不同用例使用独立账号与项目。批次锁用于协调测试批次，DIRTY 残留登记保留，但不会阻止下一批次启动。

使用 PostgreSQL 客户端开启 `ON_ERROR_STOP` 执行 `tools/data_control.sql` 安装或升级登记机制。升级需等现有测试结束，历史登记的创建者回填为原有运行 UUID。

旧版登记 schema 会在同一事务内原地改名，保留运行和资源账本并重建触发器；存在活跃运行或新旧 schema 冲突时拒绝迁移。升级时需同步更新应用 Hook 挂载目录、`DATA_CONTROL_SIGNING_KEY` 并重启应用。

浏览器和回调停止后，按真实外键依赖先清子表再清父表，按登记主键删除当前用例数据；文档结束后清理运行剩余记录。清理连接设置专属清理身份，触发器阻止跨归属级联影响。正常页面删除会将对应账本记录标记为 retired；附件目录信息继续保留供文件回收。成员关系按实际外键及数据库约束核验，不绑定初始看板或列表。

本轮 `data-control.json` 展示根 ID、登记数、删除数、原本已不存在数、按表统计和残留数。数据库归属台账在结束后保留，供复核。清理出错保留 DIRTY 根记录及资源账本，不报告 CLEAN；`scenario-data.json` 的 `quarantined_runs` 与 `case_leases` 记录旧运行和后续用例的新归属，批次正常结束后释放调度锁。

页面新增通过数据库触发器登记，覆盖携带连接归属的 ORM 和原生 SQL 插入；应用 Hook 不包装新增方法。附件路径在 INSERT 时保存到独立账本，即使业务行之后被删除，仍可核验并清理文件。头像和项目背景图的目录历史由 `data_control.media_files` 在本用例记录 INSERT、UPDATE、DELETE 时保存，覆盖换图、清空和删除；历史目录不会随业务 JSON 覆盖而丢失。外部队列、未携带用例身份的连接及数据库之外的副作用仍需独立核验；`CLEAN` / `remaining=0` 的核验范围是账本纳管资源，不代表所有外部副作用已消失。

附件使用 `E2E_ATTACHMENT_ROOT` 指定映射到 Python 宿主的专用存储目录。头像、项目背景图分别配置 `E2E_USER_AVATAR_ROOT`、`E2E_PROJECT_BACKGROUND_ROOT`，或明确配置 `E2E_FILE_STORAGE_CONTAINER`；容器方式仅支持应用已挂载的 `/app/public/user-avatars`、`/app/public/project-background-images`，通过 Docker CLI 在容器内移除账本登记的子目录，需要 Docker 访问权限。只移除本用例登记且未被其他用例或非本用例业务记录引用的目录，拒绝路径穿越和符号链接；不扫描删除整个存储根。缺少配置、挂载不匹配、删除或确认失败会阻止数据库清理并保持 DIRTY。启用前在无活跃运行时执行 `python -m tools.install_data_control`；不能追溯回收升级前未登记的图片，也不涵盖应用在数据库写入失败前产生的未登记孤儿文件。

查看某轮登记：

```sql
SELECT table_name, row_id, details
FROM data_control.resources
WHERE run_id = '对应的轮次 UUID'
ORDER BY table_name, row_id;
```

## OpenCode＋SQL skill

SQL 方案默认由 Python 启动 `opencode run --format json`，要求它实际加载
项目定制的 `chat2db-cli` 技能（`0.2.1-project.4`，位于 `.opencode/skills/chat2db-cli`）。该版本基于上游 0.2.1，仅保留本项目可用的探查命令，已删除安装、Pro/Local、运行时管理及其参考文件。
OpenCode 收到用例和目标数据源后，由 skill 指导它按需列出表、查看表结构和关系键，
然后返回 `setupSql`、`teardownSql` 和浏览器数据摘要。只有本轮确实探查过的表可以用于造数。
现有 SQL 策略、两次候选预算、冻结、
Chat2DB 实际执行及 UUID 残留核验继续生效。两个浏览器后端均使用该入口预先准备的数据。

先安装 OpenCode 并完成 `opencode auth login`。在 `.env` 中可指定：

```dotenv
OPENCODE_MODEL=deepseek/deepseek-flash
OPENCODE_TIMEOUT=180
OPENCODE_EXECUTABLE=opencode
```

模型名应使用本机 `opencode models` 列出的可用名称；未配置时沿用 OpenCode 默认模型。
Windows npm 安装会自动定位实际 `opencode.exe`，避免经 shell 传递用例内容。

SQL 规划和浏览器两阶段通过共用启动入口复用工具依赖。依赖缓存位于 `.runs/opencode-dependencies/`，
按 OpenCode 版本、操作系统/架构和可用的项目依赖锁文件区分；首次初始化由进程锁串行完成，
优先复制项目 `.opencode/` 中已安装且版本匹配的依赖，否则使用本机 npm 安装精确版本的
`@opencode-ai/plugin`（不运行安装脚本）。初始化未完成或校验失败的缓存不会交给用例。
每条用例独立保存 `package.json`、`package-lock.json`，Windows 使用目录联接复用 `node_modules`，
其他平台使用符号链接；链接不可用时复制已安装的依赖。工具、技能、会话和回调凭据仍按用例隔离。
每次启动前校验缓存锁文件、必需包版本及插件入口，缓存损坏时重建；依赖准备计入阶段时间预算。
各 OpenCode 工作目录的 `dependency-runtime.json` 记录版本、缓存命中、复用方式和准备耗时。
缓存不属于用例证据；仅在所有 OpenCode 任务停止后删除整个缓存目录，让下次运行重新初始化。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py data/scenarios/admin/fc-admin-users-pagination.md --limit 1 --no-debug --output artifacts/opencode-sql/report.json
```

SQL 生成统一使用 OpenCode，不再提供生成器切换参数；数据库探查、执行及清理仍使用 Chat2DB 数据源，Chat2DB 不参与 AI 规划。
若本机尚未配置 TesterArmy 依赖，可在同一命令加 `--browser-backend agent-browser` 使用已有后端验证。
`chat2db_cli(args)` 将 `db tables` 和 `db table` 接到项目配置的 Chat2DB HTTP 服务。
SQL 规划不预载固定表结构；OpenCode 自行选择并调用 `db table` 探查目标表和必要依赖。只有实际成功探查过的表会计入 `inspectedTables`，候选不能向未探查的表写入。所有按需探查统一经过下述 basic/enriched 模式。
`CHAT2DB_SCHEMA_MODE=enriched`（默认）使 `db table` 附带真实 `foreign_keys`、带推断依据及歧义标记的 `logical_foreign_keys` 候选、原生枚举合法值 `enum_values`、最多两条 `samples` 和样本观察值 `observed_values`。CHECK 约束保留在 `constraints` 中，不将其猜测为完整枚举；样本观察值也不代表合法值全集。`basic` 保留原有结构、外键和依赖提示，供对照实验使用。
样本仅取当前文档租约和当前用例共同拥有、未回收且满足声明范围的记录，不读历史业务行；缺少用例上下文、表没有可登记的 `id` 或没有本用例记录时返回空样本。bigint/numeric 列以字符串返回，避免精度损失。数据库在传输前限制样本体积：单字段 JSON 表示超过 512 字节、单行超过 2048 字节时，分别返回带 `__sample_omitted__: true` 和 `value_too_large` / `row_too_large` 原因的省略标记。这些标记不是业务字段格式。`observed_values` 仅包含布尔、原生枚举和 type/status/state/role/mode 等短分类值，不重复返回 ID、时间戳及自由文本。
需要按动作类型或其他列继续取样时，在原 `db table` 参数中同时添加 `--sample-column type --sample-value cardCreate`；仅增强模式支持，按已核实列的文本值做相等筛选，仍最多返回两条本用例记录。列名不存在时返回结构化 `UNKNOWN_SAMPLE_COLUMN`，允许模型在同一会话纠正。工具不会替模型补充私有 JSON 协议。
`db table` 仅压缩交给模型的列定义：保留 `name/type/nullable`，省略其他空属性、`identity=NO`、`generated=NEVER`。省略 `default` 表示未声明数据库默认值，其他被省略的可选属性表示 null；显式 SQL 默认表达式、长度、精度及 scale=0 保留。内部完整结构、样本（含 null）、约束／外键和表清单均不改变。
`test-user` 和 `reference-ids` 分别提供测试账号信息和单表最多五行的数字关系键。
`chat2db_cli` 只开放指定目标的只读探查。`version`、`status` 和 `--help` 仍由官方 CLI 提供。
当结构和本用例样本不足以确认应用私有格式时，OpenCode 可自主调用独立的 `api-probe` 工具。`action=catalog` 可带 `resource=card` 或 `resource=list`，只返回对应目录和相关历史；不传则返回全部。参数拒绝错误附带可直接解析的正确 JSON 调用示例，示例 ID 需替换为本用例真实 ID；由模型选择操作和次数，宿主不因样本为空自动探查，也不提供活动 JSON 模板。创建时 `id` 为本用例父列表／看板 ID，修改／删除时为目标 ID，`values` 仅接受目录中的字段；卡片跨列表移动需提供本用例 `listId` 和 `position`。
API 探查使用当前用例沙箱身份，宿主私下注入认证和 `dataControlOwner`，先核验 Hook 与数据库身份、目标和引用归属，再调用正常业务接口。仅开放当前用例模式，旧显式资源范围模式拒绝写入探查；不允许任意 URL、请求头、凭据、上传或外部动作。现有 Hook 在事务内登记新增记录。模型默认只收到目标 ID／存在状态、新增登记及精简格式字段（如 `type/scope/data`），不返回完整 API 响应、全量前后快照或 session 登记；完整证据仍保存在本地 `api-probe.json`。只删除包装层无意义的空字段，业务 JSON `data` 的 null、空对象及嵌套结构原样保留。样本沿用上述体积限制，不保证覆盖全部 UPDATE、DELETE 或外部副作用。
探查会真实改变本用例数据，产生的记录留到统一清理；模型须将其计入最终场景数量，不能重复造数或删除后续测试需要的基座。`expectedSetupRows` 仍仅统计后续 SQL 的实际新增行（含序列生成行）。活动格式在 `new_records` 中直接返回；仅需更多详情时才用 `action=observe` 加 `table`、`id`，`catalog` 返回精简历史摘要。收到 `PROBE_UNCERTAIN` 后必须停止所有工具调用，立即输出 `{"status":"FAIL","reason":"具体失败原因"}`；宿主仍拒绝未确认状态下的 READY 方案，跨规划修订有效。每用例最多 12 次写入探查，规划工具合计仍最多 40 次调用，所有探查资源复用现有用例登记和清理机制。
本机便携 CLI 位于 `.tools/chat2db/0.2.1/chat2db.exe`；其他位置可用
`CHAT2DB_CLI_EXECUTABLE` 指定。项目技能的上游来源为
https://github.com/OtterMind/Chat2DB-CLI/tree/v0.2.1/skill 。
按需探查使用 HTTP 服务，独立于桌面 CLI 运行时。探查证据不足时返回 FAIL。

每个候选先在独立数据库阶段运行，只注册 `chat2db_cli` 和 `api-probe`，不注册浏览器工具或技能。只有真实表结构、约束和样本仍无法确认 SQL 所需的具体数量、枚举或配置阈值，且确需页面证据时，Agent 才能返回 `NEED_BROWSER`，说明非空 `reason`、`missing_fact`、`browser_goal` 和 `inspected_tables`。表名必须属于宿主实际成功探查的表；前端校验提示、跳转、样式和被测交互不构成升级依据。评估模块契约不变。
宿主最多升级一次：在 `opencode-<id>/browser/` 开启浏览器阶段，传入第一阶段实际工具证据，复用同一个数据库工具、API 探查对象和用例归属，不重复造数；最终仍只接受 READY/FAIL。第二阶段须加载 `chat2db-cli`、`agent-browser` 技能，并通过 `browser_cli args=["skills","get","core"]` 读取规划指南。第一阶段的时间、40 次工具调用及 24 个模型步骤预算都不会因升级重置；未确认的 API 写入会阻止升级及后续工具调用。
规划期读取指南只运行 CLI 的指南命令，不启动 Chrome 或登录；完整实时 core 原文及 SHA-256 保存在 `core-guide.json` 和技能溯源中，模型只收到约 700 字的规划用法摘要。首次页面命令才以本用例账号启动浏览器，有目标看板时直接导航该目标，不再先打开首页；初始目标和后续导航均核对站点及对象归属。

浏览器前置准备读取真实 CLI core 指南并保留完整 `core-guide.json`，模型收到 `tools/opencode_browser/core_guide.txt` 的正式操作摘要；原文和摘要分别保留 SHA-256，规划摘要仍独立保持只读规则。同一用例的前置经校验 READY 且工具桥确认关闭后，正式任务核对运行/用例身份、skill 原文件与副本、已留证原文和摘要 hash，将摘要直接内嵌到新任务中；`execution/guide-provenance.json` 记录继承来源与 hash，不伪装成正式阶段重新加载，不跨用例复用。文件改变或缺少已验证前置时拒绝启动正式执行。两阶段仍各有独立预算，正式执行先观察页面取得新引用。`get html` 在规划与正式阶段均先将完整 CLI 输出及 SHA-256 保存为 `html-*.json`，返回 `evidence_ref`、`total_chars`、`truncated` 和不超过 `min(BROWSER_SNAPSHOT_CHARS, 6000)` 字符的正文；超限附加 `guidance` 提示缩小局部选择器，或用单个属性/文本继续查证。截断不证明目标不存在，证据路径供人工复核而非开放任意文件读取。快照及 `network request <id>` 的原有返回预算保持不变。

正式执行可用 `browser_cli args=["download","<触发下载的目标>"]` 替代导出步骤的那一次点击；路径固定在当前用例证据目录 `downloads/`。宿主在浏览器启动时设置下载目录，通过原生 click 触发一次真实下载并等待完成文件；这避开已安装 agent-browser 0.39.1 原生 download 的 Windows 路径取消问题，保留浏览器实际保存的文件名。回执包含扩展名、字节数、文本预览或 ZIP/TGZ/TAR.GZ 文件名列表；原件和摘要通过 file_ref/evidence_ref 关联到正式检查。摘要最多 min(BROWSER_SNAPSHOT_CHARS,6000) 字符，文本和归档扫描上限 8 MiB、归档列表最多 1000 项；归档仅列名、不解包。仅完整扫描时返回精确行数，CSV 数据行数按逻辑记录统计；超限、编码不支持或归档损坏会明确标记，较大文件的 SHA-256 不作伪造。下载失败后依据现场留证，不自动重做触发动作。准备和数据规划阶段保持原有权限。

宿主页面留证优先使用 snapshot -c；仅快照命令返回 BROWSER_COMMAND_FAILED 时，以必需的 URL 和非空截图降级留证，并补充可用的标题及原局部选择器（未指定时为 header）文本。observation-XXX.txt 和准备/验收回执明确包含 snapshot_unavailable、snapshot_error、observation_method 与 fallback_text；局部摘要上限为 min(BROWSER_SNAPSHOT_CHARS,6000)，不会冒充完整无障碍快照或生成元素引用。标题/局部文本缺失可留痕，启动错误、命令超时、URL/截图失败仍报错；来源门禁和原始验收标准保持。正式动作可用明确 CSS、find text、get title/get count 继续核查。
规划和正式执行共用网络列表投影：`network requests`（可带 `--filter`）只返回请求 ID、方法、状态、URL 和资源类型，保留失败及截断状态，移除 lifecycle 和请求级详情字段；完整原文留在 `network-requests-*.json` 并返回 `evidence_ref`。`network request <id>` 仍返回完整请求响应详情。未知列表结构明确报错，不能将其静默变为空列表。禁止网络拦截、响应模拟、任意脚本或读取认证存储；当前显示条数不能直接当分页上限。
浏览器证据仍在 `opencode-<id>/browser-probe/`，含 CLI 记录和截图，保持既有断点恢复路径。两阶段各自保存事件、执行结果和技能溯源，根目录保存合并事件及阶段摘要；每个模型请求只统计一次。探查浏览器及回调必须确认停止后才能继续造数或数据回收。正式测试继续使用独立会话和阶段预算，按原始步骤重新执行和验收，不计入规划探查结果。
未加载 skill、事件错误、输出不完整、JSON 或字段不合法时不会执行候选 SQL；但此前主动调用 API 探查可能已创建本用例数据，仍须走统一清理。超时终止本次进程树。API 探查结果未确认时也禁止继续执行候选 SQL。
当前安装的应用存在卡片删除故障：删除卡片后写删除活动触发 `fk_action_card` 外键错误，接口返回 HTTP 500。工具返回该错误及可核实的前后变化，封锁继续写入，不将它伪装成成功的删除样本；本次不修改业务表或应用源码。
`evidence/<run>/opencode-<id>/` 保存公开事件、候选、执行诊断和 skill-provenance.json，
后者区分项目版本与上游来源／版本，记录实际技能内容 SHA256 和加载结果；运行目录副本及实际加载内容均须与执行前哈希一致。不保存私有推理。临时账号规则始终用三行提供，覆盖本用例归属、多操作人、密码及权限／偏好准备，不按场景条件裁剪。
OpenCode 返回的每个模型步骤用量计入现有统计；未提供的字段不估算。配置在 OpenCode 本机的
模型认证供它自身使用，不会放进 SQL 输入或报告。

## 产物和目录

用例结果、逐项验收和 Graph State 统一使用 `PASS` / `FAIL`。预期不满足、条件不足、工具调用失败及收尾未完成均记为 `FAIL`，具体原因保存在执行结论和阶段记录中。成功退出码为 0，失败为 1。清理状态为 `DIRTY` 时保留标记和残留证据，后续独立用例及其他 Worker 继续；DIRTY 不等同于调度暂停。

完整结果位于 `report.json`、`report.html` 和每轮 `state.json`。`acceptance-plan.json` 保存原文验收项和检查方法；`browser-trace.json` 保存决策、动作与观察；`observation-*.txt/.png` 是工具证据；`browser-checks.json` 保存原文结果及补充检查；`browser-cleanup.json` 保存停止状态及直接模式说明。

| 路径 | 职责 |
| --- | --- |
| `main.py`、`cli.py`、`runtime/document_run.py` | 命令行、批量调度与共用逐用例执行 |
| `config.py`、`.env.example` | 模型、工具和预算配置 |
| `schemas.py`、`contracts/` | 公共数据模型、浏览器验收与 SQL 数据方案契约 |
| `workflow/graph.py`、`workflow/nodes/` | Graph 路由与输入、评估、测试、清理、报告节点 |
| `workflow/data_lifecycle.py`、`workflow/data_request.py` | 后台数据准备、配对 SQL 登记和完整需求组装 |
| `workflow/scenario_data.py` | 文档沙箱租约、逐用例清理与 DIRTY 隔离 |
| `tools/scenario_evaluator.py` | 场景评估模块：可执行性评估与只读候选计划 |
| `tools/browser_session.py`、`tools/browser_evidence.py` | 浏览器会话、登录、观察和收尾 |
| `tools/opencode_browser.py`、`tools/testerarmy_browser.py` | 两种成熟浏览器执行器的适配 |
| `tools/tool_bridge.py`、`tools/opencode_tool_bridge.py` | 本地 HTTP 传输与 OpenCode 共用工具协议 |
| `tools/direct_environment.py` | 应用配置、Chat2DB 连接与数据库元数据 |
| `tools/case_data_queries.py` | 用例归属行数、父记录校验与参考记录查询 |
| `tools/board_queries.py` | 看板候选及成员分配查询，供场景规划和运行时核验使用 |
| `runtime/run_resources.py` | 应用锁、并行批次与 Data Control 资源生命周期 |
| `tools/direct_data.py`、`tools/sql_policy.py` | 数据方案、执行与结果核验，以及受支持的 SQL 子集 |
| `parsers/`、`runtime/`、`prompts/` | 原文解析、报告与运行记录、提示词 |

依赖方向：`main → runtime/assembly → workflow → tools`；`schemas` 和 `contracts` 提供双方共用的格式与校验，工具适配器不依赖 Graph 节点。数据准备由 Graph 调用 `workflow/data_lifecycle.py`；文档作用域持有沙箱租约，用例负责自身数据准备，收尾由归属账本回收。SQL 生成器负责候选，`DirectDataAgent` 负责现有校验、执行和清理，不再套一层纯转发的 DataAgent。

单进程与并行入口均使用逐用例沙箱；并行入口按独立账号分配文档，由执行器逐条准备前置目标数据、执行和清理。

流程图导出：`.\.venv\Scripts\python.exe -B -X utf8 -m workflow.export_graph`。

## 耗时与 Token 统计

每条用例执行都会记录开始/结束时间、运行耗时、各阶段耗时和模型接口请求用量，关闭 `--debug` 后仍然有效，不增加模型调用。单条证据目录的 `metrics.json` 保存统计；JSON 报告中的用例 `metrics`、场景 `metrics` 和顶层 `metrics` 分别提供明细及汇总，HTML 的概览和“耗时与模型用量”区域显示对应统计。控制台结束时输出总耗时和已记录 Token。

输入、输出、缓存命中/未命中分别累计，缓存 Token 已包含在输入中，不重复加到总数。重试和失败请求计入请求次数；模型没有返回 usage 时明确计为“未返回用量”，只有部分字段时计为“部分字段用量”。统计不估算价格，也不估算未返回的 Token。总耗时统计截至报告生成前；场景耗时为其用例执行耗时合计。

`runtime/metrics.py`、HTTP 用量采集和图节点计时是正式统计逻辑，移除临时 DEBUG_TRACE 时应保留。

## DEBUG_TRACE 调试输出（临时）

正式浏览器阶段使用条件式工具引导：已有观察显示操作无进展时，按缺口检查元素属性或局部 HTML，不机械地反复查询 URL、快照和网络，也不反复提交相同输入。合理等待和针对性核查后及时按事实记录验收；原文多组输入须逐组留证。`browser_cli` 描述同步说明局部 DOM/属性及网络精简列表、单条完整详情的用法。

正式浏览器执行器实时增量读取 OpenCode 的 `step_start` 事件统计真实模型轮数，前置准备和正式执行分别清零；40 轮预算下，在第 28、35 轮且仍有未记录项时，通过工具回执或报错提示剩余轮数，优先调用对应记录工具留证。stdout 使用系统临时文件及独立读句柄，不与 `communicate()` 竞争读取管道，保留完整输出、取消时的部分日志及具体原因。自上次成功记录准备/验收结果或切换身份以来，每累计 10 次 `get`、`snapshot`、`is`、`network` 只读探查附加一次通用自省提醒，改变选择器、输出或插入点击不会清零；该计数不声称业务没有进展，也不自动中止或判定 PASS/FAIL。原精确参数/输出 hash 重复检测已删除。阶段剩余时间不足 20% 时仍提醒收尾，按预算 5% 的时间间隔限频。已确认预期应及时逐项记录，禁止为诊断而执行原文未授权的逆向操作或替换输入；原文要求的多次切换、多组输入仍正常执行。提醒不改权限和验收标准，也不保证模型一定在轮数上限前结束。

详细调试默认开启。每个节点输出输入状态、状态更新、耗时和真实的下一步分支；模型调用输出 System Prompt、输入、最终回复及结构化判断；浏览器输出命令、真实反馈和观察；数据阶段输出 SQL 候选的程序校验、实际创建行数、残留与恢复检查。异常保留代码调用栈，不记录局部变量。模型部分展示返回的判断依据、公开决策摘要，不采集私有思考字段或流式思考事件。

```powershell
# 关闭详细调试，保留正常进度、业务证据和 HTML 结果报告
.\.venv\Scripts\python.exe -B -X utf8 main.py --limit 1 --no-debug --output artifacts/run/report.json

# 默认开启，也可显式指定 --debug
.\.venv\Scripts\python.exe -B -X utf8 main.py --limit 1 --debug --output artifacts/debug/report.json
```

每条用例的 `evidence/<运行目录>/debug-trace.jsonl` 是独立诊断时间线，可按 `seq`、`stage`、`kind`、`request_id` 追踪请求与回复。控制台使用 `[DEBUG_TRACE]` 前缀；详细信息较多，PowerShell 可用 `*> artifacts/console-debug.log` 保存控制台输出（先创建目标目录）。不记录认证命令参数、标准输入、HTTP 认证头、数据库连接配置及数据库备份正文；不再统一替换凭据和密钥字段。诊断文件写入失败时停用该记录器，业务收尾继续。

`report.html` 是离线可打开的报告，提供结果概览、实际流程、逐项验收、证据、可筛选的调试时间线和折叠详情。报告会展示对应代码位置，便于从记录定位到实现。历史运行只有已有的浏览器记录时，明确标注缺失的 Prompt 和时间，不补造数据。证据链接指向本轮产物；分享报告时请一并保留相对位置一致的证据目录。

交付时推荐先用 `--no-debug` 关闭。若要删除临时输出，搜索 `DEBUG_TRACE`：移除 `runtime/debug_trace.py`，恢复 `workflow/graph.py` 的直接节点/路由注册，去掉 runner/services 的 trace 句柄、CLI 开关和 `main.py` 提示，以及 agents、tools、nodes 中带标记的诊断调用及 import；`runtime/report.py` 中的轨迹索引可随之移除。保留正常业务证据和 HTML 报告。删除后须编译并核验正常执行及清理分支。

JSON 解析使用固定版本 `json-repair==0.64.2`，已写入依赖与锁文件。修复后的结果仍需通过字段契约和 SQL 校验。

格式纠正前必须确认关键字段位于唯一根对象；嵌套字段不能搬到根层。纠正过程拒绝重复键（含 Unicode 转义同名键）、空白/缺失原因、关键字段和数据摘要的值或嵌套类型变化。原有合法 JSON 不经过该纠正分支。
# 用例数据生命周期验证

以下检查使用真实应用 API 和数据库，禁止调用模型：

```powershell
$env:E2E_CASE_DATA_INTEGRATION='1'
.\.venv\Scripts\python.exe -B -X utf8 -m unittest tests.test_case_data_lifecycle -v
```

检查创建、删除、修改使用不同沙箱，核验账本清理以及数据库归属保护；证据写入系统临时目录的 `case-data-smoke-*/summary.json`。业务接口结果与清理结果分别记录，业务操作失败不会因数据已回收而记为通过。

# OpenCode + 现成 agent-browser skill

默认浏览器后端现在由 OpenCode 加载项目中的现成 `agent-browser` skill，并读取已安装 CLI 的 `skills get core` 指南。
该 SKILL.md 原样来自已安装的 agent-browser skill；Python 负责登录、CLI 参数转发、逐项现场证据和收尾，观察与决策循环由 OpenCode 执行。
`--browser-backend agent-browser` 选择此实现；`--browser-backend testerarmy` 继续选择原生 TesterArmy 后端。

```powershell
.\.venv\Scripts\python.exe main.py data/scenarios/admin/fc-admin-users-pagination.md --limit 3 --headed
```

每个用例的 `opencode-browser/skill-provenance.json` 保存 skill 的 SHA-256、原生加载结果和核心指南摘要；`events.json` 保存公开工具执行记录。
前置准备和每项原文预期都有框架现场采集的截图与文本证据；只返回“通过”不会被采纳。
数据生成、逐用例前置目标数据准备、SQL 校验及最终清理继续使用已有链路。


测试使用系统临时目录，不在项目目录保存临时副本或数据库导出。仓库中的 SQL 仅用于数据库迁移；文档运行记录位于报告的 `document_run` 字段。


## 完整用例断点与恢复

每份文档按原文顺序保存已结束的 `PASS`／`FAIL` 用例；单条失败会记录原因并继续后续用例，汇总退出码仍为失败。
清理为 `CLEAN` 或 `NOT_REQUIRED` 时直接推进断点；清理未完成时，须先封存旧归属并成功切换到新沙箱，保留旧用例回收清单后继续。无法确认隔离、进程崩溃或手动中断时保留未完成用例，不恢复内部步骤。并行 Worker 逐条持久化自己的已结束前缀，父进程中断也不依赖最后一次总报告。

首次运行可指定固定报告位置：

```powershell
.\.venv\Scripts\python.exe main.py data --output artifacts/run/report.json
```

恢复同一次运行：

```powershell
.\.venv\Scripts\python.exe main.py data --resume artifacts/run/report.json
```

并行运行时保留相同的输入与账号池参数，并加回 `--workers N`。报告旁的 `report.checkpoints/` 保存断点；即使总报告尚未生成，只要该目录存在也可恢复。已结束的用例沿用原 `PASS`／`FAIL` 结果，未完成用例换新运行 ID 从头执行；恢复前仍须清理保留的旧归属资源。原文哈希变化、数据库身份不一致、旧任务仍持有文件锁或清理失败时，停止恢复，不提前释放应用锁或启动重跑。整个恢复过程不调用模型；模型只用于实际重跑的用例。

恢复会先封存中断归属、停止记录中的浏览器会话，再清理已登记数据和文件；全部核验通过后才释放旧运行/批次锁。旧失败记录保留用于审计。此能力适用于本版本新生成的断点，不把旧报告中的过程快照作为步骤级恢复依据。携带连接归属的页面新增已接入数据库触发器同事务登记；脱离请求上下文的任务、文件及外部服务副作用仍需独立核验，不能把账本清理成功解释为所有副作用均已覆盖。

页面登记的无模型集成检查（仅操作本次自建数据，覆盖用户/偏好/列表/会话/操作记录、登记失败回滚和断点恢复清理）：

```powershell
$env:E2E_BROWSER_REGISTRY_INTEGRATION='1'
.\.venv\Scripts\python.exe -B -X utf8 -m unittest tests.test_browser_trigger_capture -v
```
