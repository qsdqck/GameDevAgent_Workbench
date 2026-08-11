# ADR-001：P0 游戏引擎迁移为 Godot 4.x 2D

> 状态：已接受
> 决策日期：2026-08-11
> 生效范围：M1.1 及后续全部 P0 里程碑
> 替代方案：Unreal Engine 5.x＋C++＋Windows Runner

## 1. 决策

GameDev Agent Workbench 的 P0 验证引擎改为：

- Godot 4.x 稳定版本；
- 2D 游戏；
- GDScript 作为核心玩法规则语言；
- `.tscn` 场景和 `.tres` 资源作为可审查的文本工程文件；
- 《潮汐叠岛》（TideStack）继续作为旗舰验证项目；
- 原 `Windows Runner` 改名为跨平台 `Engine Runner`；
- P0 在开发者当前 Windows 环境完成验证，但 Runner 协议、工具契约和领域模型不得依赖 Windows；
- Godot 的精确版本、可执行文件哈希和导出模板版本在最小 Fixture 建立时冻结。

P0 不同时实现 Godot 与 Unreal 两套引擎适配器。Unreal 适配器只保留为 P1 候选，不进入首版完成门。

## 2. 为什么修改

产品的核心验证目标是：

```text
真实工具调用
→ 多步任务
→ 上下文持久化
→ RAG
→ 安全批准
→ 真实修改
→ 引擎验证与测试
→ Eval 和监控
→ Docker 部署
```

UE 5 C++ 能覆盖这些能力，但会把个人项目的大量时间消耗在引擎安装、C++ 编译、Windows 专用工具链和大型 Fixture 上。Godot 2D 能保留同一 Agent 闭环，同时降低非核心交付风险。

Godot 的官方文档明确说明：

- TSCN 是主要可读的文本场景格式，适合版本控制；
- Godot 支持 Headless 运行、命令行脚本和命令行导出；
- GDScript 适合原型、MVP 和追求交付速度的项目。

参考：

- <https://docs.godotengine.org/en/4.6/engine_details/file_formats/tscn.html>
- <https://docs.godotengine.org/en/latest/tutorials/editor/command_line_tutorial.html>
- <https://docs.godotengine.org/en/stable/about/faq.html>

## 3. 保留的产品能力

以下能力与引擎无关，设计保持不变：

- Python、FastAPI、PostgreSQL、Redis 和 Docker 后端；
- `RunEngine` 显式状态机；
- `ModelGateway`、`ProjectKnowledge`、`ToolExecutor`、`RunEvaluator`；
- Plan、Approval Scope、Checkpoint、幂等键和 Outbox；
- Agent Worktree、Git Diff、Artifact 和 Trace；
- RAG、Context Engineering、Eval、监控和失败恢复；
- Runner 主动拉取、Lease、心跳、取消、对账和结果回传；
- 模型不能执行任意 Shell。

## 4. 必须迁移的引擎能力

| 原 UE 设计 | Godot P0 设计 |
|---|---|
| UE 5.x C++ 项目 | Godot 4.x 2D GDScript 项目 |
| `.cpp`、`.h`、`.Build.cs` | `.gd`、`.tscn`、`.tres`、`project.godot` |
| C++ 符号索引 | GDScript 类、函数、信号和场景节点索引 |
| UnrealBuildTool | Godot Headless 项目导入与解析验证 |
| UE Automation Test | 注册的 GDScript 测试 Harness |
| Win64 构建目标 | 白名单导出 Preset |
| Unreal Commandlet | 注册的 Godot 脚本或编辑器自动化 |
| Windows Runner | 跨平台 Engine Runner |
| UE 编译错误 | GDScript 解析、场景加载、测试和导出错误 |
| C++/蓝图职责边界 | GDScript/场景/资源职责边界 |

## 5. P0 工具决策

Godot 工具只接受结构化参数：

- `godot.project.validate@1.0`：Headless 导入、脚本解析和项目加载验证；
- `godot.test.list@1.0`：读取项目注册的测试清单；
- `godot.test.run@1.0`：通过固定 Harness 执行指定测试 ID；
- `godot.export@1.0`：使用白名单 Preset 生成可运行 Artifact；
- 文件和 Git 工具继续由通用工具层提供。

P1 才考虑注册的场景冒烟、截图和编辑器自动化脚本。模型仍然不能提交任意 GDScript 作为工具直接执行。

## 6. P0 文件边界

允许在批准范围内修改：

- `.gd`；
- `.tscn`；
- `.tres`；
- `project.godot`；
- `.cfg`、`.json`、`.csv`、`.md`、`.txt`、`.yaml`、`.yml`；
- 项目自有的测试脚本和测试清单。

默认禁止修改：

- `.godot/` 导入缓存；
- `.import` 与生成目录；
- 二进制 `.res`、`.scn`；
- 图片、音频、字体和其他二进制资产；
- 导出产物；
- 引擎可执行文件、导出模板和插件二进制；
- 工作区外任何路径。

## 7. 旗舰任务保持不变的业务目标

《潮汐叠岛》调整为 Godot 2D 潮汐生存/制作游戏。旗舰任务仍然是：

> 实现“暴潮期间暂停指定配方计时，潮位恢复后继续计时”的最小功能切片；不修改 UI 和美术；补充自动测试；通过 Godot 项目验证、目标测试和白名单导出。

因此可以沿用原需求、失败恢复和验收思路，同时把技术证据替换为：

- GDScript 和 `.tscn`/`.tres` Diff；
- Godot Headless 日志；
- 测试 Harness JSON 报告；
- 导出 Artifact；
- 固定 Revision 上的重复 Eval。

## 8. 求职能力影响

强化：

- Coding Agent 对真实文本工程的检索、修改和验证；
- 跨平台 Runner、Headless 自动化和 CI；
- 更容易形成完整可复现的产品证据；
- 对 Agent 后端、LLM 应用、工具平台和 AI 全栈岗位的匹配。

弱化：

- UE 5、C++、UnrealBuildTool 和 Automation Test 专属关键词；
- 大型商业引擎工具链经验。

边界：在 Godot P0 真实完成前，不得声称已经实现 Godot Agent；UE 能力只能表述为被替换的设计方案或未来适配方向。

## 9. M1.1 迁移完成条件

只有满足以下条件，M1.1 的 Godot 修订才完成：

1. README、产品、架构、工具、评测、开发流程和岗位证据全部使用同一 Godot P0 决策；
2. `apps/windows_runner` 改为 `apps/engine_runner`；
3. 不再存在 P0 `ue.*` 工具、UE Fixture、UE Gate 或 Windows 专用 Runner 要求；
4. 所有 Godot 工具都有权限、超时、幂等、结果和 Artifact 设计；
5. L4 使用最小 Godot Fixture，L5 使用《潮汐叠岛》Godot 固定 Revision；
6. 文档明确 Godot 能力仍处于 C1“已设计”；
7. 全仓一致性检查和双轴审查通过；
8. 修改以独立提交进入主分支，工作区干净。

## 10. 后续实现顺序

迁移完成后继续原 M1.2，不提前安装依赖：

1. M1.2 Python/FastAPI 后端骨架；
2. 并行准备最小 Godot Fixture 设计；
3. M2 确定性 `RunEngine`；
4. M3 Godot 项目 RAG；
5. M4 真实模型计划与批准；
6. M5 通用文件和 Git 工具；
7. M6 Engine Runner；
8. M7 Godot 验证、测试和导出闭环；
9. M8 诊断与恢复；
10. M9 Eval 与监控；
11. M10 《潮汐叠岛》旗舰交付。
