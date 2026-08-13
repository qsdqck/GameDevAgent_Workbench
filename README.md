# GameDev Agent Workbench

GameDev Agent Workbench（游戏研发智能体工作台）是一个面向 Godot 4.x 2D 研发流程的 Agent 产品。它把“理解需求、检索项目、制定计划、人工批准、调用真实工具、修改代码、引擎验证与测试、评测和报告”组织成可恢复、可审计的工程闭环。

## 当前状态

项目处于 **M1 收尾：M1.5 基础质量门已实现；M1.4 容器运行验收仍待 Docker 环境**。

当前已经具备 PostgreSQL 18 与 Redis 8 的 Docker Compose 配置、容器健康检查、后端真实连接探针，以及显示接口、数据库和缓存明细的中文 React 状态页。仓库现在通过一个跨平台命令统一执行 Python 格式、代码规范、严格类型检查、后端测试和前端类型检查/测试/构建，并提供复用同一命令的最小 GitHub Actions 工作流。

后端只执行 `SELECT 1` 与 `PING`，尚未创建业务表或接入模型、Agent、Worker、Runner 和 Godot 工具。本机当前未安装 Docker，因此 Compose 声明已通过自动测试，真实容器启动证据仍待补充；GitHub Actions 配置也需在远端首次运行后才能形成 CI 运行证据。

Windows 本地开发命令：

```powershell
# 首次配置本地基础设施
Copy-Item .env.example .env
docker compose --env-file .env -f deploy\docker-compose.yml up -d --wait

# 安装后端与前端开发依赖
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
cd apps\web
npm.cmd ci
cd ..\..

# 从仓库根目录执行完整质量门
.\.venv\Scripts\python.exe scripts\quality.py

# 终端一：后端
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000

# 终端二：前端（从仓库根目录进入）
cd apps\web
npm.cmd run dev
```

前端开发服务器把 `/health` 转发至 `http://127.0.0.1:8000`。完整的启动、状态检查和停止方式见 `deploy/README.md`。默认输出 JSON 应用日志；引擎边界仍以 `Docs/ADR_001_GODOT_2D_P0.md` 为准。

## 下一任务

Docker 环境可用后先补齐 **M1.4 真实容器验收**，并在 GitHub 上取得首次质量工作流通过记录；关闭 M1 Gate 后进入 **M2.1：冻结领域类型**。
