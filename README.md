# GameDev Agent Workbench

GameDev Agent Workbench（游戏研发智能体工作台）是一个面向 Godot 4.x 2D 研发流程的 Agent 产品。它把“理解需求、检索项目、制定计划、人工批准、调用真实工具、修改代码、引擎验证与测试、评测和报告”组织成可恢复、可审计的工程闭环。

## 当前状态

项目处于 **M1.1：仓库、目录骨架与 Godot 2D 引擎决策修订完成**。

当前仓库只包含产品与工程设计文档、顶层目录和基础版本控制规则。Runner 目录已经迁移为跨平台 `apps/engine_runner`。尚未安装依赖，也没有实现 Web、后端、Agent、Runner 或 Godot 工具代码。

当前阶段没有应用运行命令。仓库基线使用以下只读命令验证：

```powershell
git status --short
git diff --check
```

引擎迁移决策见 `Docs/ADR_001_GODOT_2D_P0.md`。

## 下一任务

下一步是 **M1.2：Python 后端骨架**，目标仅为建立最小 FastAPI 应用、配置加载、结构化日志、健康检查和测试入口。
