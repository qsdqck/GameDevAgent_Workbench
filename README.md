# GameDev Agent Workbench

[中文](#中文) · [English](#english)

[![Quality Gate](https://github.com/qsdqck/GameDevAgent_Workbench/actions/workflows/quality.yml/badge.svg)](https://github.com/qsdqck/GameDevAgent_Workbench/actions/workflows/quality.yml)

## 中文

### 产品目标

GameDev Agent Workbench（游戏研发智能体工作台）面向版本化游戏工程，把需求理解、项目检索、计划审批、真实工具调用、代码修改、验证测试、失败恢复与质量评测组织成可持久化、可恢复、可审计的单 Agent 研发闭环。

### Agent 核心能力

- **需求与上下文工程**：读取任务、工程文档与代码，形成带来源的项目上下文；
- **多步任务编排**：使用显式状态机执行计划、审批、工具、验证与完成 Gate；
- **人工审批**：任何写入操作必须绑定计划版本与批准范围；
- **真实工具调用**：通过注册工具执行项目检查、文本修改、测试与引擎验证，不开放任意 Shell；
- **上下文持久化与恢复**：保存 Run、Step、Checkpoint、事件与 Artifact，服务重启后可继续；
- **RAG 与可追溯引用**：检索项目知识，并在计划与结论中保留证据来源；
- **评测与监控**：记录日志、延迟、错误、成本和 Eval Gate，判断任务是否真正完成；
- **安全工程边界**：使用工作区隔离、路径白名单、幂等键、超时与人工 Gate 控制副作用。

以上是完整产品目标。当前仓库仍按里程碑逐步实现，未完成能力不会被标记为已交付。

### 当前状态

项目已完成 **M2.1**：M1 本地基础设施、统一质量 Gate 与首次 GitHub Actions 运行均已通过，Run 领域类型和 JSON 序列化契约也已冻结。

当前已实现：

- FastAPI 健康接口与结构化 JSON 日志；
- PostgreSQL 18.4、Redis 8.8.1 Docker Compose、本机绑定和真实只读连接探针；
- 中文 React 基础设施状态页；
- Ruff、严格 mypy、pytest、前端类型检查、组件测试与生产构建的统一质量命令；
- 复用同一质量命令的 GitHub Actions 工作流。
- 不可变的 Task、Run、Step、Approval、Evidence、Budget 与 Tool Outcome 领域类型，以及 `RunSnapshot` JSON 往返。

当前尚未实现模型调用、RAG、Agent 状态机、Worker、Engine Runner 和受控研发工具。后端目前只对 PostgreSQL 执行 `SELECT 1`、对 Redis 执行 `PING`，不创建业务数据。

### 本地验证

```powershell
# 启动 PostgreSQL 与 Redis
Copy-Item .env.example .env
docker compose --env-file .env -f deploy\docker-compose.yml up -d --wait

# 安装后端与前端依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Push-Location apps\web
npm.cmd ci
Pop-Location

# 执行完整质量 Gate
.\.venv\Scripts\python.exe scripts\quality.py

# 分别启动 API 与 Web 开发服务器
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
Push-Location apps\web
npm.cmd run dev
```

详细的基础设施命令见 [`deploy/README.md`](deploy/README.md)，产品与 Agent 设计见 [`Docs/`](Docs/)。

### 下一步

进入 **M2.2：创建 Project、Task、Run、Step 与 Outbox 的最小数据库迁移**。

---

## English

### Product goal

GameDev Agent Workbench turns requirement understanding, project retrieval, plan approval, real tool execution, code changes, validation, recovery, and evaluation into a persistent, resumable, and auditable single-agent development loop for version-controlled game projects.

### Core Agent capabilities

- **Requirements and context engineering**: read tasks, project documentation, and code to build source-backed context;
- **Multi-step orchestration**: drive planning, approval, tools, validation, and completion gates through an explicit state machine;
- **Human approval**: bind every write operation to an approved plan version and scope;
- **Real tool execution**: run registered project inspection, text editing, testing, and engine validation tools without exposing an arbitrary shell;
- **Persistence and recovery**: store runs, steps, checkpoints, events, and artifacts so work can resume after a restart;
- **RAG with traceable citations**: retrieve project knowledge and retain evidence sources in plans and conclusions;
- **Evaluation and observability**: capture logs, latency, errors, cost, and evaluation gates to determine whether a task is actually complete;
- **Safety boundaries**: control side effects with isolated workspaces, path allowlists, idempotency keys, timeouts, and human gates.

These are the target capabilities of the complete product. The repository implements them milestone by milestone and does not present unfinished capabilities as delivered.

### Current status

The project has completed **M2.1**: the M1 local infrastructure, unified quality gate, and first GitHub Actions run have passed, and the Run domain types and JSON serialization contract are now frozen.

Implemented today:

- a FastAPI health endpoint with structured JSON logging;
- PostgreSQL 18.4 and Redis 8.8.1 through Docker Compose, loopback-only ports, and real read-only connection probes;
- a Chinese React infrastructure status page;
- one cross-platform quality command covering Ruff, strict mypy, pytest, frontend type checking, component tests, and production builds;
- a GitHub Actions workflow that reuses the same quality command.
- immutable Task, Run, Step, Approval, Evidence, Budget, and Tool Outcome domain types with `RunSnapshot` JSON round trips.

Model calls, RAG, the Agent state machine, workers, the Engine Runner, and controlled development tools are not implemented yet. The backend currently runs only `SELECT 1` against PostgreSQL and `PING` against Redis and creates no business data.

### Local verification

```powershell
# Start PostgreSQL and Redis
Copy-Item .env.example .env
docker compose --env-file .env -f deploy\docker-compose.yml up -d --wait

# Install backend and frontend dependencies
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
Push-Location apps\web
npm.cmd ci
Pop-Location

# Run the complete quality gate
.\.venv\Scripts\python.exe scripts\quality.py

# Start the API and Web development servers in separate terminals
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
Push-Location apps\web
npm.cmd run dev
```

See [`deploy/README.md`](deploy/README.md) for infrastructure commands and [`Docs/`](Docs/) for the product and Agent design.

### Next milestone

Begin **M2.2: create the minimal database migration for Project, Task, Run, Step, and Outbox**.
