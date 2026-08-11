# GameDev Agent Workbench

GameDev Agent Workbench（游戏研发智能体工作台）是一个面向 Godot 4.x 2D 研发流程的 Agent 产品。它把“理解需求、检索项目、制定计划、人工批准、调用真实工具、修改代码、引擎验证与测试、评测和报告”组织成可恢复、可审计的工程闭环。

## 当前状态

项目处于 **M1.2：Python 后端骨架完成**。

当前已经具备最小 FastAPI 应用、环境配置加载、JSON 结构化启停日志、`GET /health` 健康检查和 HTTP 集成测试。尚未接入前端、数据库、Redis、模型、Agent、Runner 或 Godot 工具。

Windows 本地开发命令：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\python.exe -m uvicorn apps.api.main:app --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m mypy --strict apps\api src\gamedev_agent tests\integration
```

可选配置以 `.env.example` 为模板；默认输出 JSON 应用日志。引擎边界仍以 `Docs/ADR_001_GODOT_2D_P0.md` 为准。

## 下一任务

下一步是 **M1.3：React 前端骨架**，目标只展示后端在线或离线状态，不提前实现 Agent 任务页面。
