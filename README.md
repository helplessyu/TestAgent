# TestAgent

基于 LangGraph 的 Web 端到端测试系统。从 Markdown 用例中识别前置条件，由数据 Agent 准备测试记录，浏览器 Agent 操作页面并核验预期结果。

[示例场景](data/scenarios) · [工作流定义](workflow/graph.py) · [测试](tests)

## 工作流程

```mermaid
flowchart LR
    A[场景评估] --> B[工具能力检查]
    B --> C[数据准备与 SQL 预检]
    C --> D[浏览器执行与验收]
    D --> E[清理与报告]
```

## 环境配置

以下命令在仓库根目录的 PowerShell 中执行。需要 Python 3.10+、Node.js 和已安装的 OpenCode CLI。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.lock
npm install -g agent-browser
agent-browser install
opencode auth login
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

示例使用 4gaBoards 和 PostgreSQL。按 [.env.example](.env.example) 配置 DeepSeek、OpenCode、Chat2DB 数据源及应用测试账号。

在 4gaBoards 服务端加载 [Data Control Hook](tools/4gaboards_data_control_hook/index.js)，两端配置相同的 `DATA_CONTROL_SIGNING_KEY`，重启应用。

> 仅在独立测试库运行。首次部署或升级时，确认没有活跃任务，再执行下列命令安装数据管理表和触发器。实际测试会调用模型并写入数据库。

```powershell
python -m tools.install_data_control
```

## 运行示例

以[关闭卡片详情页](data/scenarios/card/fc-card-close-detail.md)为例，先生成场景计划，或直接执行第一条用例。两条命令可独立运行。

```powershell
$case = "data/scenarios/card/fc-card-close-detail.md"
python main.py $case --plan-only --output artifacts/plan.json
python main.py $case --limit 1 --no-debug --output artifacts/run/report.json
```

查看 `artifacts/run/report.json` 中的用例结果与清理状态。若清理状态为 `DIRTY`，保留断点和证据，核查残留后再运行。

| 参数 | 用途 |
| --- | --- |
| `--headed` | 显示浏览器窗口 |
| `--workers N` | 限制并行处理的场景文档数 |
| `--resume artifacts/run/report.json` | 从已有报告对应的断点恢复 |

运行 `python main.py --help` 查看完整参数。请勿公开本地凭据、调试轨迹或原始报告。
