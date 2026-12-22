# TestAgent

面向 Web 端到端测试的多智能体数据生成与调度系统。数据 Agent 为 Markdown 场景生成配套的准备与清理 SQL。浏览器执行端按资源依赖派发任务，避免并发用例相互干扰。

[示例场景](data/scenarios) · [运行参考](docs/reference.md) · [测试](tests)

## 工作流程

| 阶段 | 输入与输出 |
| --- | --- |
| `preprocess` | 分析场景与共享条件，生成 SQL 并回滚预检，保存私有计划 |
| `serve` | 读取计划，提供本机资源服务，按租约准备和清理数据 |
| `execute` | 申请资源，调度浏览器 Agent，记录操作证据与断言结果 |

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

示例使用 4gaBoards 和 PostgreSQL。按 [.env.example](.env.example) 配置 DeepSeek、OpenCode、Chat2DB 数据源及应用测试账号。设置 `E2E_PLATFORM=4gaboards` 启用内置适配器。

在 4gaBoards 服务端加载 [Data Control Hook](tools/4gaboards_data_control_hook/index.js)，两端配置相同的 `DATA_CONTROL_SIGNING_KEY`，重启应用。

> 仅在独立测试库运行。首次部署或升级时，确认没有活跃任务，再执行下列命令安装数据管理表和触发器。实际测试会调用模型并写入数据库。

```powershell
python -m tools.install_data_control
```

## 运行示例

在终端 A 中预处理[关闭卡片详情页](data/scenarios/card/fc-card-close-detail.md)的第一条用例，随后保持资源服务运行。

```powershell
python main.py preprocess data/scenarios/card/fc-card-close-detail.md --limit 1 --output artifacts/preprocess
python main.py serve artifacts/preprocess/preprocess-plan.json --port 8765
```

在仓库根目录打开终端 B，执行浏览器测试。

```powershell
.\.venv\Scripts\python.exe main.py execute artifacts/preprocess/resource-service/connection.json --workers 1 --output artifacts/run/report.json
```

查看 `artifacts/run/report.md` 与 `report.json`，分别核对用例结果和清理状态。若出现 `DIRTY`，保留租约和证据并核查残留。确认清理完成后，在终端 A 按 Ctrl+C 停止服务。

批量实验可将输入换成场景目录，用 `--max-group-size` 控制预处理共享组规模，用 `--workers` 控制浏览器并发数。详见[运行参考](docs/reference.md)。私有计划、连接令牌和原始报告请勿公开。
