# GameDev Agent Workbench

GameDev Agent Workbench（游戏研发智能体工作台）是一个面向 Godot 4.x 2D 研发流程的 Agent 产品。它把“理解需求、检索项目、制定计划、人工批准、调用真实工具、修改代码、引擎验证与测试、评测和报告”组织成可恢复、可审计的工程闭环。

## 当前状态

项目处于 **M1.3：React 前端骨架完成**。

当前已经具备最小 FastAPI 应用、环境配置加载、JSON 结构化启停日志、`GET /health` 健康检查，以及只显示“正在检查 / 后端在线 / 后端离线”的 React 页面。后端和前端均有自动测试，前端已通过严格类型检查、生产构建和真实浏览器在线/离线验收。尚未接入数据库、Redis、模型、Agent、Runner 或 Godot 工具。

Windows 本地开发命令：

```powershell
# 终端一：后端
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m mypy --strict apps\api src\gamedev_agent tests\integration
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000

# 终端二：前端（从仓库根目录进入）
cd apps\web
npm.cmd install
npm.cmd run check
npm.cmd run dev
```

前端开发服务器把 `/health` 转发至 `http://127.0.0.1:8000`。可选后端配置以 `.env.example` 为模板；默认输出 JSON 应用日志。引擎边界仍以 `Docs/ADR_001_GODOT_2D_P0.md` 为准。

## 下一任务

下一步是 **M1.4：PostgreSQL 与 Redis**，目标使用 Docker Compose 建立数据库、缓存和健康检查，不提前实现 Run 或 Agent 业务逻辑。
