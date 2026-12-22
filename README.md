# TestAgent

**面向 Web 端到端测试的多智能体测试数据生成与执行系统**

TestAgent 从 Markdown 测试用例中提取前置条件，生成配套的数据准备与清理 SQL，并在浏览器中执行用例。项目研究两个问题：如何将自然语言描述的业务条件转化为可验证的数据库状态，以及多个用例如何在共享测试环境中复用数据并避免相互干扰。

以 [关闭卡片详情页](data/scenarios/card/fc-card-close-detail.md) 为例，点击关闭按钮是待测操作。执行前，用户需要有权访问目标看板，看板中需要存在一张卡片，且详情页已经打开。数据 Agent 负责准备关联记录，浏览器 Agent 负责进入目标页面、执行操作并记录断言结果。资源服务跟踪本次运行创建的数据，在浏览器停止后核验清理结果。

[运行示例](#运行示例) · [实验与评估](#实验与评估) · [运行参考](docs/reference.md) · [场景集](data/scenarios)

## 方法概览

```mermaid
flowchart LR
    A[Markdown 用例] --> B[场景分析与分组]
    B --> C[数据 Agent]
    C --> D[SQL 回滚预检]
    D --> E[私有计划]
    E --> F[资源服务]
    F <-->|申请租约与清理| G[浏览器执行端]
    F <-->|准备与清理| H[(PostgreSQL)]
    G --> I[浏览器 Agent]
    I --> J[Web 应用]
    J --> H
    G --> K[报告与证据]
```

| 阶段 | 主要操作 | 输出 |
| --- | --- | --- |
| `preprocess` | 顺序分析场景，识别可共享的父对象和需隔离的记录，分配 ID，生成并预检成对 SQL | 包含 SQL、资源范围与预检证据的私有计划 |
| `serve` | 校验计划与数据库结构，检查资源冲突，为单篇文档或共享组执行数据准备和清理 | 本机资源 API、租约及清理记录 |
| `execute` | 按依赖与资源可用性派发任务，调用浏览器 Agent 完成页面准备和逐项验收 | JSON、Markdown 报告与执行证据 |

并行发生在浏览器执行阶段。共享组可以复用获准共享的父对象，例如同一看板，但各文档保留独立的浏览器身份与专属数据。资源冲突时，执行端等待可用租约。组内全部浏览器停止后，资源服务统一清理。

## 安装与验证

以下命令在 Windows PowerShell 和仓库根目录下执行。Python 版本要求为 3.10 或更高。仅检查命令行和运行默认测试时，可跳过外部服务配置。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe -B -X utf8 main.py --help
.\.venv\Scripts\python.exe -B -X utf8 -m unittest discover -s tests -q
```

默认测试使用模拟依赖。需要真实应用、数据库或浏览器的集成测试由各测试模块显式启用。完整运行会调用模型并访问目标数据库。

### 离线读取示例

在虚拟环境中运行以下 Python 代码即可检查输入格式，无需启动外部服务。每篇文档可以包含多条用例，解析器按功能点编码和用例顺序生成标识。

```python
from pathlib import Path
from parsers.markdown_parser import read_scenario

doc = read_scenario(Path("data/scenarios/card/fc-card-close-detail.md"))
print(doc.scenario_id, len(doc.cases), doc.cases[0].case_id)
```

当前示例输出为 `fc-card-close-detail 8 fc-card-close-detail#1`。后文的 `--limit 1` 只选取其中第一条用例。

## 实验环境

本仓库提供 [4gaBoards 适配器](adapters/fourgaboards) 和 [示例场景](data/scenarios)。复现下文的浏览器实验需要自行部署 4gaBoards、PostgreSQL 和可访问该数据库的 Chat2DB 服务。默认的 `generic` 模式支持数据库规划和资源服务，其他应用的登录、页面探查与文件清理需要相应的平台适配器。

> **请使用独立的测试环境。** 安装程序会创建或更新 `data_control` 管理结构和业务表触发器。预处理会进行数据库探查、回滚预检，并可能临时创建探查账号和数据。正式执行会提交写入。用例、表结构及页面文本可能发送给配置的模型服务。

### 配置外部工具

安装 OpenCode CLI 并完成模型认证。内置浏览器执行端还需要 Node.js、npm 和 agent-browser。

```powershell
opencode auth login
npm install -g agent-browser
agent-browser install
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

参照 [.env.example](.env.example) 填写本地配置。进程环境变量优先于项目根目录的 `.env`。

| 配置项 | 用途 |
| --- | --- |
| `DEEPSEEK_API_KEY`、`DEEPSEEK_MODEL` | 场景分析与文档规划 |
| `OPENCODE_EXECUTABLE`、`OPENCODE_MODEL` | 数据 Agent 与浏览器 Agent 的执行程序和模型。模型留空时使用 OpenCode 的默认配置 |
| `CHAT2DB_BASE_URL`、`CHAT2DB_DATASOURCE_ID`、`CHAT2DB_DATABASE_NAME` | 数据库接口与目标测试库。按部署方式配置令牌或 Cookie，确认数据源与应用连接同一数据库 |
| `E2E_PLATFORM`、`E2E_BASE_URL`、`E2E_USERNAME`、`E2E_PASSWORD` | 本示例使用 `4gaboards`，填写应用地址与测试账号 |
| `DATA_CONTROL_SIGNING_KEY` | 运行端与应用 Hook 共用的签名密钥，格式为 64 位十六进制字符串 |

### 启用数据归属跟踪

1. 将 [Data Control Hook](tools/4gaboards_data_control_hook/index.js) 加载到 4gaBoards 的 Sails 服务中。为应用进程和 TestAgent 配置相同的签名密钥，重启应用，使协议版本 4 生效。
2. 确认目标库为测试库且没有活跃测试运行。首次部署或升级数据策略时执行以下命令，检查输出中的策略版本为 4。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m tools.install_data_control
```

当前数据库执行支持 `public` 模式中以非空、单列唯一的 `bigint id` 标识记录的普通表。涉及附件、头像或背景图片的场景还需映射专用存储目录，详见[文件与数据保护](docs/reference.md#文件与数据保护)。

## 运行示例

以下示例只运行一条用例。首次运行请使用空的输出目录。两个终端都应位于仓库根目录，并使用相同的平台及数据库配置。

### 1. 生成并检查计划

在终端 A 执行以下命令。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py preprocess data/scenarios/card/fc-card-close-detail.md --limit 1 --output artifacts/preprocess
.\.venv\Scripts\python.exe -B -X utf8 -m tools.review_report artifacts/preprocess/preprocess-plan.json
```

检查 `artifacts/preprocess/review-report.md` 中的目标记录、SQL 和预检结果。资源服务只加载状态为 `PLANNED` 的文档。若目标场景规划失败，先查看失败原因，再决定是否重新规划。

### 2. 启动资源服务

在终端 A 启动服务并保持进程运行。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py serve artifacts/preprocess/preprocess-plan.json --port 8765
```

服务只监听 `127.0.0.1`。默认在计划旁的 `resource-service/` 目录生成 `connection.json`，其中包含本机服务地址和访问令牌。

### 3. 执行并核验结果

在终端 B 执行以下命令。需要观察页面操作时可追加 `--headed`。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py execute artifacts/preprocess/resource-service/connection.json --workers 1 --output artifacts/stage-four/report.json
```

先查看 `artifacts/stage-four/report.md` 中的操作记录和预期结果，再检查清理状态。自动分析可读取同目录下的 `report.json`。确认没有活跃租约或待处理的残留后，在终端 A 按 Ctrl+C 停止服务。

| 清理状态 | 解读 |
| --- | --- |
| `CLEAN` | 已确认清理完成或准备事务已回滚。用例本身仍可能失败 |
| `DIRTY` | 无法确认浏览器停止、数据清理或文件清理。保留服务状态、租约 ID 和证据，核查后再重试 |
| `NOT_REQUIRED` | 该任务无需清理，例如因资源冲突未执行。统计时单独记录 |

私有计划、连接文件、报告及浏览器证据可能包含 SQL、访问凭据或应用数据。请勿公开原始运行产物。数据库只会自动清理已登记的写入，异步页面操作的归属仍需核验。

## 实验与评估

### 检查跨文档冲突

将单文件输入替换为目录，可以分析多个场景对同一资源的访问。以下命令生成 `conflicts.json` 后退出，仍会调用模型并执行数据库预检。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 main.py preprocess data/scenarios/card --conflict-report --output artifacts/card-conflicts
```

检查报告的 `complete` 字段。规划失败的文档不参与冲突对计算，缺少冲突记录不能证明所有场景都能并行运行。

### 对照实验建议

| 研究问题 | 控制变量与设置 | 建议记录 |
| --- | --- | --- |
| 共享数据准备能否减少重复工作？ | 固定场景集和数据库初始状态，分别以 `--max-group-size 1` 和 `--max-group-size 5` 重新预处理，使用独立输出目录 | 实际分组、规划成功文档数、预处理耗时 |
| 增加执行并发度能否缩短总耗时？ | 使用同一批多文档计划，确认前一轮清理完成后，分别以 `--workers 1` 和 `--workers 2` 执行 | 总耗时、资源等待、通过与失败用例数、未执行数、清理异常数 |

记录代码提交、输入文件与顺序、应用和数据库版本、模型标识、工具版本及参数。每轮使用独立的报告路径，保留执行时间线。模型输出和页面时序可能变化，建议重复运行并报告波动范围。预处理失败、浏览器断言失败和清理异常应分别统计。

## 代码与文档

| 路径 | 内容 |
| --- | --- |
| [data/scenarios/](data/scenarios) · [parsers/](parsers) | Markdown 场景及解析逻辑 |
| [prompts/](prompts) · [workflow/](workflow) | 模型提示词、场景规划、共享分组与影响范围分析 |
| [runtime/](runtime) | 资源服务、租约管理、执行调度与浏览器适配 |
| [adapters/](adapters) · [tools/](tools) | 应用适配、数据库安装工具、浏览器工具与报告生成 |
| [tests/](tests) | 测试与集成验证 |
| [运行参考](docs/reference.md) | 断点续跑、冲突判定、资源 API、目标字段和异常处理 |
