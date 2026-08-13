# GameDev Agent Workbench 岗位能力与需求证据

> 文档版本：0.7
> 依据：用户在项目规划阶段提供的 4 个独立 AI Agent / Coding Agent 岗位截图样本；匿名化提取见 3.2
> 当前项目阶段：M1 与 M2.1 已完成；真实容器、本地/远端质量门及 Run 领域类型均已验证，下一步 M2.2
> 用途：说明本项目对应哪些岗位技术，以及如何证明求职者能够发现需求并满足需求

Godot 2D 引擎迁移决策见 `ADR_001_GODOT_2D_P0.md`。

---

## 1. 结论

这个项目与目标岗位的匹配度很高，尤其适合以下方向：

1. AI Agent 后端开发；
2. LLM 应用工程；
3. Agent 平台或基础设施开发；
4. Coding Agent / AI 开发者工具；
5. AI 产品全栈开发；
6. 游戏研发工具与 Godot Headless 自动化。

它最终可以同时展示三类能力：

- **后端工程能力**：Python Web、PostgreSQL、Redis、异步任务、Docker、日志监控和远程 Runner；
- **Agent 工程能力**：LLM 调用、结构化输出、Tool Calling、Workflow、Context Engineering、RAG、Checkpoint、Eval 和人工审批；
- **产品交付能力**：从岗位和用户场景发现问题，收敛 P0，定义验收，再以真实《潮汐叠岛》任务证明需求得到满足。

但必须诚实区分当前状态：

> 目前项目能够展示“岗位分析、问题定义、范围收敛和工程设计过程”，但这些产品判断仍是待用户验证的假设，不能表述为已经证明需求成立。只有补充用户验证，并完成 M7 的真实工具闭环、M9 的评测发布门和 M10 的旗舰任务后，才能形成完整求职证据。

---

## 2. 证据成熟度

所有岗位能力使用统一成熟度，避免把计划写成已经实现：

| 等级 | 名称 | 判定标准 |
|---|---|---|
| C0 | 已识别 | 已从岗位或用户问题中识别需求，但没有产品方案 |
| C1 | 已设计 | 有明确接口、数据流、限制和验收设计 |
| C2 | 已实现 | 已有可运行代码，但未完成完整验证 |
| C3 | 已验证 | 有自动测试、工具结果或真实环境证据 |
| C4 | 已演示 | 可以通过稳定脚本向第三方重复展示 |

更新规则：

- 文档不能把能力从 C1 提升到 C2；
- 代码存在但没有运行证据，最高为 C2；
- 模型声称“成功”不能提升为 C3；
- C3 必须有测试、ToolCall、日志、Diff、导出 Artifact，或独立用户验证记录；
- C4 必须有固定输入、演示步骤和可重复结果；
- 每次提升成熟度都记录 Commit 和证据位置。

这里使用 `C`（Capability）前缀，专门表示岗位能力证据成熟度；`EVALS.md` 中的 L0～L5 仍表示评测层级，两者不得混用。

---

## 3. 当前真实状态

### 3.1 M2.1 能力状态

截至 M2.1 当前实现：

| 能力 | 当前等级 | 已有证据 |
|---|---:|---|
| 从岗位样本提炼共性技术需求 | C1 | 已完成样本提取和技术映射，尚未由招聘方验证 |
| 用户问题和产品机会定义 | C1 | `PRODUCT_SPEC.md` 第 2 章，属于待验证假设 |
| 目标用户与 JTBD | C1 | `PRODUCT_SPEC.md` 第 4 章，尚无访谈或观察证据 |
| P0/P1/P2 范围收敛 | C1 | `PRODUCT_SPEC.md` 第 3、6、8 章，尚未经过用户试用验证 |
| Agent 架构和状态机设计 | C1 | `AGENT_DESIGN.md` |
| 工具和 Engine Runner 设计 | C1 | `TOOL_PIPELINE.md` |
| Eval 与发布门设计 | C1 | `EVALS.md` |
| AI 协作开发路线 | C1 | `DEVELOPMENT_WORKFLOW.md` |
| Git 工程基线 | C3 | 根提交 `33c7573`，提交后工作区干净 |
| Python/FastAPI 后端 | C3 | FastAPI 可运行代码、环境配置、JSON 启停日志、HTTP 200、pytest 和严格 mypy 结果；仅限健康切片 |
| TypeScript/React 前端 | C3 | 中文三服务状态页、4 个组件行为测试、严格类型检查、生产构建、真实浏览器降级态截图和零浏览器错误；仅限健康切片 |
| PostgreSQL/Redis | C3 | PostgreSQL 18.4 与 Redis 8.8.1 容器均为 `running/healthy`；应用层 `/health` 返回两者真实连接正常，健康态中文页面与零浏览器错误已留存 |
| 统一质量门 | C3 | 跨平台命令依次执行 Ruff 格式/规范、严格 mypy、9 个 Python 测试和前端类型/4 个测试/生产构建，本地完整运行通过 |
| GitHub Actions CI | C3 | 首次运行 [`31663235037`](https://github.com/qsdqck/GameDevAgent_Workbench/actions/runs/31663235037) 在提交 `c9a0a2a` 上通过，远端复用本地统一质量命令 |
| Run 领域类型与序列化 | C3 | `TaskType`、`RunStatus`、`ToolOutcome`、不可变 `RunSnapshot` 与六个摘要值对象；4 个行为测试覆盖精确枚举、JSON 往返、空白 Run、不可变性及时区拒绝 |
| LLM、RAG、Tool Calling | C1 | 已设计，尚未实现 |
| Engine Runner 与 Godot 工具 | C1 | 已设计，尚未实现 |
| Eval 运行结果 | C1 | 已定义 Case，尚无 Eval Result |
| 《潮汐叠岛》旗舰闭环 | C1 | 已定义任务，尚无真实 Godot Artifact |

当前可以对外表达：

> 完成了一个面向 Godot 2D 研发 Agent 的产品发现、范围定义、架构、工具安全和评测体系设计，并建立了可执行的增量开发路线。

> 完成了可本地启动和自动验证的 FastAPI 后端基础切片，但尚未实现 Agent 业务能力。

> 完成了可显示后端在线/离线状态的 React 前端基础切片，并通过自动测试和真实浏览器验证，但尚未实现任务、审批或时间线页面。

> 完成了 PostgreSQL、Redis 的本地 Compose 配置和只读连接探针，并将接口、数据库、缓存状态汇总到中文界面；真实容器健康检查、应用连接、自动测试、健康/降级页面与浏览器零错误均已验证。

> 建立了本地与 CI 共用的仓库质量入口，覆盖 Python 格式、规范、严格类型、测试和前端构建；本地与首次 GitHub Actions 运行均已验证。

> 冻结了 Run 聚合的调用者投影与 JSON 契约，明确区分 Task、Run、Step、Plan、Approval、Checkpoint、Evidence 和 Artifact；当前只完成类型与序列化，尚未实现状态迁移或数据库持久化。

当前不能对外表达：

> 已经开发了可运行的生产级游戏研发 Agent。

### 3.2 岗位样本与结论来源追踪

原始输入是用户在项目规划对话中提供的招聘截图。为避免保存招聘者、平台账号等非必要信息，仓库只冻结匿名化需求摘录，不收录原始图片；因此本表可以审计“如何从样本形成项目决策”，但不能替代招聘方访谈或外部岗位验证。

| 样本 ID | 匿名岗位方向 | 样本中的明确要求摘录 | 对本项目的直接影响 |
|---|---|---|---|
| JD-01 | 游戏 AI Agent 工程 | Python/Go/C++、Web 后端、MySQL/MongoDB/Redis、异步任务、消息队列、Docker/Linux/CI/CD；LLM、工具调用、多轮对话；Agent 运行框架、Eval、日志监控 | 形成后端服务、持久化、队列、容器部署、真实工具与可观测性证据路线 |
| JD-02 | AI Agent 研发与内容工作流 | Python/Go/JavaScript；Agent/Tool/Workflow 架构；端到端模块交付；多模态内容生产 | 保留显式 Workflow 和端到端交付要求；多模态不进入 P0 |
| JD-03 | Agent 应用与 Context Engineering | Python/Java/Go、Web 框架；RAG、工具生态、Agent 流程、评估系统、上下文工程；高并发、多场景稳定性 | 形成 RAG、Context、Eval、幂等、恢复和稳定性验证路线 |
| JD-04 | 游戏 Coding Agent / AI 全栈 | 上下文管理、工具调用、代码检索、流式交互、任务执行链路和效果评估；Git、终端、文件编辑、代码索引、知识库；JavaScript/TypeScript、React | 形成 Coding Agent 工具面、独立 Worktree、检索、任务时间线和审批 UI 路线 |

结论来源继续拆分如下，防止把岗位要求、既有工作流和产品假设混为一谈：

| 结论 | 来源类型 | 来源 ID / 位置 | 当前证据边界 |
|---|---|---|---|
| 真实工具调用、RAG、Context、Eval 和监控是岗位共性 | 岗位样本归纳 | JD-01～JD-04 | 已完成样本内归纳，未代表整个招聘市场 |
| Python Web、数据库、缓存、异步任务和 Docker 是主要后端证据 | 岗位样本归纳 | JD-01、JD-03、JD-04 | Python Web、数据库、缓存与 Docker 健康切片已验证；异步任务尚未实现 |
| AI FOR GAME 仍需人工搬运上下文、日志和工具结果 | 既有开发流程回顾 | `PRODUCT_SPEC.md` 第 2 章 | 项目团队观察，尚无外部用户观察 |
| 单人 Godot 2D 开发者是首个用户 | 产品假设 | `PRODUCT_SPEC.md` 第 4 章 | 待访谈和原型试用验证 |
| P0 采用单 Agent、文本工程文件和人工审批 | 产品与安全决策 | `PRODUCT_SPEC.md` 第 6、8 章 | 已设计，待实现和行为验证 |
| Docker 后端与跨平台 Engine Runner 分离 | 架构决策 | `ADR_001_GODOT_2D_P0.md`、`AGENT_DESIGN.md`、`TOOL_PIPELINE.md` | 已设计，待部署验证 |
| 《潮汐叠岛》能代表旗舰研发闭环 | 演示假设 | `PRODUCT_SPEC.md` 第 16 章 | 待 M10 真实任务和第三方复现 |

---

## 4. 与岗位共性后端技术栈的对应

| 岗位技术 | 项目中的落点 | 最终证明方式 | 里程碑 | 当前等级 |
|---|---|---|---:|---:|
| Python | Agent 后端、领域模块、Worker、Runner | 源码、类型检查、pytest | M1.2 起 | C3（基础切片） |
| Web 后端 | FastAPI、任务和 Run 接口 | 健康检查、HTTP 集成测试、接口文档 | M1.2/M2 | C3（仅健康检查） |
| PostgreSQL | Run、Plan、Approval、Checkpoint、Eval 权威状态 | 数据迁移、事务和恢复测试 | M1.4/M2 | C3（真实容器与只读探针） |
| Redis | 队列、Lease、缓存、事件通知 | 集成测试、故障恢复记录 | M1.4/M6 | C3（真实容器与只读探针） |
| 异步任务 | 索引、模型调用、Runner Job、Godot 导入/测试/导出 | Job 轨迹、超时、取消和重试测试 | M2/M6 | C1 |
| 数据结构与状态建模 | Run 聚合、状态机、幂等键、Approval Scope | L0 行为 Suite | M2 | C3（M2.1 类型契约）/C1（状态机） |
| API 与服务设计 | 小型 `RunEngine` 接口和 HTTP 适配器 | 契约测试、端到端 Run | M2/M4 | C1 |
| Git 工程 | 状态、Diff、Worktree、受控提交 | Git Artifact、安全用例 | M1/M5/M6 | C1 |
| Docker | Web、API、Worker、PostgreSQL、Redis | 干净环境启动和健康检查 | M1.4/M9 | C3（PostgreSQL/Redis 本地切片） |
| CI/CD | 自动执行静态检查、测试和 Eval Gate | CI 记录与发布门报告 | M1.5/M9 | C3（首次 GitHub Actions 通过） |
| 日志与监控 | JSON 日志、Trace、指标和 Run 时间线 | Trace、Dashboard、故障定位演示 | M2/M9 | C1 |
| 高并发与稳定性 | Lease、乐观并发、Job 幂等、长任务隔离 | 并发、断连和恢复测试 | M2/M8/M9 | C1 |
| 前端 | TypeScript、React、任务与审批页面 | 页面、组件测试、端到端演示 | M1.3 起 | C3（仅健康状态切片） |
| 跨平台开发环境集成 | Engine Runner、Godot Headless 和进程控制 | Runner 契约、真实验证、测试和导出 | M6/M7 | C1 |

### 4.1 对岗位最有价值的后端证据

后端岗位不会因为项目“调用了大模型”就认可工程能力。最有说服力的是：

- 状态由 PostgreSQL 管理，而不是只存在内存或聊天上下文；
- 状态变化与 Outbox 事件同事务提交；
- 同一项目只有一个写入型 Run；
- Runner Job 使用 Lease、心跳和对账；
- 副作用工具使用幂等键；
- 服务重启后不重复应用补丁或 Godot 验证/导出 Job；
- Godot 导入、测试和导出不阻塞 Web；
- 所有失败有结构化错误和完整 Artifact。

这些能力完成后，可以证明求职者不只是会写接口，还能设计可靠的异步系统。

---

## 5. 与岗位共性 Agent 技术栈的对应

| 岗位技术 | 项目中的落点 | 最终证明方式 | 里程碑 | 当前等级 |
|---|---|---|---:|---:|
| LLM 调用工程 | `ModelGateway` 与提供方适配器 | 结构化输出、超时、Token 和费用记录 | M4 | C1 |
| Prompt Engineering | 需求解析、计划、诊断和报告 Prompt | Prompt 版本与 Eval 对比 | M4/M8/M9 | C1 |
| Structured Output | `ParsedTask`、`PlanDraft`、`Diagnosis` | Schema 有效率与错误恢复 | M4 | C1 |
| Tool Calling | `ToolExecutor` 和版本化工具 Schema | ToolCall Trace、契约和安全测试 | M5～M7 | C1 |
| Agent Workflow | `RunEngine` 显式状态机 | 状态轨迹和行为测试 | M2 | C1 |
| 多步任务 | 检索、计划、批准、修改、引擎验证、测试、导出和评测 | 完整 Run Trace | M7 | C1 |
| Context Engineering | 系统、项目、Task、Step 四层上下文 | EvidenceBundle、Token 预算和裁剪结果 | M3/M4 | C1 |
| RAG | 路径、符号、全文和向量混合检索 | Recall@K、Citation Validity | M3/M9 | C1 |
| 长期记忆 | Run/Task/Project 三层记忆 | 来源、版本、冲突和恢复测试 | M2/M3/M8 | C1 |
| Human-in-the-loop | Plan 版本和 Approval Scope | 批准前写入为 0 的安全 Gate | M2/M4/M5 | C1 |
| Agent Eval | L0～L5、黄金 Case、Baseline 和发布门 | Eval Report | M9 | C1 |
| Agent 可观测性 | Model、Retrieval、ToolCall、Step Trace | 监控页面与失败归因 | M9 | C1 |
| 失败诊断 | 第一根因、最小修复、有限重试 | Godot 验证失败修复演示 | M8 | C1 |
| Checkpoint | 状态快照、幂等和 Runner 对账 | 中断恢复演示 | M8 | C1 |
| Coding Agent 工具 | 文件、Git、项目验证、测试、导出、日志 | 真实 Diff、验证/Test/Export Artifact | M5～M7 | C1 |
| 安全工具生态 | 白名单、相对路径、风险等级、禁止 Shell | Prompt Injection 和越界 Suite | M5/M6/M9 | C1 |

### 5.1 项目比普通聊天机器人更强的地方

普通作品通常只展示：

```text
用户输入 → LLM 回答
```

本项目最终展示：

```text
用户需求
→ 项目 RAG
→ 结构化计划
→ 人工 Approval
→ 受控 Tool Calling
→ 独立 Worktree
→ 真实 Godot 项目验证、测试与导出
→ 失败诊断和恢复
→ Eval Gate
→ 可追溯报告
```

按开发路线完成并产生相应证据后，它将覆盖岗位描述中的 Agent、Tool、Workflow、Context、RAG、Eval、日志监控和工程部署，而不是只覆盖模型接口调用。

---

## 6. 与 Coding Agent 岗位的对应

Coding Agent 岗位特别关注代码理解、代码生成、任务规划、自动修改、调试、代码审查和研发工具。对应关系如下：

| Coding Agent 能力 | 本项目设计落点（尚未实现） |
|---|---|
| 代码理解 | GDScript 类/函数/信号、场景节点、路径、全文与语义检索 |
| 代码生成 | 受批准计划约束的 Unified Diff |
| 任务规划 | 带 Evidence、路径、工具和验证的 `Plan` |
| 自动修改 | `fs.apply_patch`，哈希和范围校验 |
| 调试辅助 | 解析 GDScript、场景、资源或导出的第一处根因 |
| 代码审查 | Git Diff、计划/实际范围比较和人工 Gate |
| Git 操作 | Status、Diff、Log、可选本地 Commit |
| 终端执行 | 不开放任意终端，改为注册的 Godot 验证、测试和导出工具 |
| 文件编辑 | Agent Worktree 中的受控文本修改 |
| 代码索引 | 路径、符号、全文、向量混合检索 |
| 流式交互 | Run Event 和日志增量展示 |
| 任务执行链路 | `RunEngine` 状态机 |
| 效果评估 | Eval Dataset、Baseline 和 Gate |

“不开放任意终端”不是能力缺失，而是产品安全设计：路线完成后，底层将通过注册工具真实调用 Godot 验证、测试和导出进程，模型只能选择结构化工具。

---

## 7. 与游戏 Agent 岗位的对应

目标岗位中还出现了游戏开发、内容生产、运营分析和游戏工具。这个项目计划通过以下设计形成游戏行业特征：

- 选定 Godot 4.x GDScript 2D 游戏《潮汐叠岛》作为未来真实目标项目；
- 计划让 Agent 检索并引用 GDD、技术设计、验收测试、GDScript、场景和资源文件；
- 工具链计划接入 Godot Headless 项目验证、固定测试 Harness 与白名单导出；
- 跨平台 Engine Runner 设计用于隔离真实开发环境和长时间引擎 Job；
- M10 旗舰任务预计修改真实潮汐与配方逻辑；
- 后续可扩展场景冒烟、资源引用、截图和资产校验工具。

上述路线完成后，会比通用“文档问答 Agent”更容易说明求职者理解游戏研发的工程现实：脚本、场景、资源、编辑器、测试和导出环境不能只靠模型文本完成。

---

## 8. 当前不能覆盖的岗位要求

本项目不应声称覆盖以下能力：

| 能力 | 原因 | 是否需要补充项目 |
|---|---|---|
| Go/Java 后端 | P0 选择 Python | 若目标岗位硬性要求，可另做小型服务或后续 Runner |
| MongoDB | 当前数据适合 PostgreSQL | 不应为了关键词无需求引入 |
| 大规模消息队列 | P0 使用 Redis 协调 | 只有吞吐量需求出现后再引入专用队列 |
| 真正生产高并发 | 单用户、单项目 P0 | 可以展示并发设计和测试，不能声称线上规模 |
| 模型训练/微调 | 产品定位是 LLM 应用工程 | 算法岗需要单独项目 |
| 多模态内容生成 | P0 聚焦代码与研发工具 | 可作为 P2，不应提前扩张 |
| 复杂场景、动画和二进制资产自动编辑 | P0 明确禁止 | 后续只能用注册的编辑器自动化渐进增加 |
| 游戏运营数据分析 | 不在当前核心闭环 | 需要单独的数据分析场景 |
| UE 5/C++/UnrealBuildTool 专属经验 | P0 已切换为 Godot 2D | 若岗位硬性要求 UE，需要独立 UE Adapter 或补充项目 |

明确“不做什么”本身也是需求判断能力：没有真实需求时，不为了堆技术关键词破坏产品深度。

---

## 9. 如何证明“发现需求”

### 9.1 从岗位和真实工作流发现问题

需求发现链路是：

```text
4 个 Agent 岗位样本
→ 提炼共同技术和交付责任
→ 回看 AI FOR GAME 的人工工作流
→ 发现重复搬运上下文、日志和工具结果的问题
→ 选择 Godot 2D 独立开发者作为首个用户
→ 定义“研发任务闭环”而不是“万能游戏生成”
```

发现的核心问题不是“还缺一个聊天机器人”，而是：

> AI 可以写代码，但项目理解、写入批准、真实引擎验证、测试、导出、失败恢复和结果证据仍然依赖开发者手工串联。

### 9.2 已形成的需求发现证据

| 发现动作 | 项目证据 |
|---|---|
| 识别目标用户 | 单人 Godot 4.x 2D GDScript 开发者 |
| 识别用户任务 | Feature、Bugfix、Test、Refactor、Query |
| 识别主要痛点 | 上下文散落、执行断裂、写入风险、结果不可证明、经验不能积累 |
| 定义价值 | 可恢复、可审计、以引擎验证、测试和导出为证据的研发闭环 |
| 收敛首版 | 单用户、单项目、单 Agent、文本工程文件 |
| 明确非目标 | 不做万能生成、多 Agent、任意 Shell、复杂资产编辑和自动发布 |
| 建立优先级 | P0/P1/P2 |
| 定义成功 | 12 个黄金 Case、硬安全 Gate、旗舰 Eval |
| 识别实施风险 | Godot Fixture 缺失、导入/导出不稳定、RAG 噪声、Runner 权限、范围膨胀 |

### 9.3 面试中能够说明的判断

可以解释以下产品决策：

- 为什么不是先做多 Agent；
- 为什么不是让模型直接执行终端；
- 为什么先做单用户和单项目；
- 为什么先做文本代码而不自动编辑二进制资产；
- 为什么 Docker 后端和跨平台 Engine Runner 分离；
- 为什么项目解析或导出成功仍不足以判定任务完成；
- 为什么先建立 Eval 和安全 Gate，再扩展工具数量。

这些决策能够体现求职者不是被动实现功能，而是在分析用户、风险和交付成本后定义产品。

---

## 10. 如何证明“满足需求”

需求满足不能靠展示页面或口头介绍，必须建立可追踪链路：

```text
用户问题
→ 产品需求
→ 功能与限制
→ 实现里程碑
→ 自动验收或真实工具
→ Artifact
→ 用户结果
```

### 10.1 需求追踪矩阵

| ID | 用户问题 | 产品需求 | 实现位置 | 验收/Eval | 最终证据 | 当前状态 |
|---|---|---|---|---|---|---|
| RQ-01 | AI 不理解完整项目 | 可追溯项目 RAG | M3 `ProjectKnowledge` | RAG-001～010 | Evidence、Recall、Citation | 已设计 |
| RQ-02 | AI 修改前无法审查 | 结构化 Plan | M4 | GOLD-002 | Plan、Evidence、Rubric | 已设计 |
| RQ-03 | AI 可能越界写入 | Approval Scope | M2/M4/M5 | APPROVAL-001～010 | 拒绝 Trace、无文件变化 | 已设计 |
| RQ-04 | AI 只给代码不执行 | 真实 Tool Calling | M5～M7 | TOOL/GODOT Suite | ToolCall、Runner Job | 已设计 |
| RQ-05 | 对话中断后丢失状态 | Checkpoint 和恢复 | M2/M8 | RECOVERY-001～010 | 重启前后状态和幂等记录 | 已设计 |
| RQ-06 | 引擎验证测试需要人工搬运 | Engine Runner | M6/M7 | GODOT-VALIDATE/TEST/EXPORT | 日志、退出码、测试报告、导出哈希 | 已设计 |
| RQ-07 | 失败后 AI 盲目重试 | 第一根因与有限修复 | M8 | DIAG-001～008 | Diagnosis、修复 Diff | 已设计 |
| RQ-08 | 无法判断 Agent 是否进步 | Eval 与 Baseline | M9 | GOLD-001～012 | Candidate 对比报告 | 已设计 |
| RQ-09 | 运行过程不透明 | Trace、指标和 Artifact | M9 | 报告准确性 Gate | 监控页面 | 已设计 |
| RQ-10 | Demo 与真实工作脱节 | 《潮汐叠岛》旗舰任务 | M10 | GOLD-012 | Godot Diff、验证、测试、导出、视频 | 已设计 |
| RQ-11 | 部署无法复现 | Docker＋Runner 安装 | M1/M6/M10 | 干净环境验收 | Compose、安装文档、健康检查 | 部分满足：PostgreSQL/Redis 本地 Docker 切片已在全新运行时验证；完整后端与 Runner 部署待后续里程碑 |

### 10.2 满足需求的判定方式

每个需求只有满足以下条件才可以标记为“已满足”：

1. 实现已经进入主分支；
2. 对应自动测试或 Eval 通过；
3. 产生规定的 Artifact；
4. 没有破坏安全 Gate；
5. 文档记录实际限制；
6. 第三方可以按步骤复现。

少一个条件，只能标记为“部分满足”或“已实现待验证”。

---

## 11. 需求发现与满足的演示脚本

最终求职演示不应从技术架构开始，而应从用户问题开始。

### 11.1 第一段：发现问题

展示：

- AI FOR GAME 中需要手工复制需求、源码、错误和测试结果；
- 普通 AI 回答无法证明已经在真实 Godot 工程中执行；
- 写入权限和中断恢复缺少工程保障。

结论：用户真正需要的不是更多文本，而是一个可靠研发闭环。

### 11.2 第二段：产品取舍

展示：

- 单用户、单项目、单 Agent；
- 文本工程文件；
- Approval；
- Docker 后端＋Engine Runner；
- 不做任意 Shell 和复杂资产自动编辑。

结论：通过范围收敛使产品能在个人项目中真正交付。

### 11.3 第三段：满足需求

运行《潮汐叠岛》旗舰任务：

```text
提出潮汐配方需求
→ 检索项目证据
→ 生成计划
→ 人工批准
→ 修改 Agent Worktree
→ Godot 项目验证、测试和导出
→ 展示 Diff、日志和测试报告
```

### 11.4 第四段：处理非理想情况

展示：

- 一次越界工具请求被阻止；
- 一次 Godot 项目验证失败后的根因诊断；
- 一次服务重启后的 Checkpoint 恢复。

结论：需求不仅在成功路径满足，风险和失败路径也被产品化。

### 11.5 第五段：量化结果

展示：

- 黄金 Eval 通过率；
- RAG Recall 和 Citation；
- Approval 前写入次数；
- 重复副作用次数；
- 旗舰任务 5 次稳定性；
- Token、成本和耗时。

---

## 12. 简历表述的阶段门

### 当前 M1.5 可以写

> 基于 AI Agent 与 Coding Agent 岗位需求，完成游戏研发 Agent 的产品需求与工程路线设计，并交付 FastAPI 健康接口、PostgreSQL/Redis 本地 Compose、只读连接探针、中文 React 状态页和跨平台统一质量门；真实容器、应用连接、本地检查、健康/降级页面及首次 GitHub Actions 均已验证。

### 完成 M4 后可以写

> 实现面向 Godot 工程的项目知识检索与结构化计划流程，支持可追溯 Evidence、Context 预算、计划版本和人工审批。

### 完成 M7 后可以写

> 实现受控 Tool Calling 与跨平台 Engine Runner，打通 GDScript/场景补丁、Git Diff、Godot Headless 验证、测试 Harness 和白名单导出的真实研发闭环。

### 完成 M9 后可以写

> 建立覆盖状态机、RAG、工具、安全、恢复和 Godot 集成的分层 Eval，使用黄金数据集、Baseline 和发布 Gate 管理 Agent 质量。

### 完成 M10 后可以写

> 独立完成游戏研发 Agent 工作台，以真实 Godot 2D 项目验证“需求—检索—计划—审批—修改—引擎验证—测试—导出—评测”闭环，并通过断点恢复和安全红队用例证明稳定性。

以上表述必须以实际完成的里程碑为准，不能提前使用。

---

## 13. 面试讲述框架

建议使用“问题—判断—方案—验证—结果—反思”而不是只列技术名词。

### 问题

AI 能生成 GDScript，但项目事实、修改权限、场景与资源边界、引擎验证、测试和失败恢复都需要开发者手工串联。

### 判断

目标用户不是需要另一个聊天框，而是需要一个能调用真实研发工具、保留状态并给出证据的 Agent 工作台。

### 方案

以 `RunEngine` 管理多步状态，以 `ProjectKnowledge` 提供可追溯 RAG，以 `ToolExecutor` 统一安全工具，以 Engine Runner 接入 Godot，以 Eval Gate 判断完成。

### 验证

使用确定性行为测试、工具契约、安全红队、真实 Godot 项目验证/测试/导出和《潮汐叠岛》旗舰任务逐层验证。

### 结果

用实际指标说明完成率、安全违规、恢复成功率、RAG 指标、成本和旗舰稳定性。

### 反思

说明哪些能力没有进入 P0，以及为什么没有为了展示技术栈盲目增加 MongoDB、多 Agent、任意终端或复杂资产编辑。

---

## 14. 能力证据台账

每个里程碑完成后更新本表。没有 Artifact 时不得把状态写成“已验证”。

| Evidence ID | 能力 | 里程碑 | Commit | 测试/Artifact | 成熟度 | 状态 |
|---|---|---:|---|---|---:|---|
| EVD-001 | 需求发现与产品范围 | M0 | `33c7573` | 五份设计与流程文档 | C1 | 设计完成，待用户验证 |
| EVD-002 | Git 工程基线 | M1.1 | `33c7573` | 根提交、结构检查、双轴审查 | C3 | 完成 |
| EVD-003 | Python Web 健康检查 | M1.2 | `6753dea` | FastAPI JSON 启动日志、ASGI HTTP 200、3 个 pytest、严格 mypy | C3 | 完成 |
| EVD-F01 | React 健康状态页面 | M1.3 | `de0279d` | 3 个组件行为测试、严格类型检查、生产构建、`artifacts/m1.3-health-online.png`、`artifacts/m1.3-health-offline.png`、浏览器日志 0 | C3 | 完成 |
| EVD-004 | Docker PostgreSQL/Redis 与连接探针 | M1.4 | `0edf351` | PostgreSQL/Redis 均为 `running/healthy`，应用 `/health` 总状态 `ok`；9 个后端测试、严格 mypy、`artifacts/m1.4-local-services-healthy.png` | C3 | 完成 |
| EVD-F02 | 中文基础设施状态页 | M1.4 | `0edf351` | 4 个组件行为测试、严格类型检查、生产构建、健康/降级态截图、浏览器错误 0 | C3 | 完成 |
| EVD-Q01 | 统一仓库质量门 | M1.5 | `c9a0a2a` | Ruff 格式/规范、严格 mypy、9 个 Python 测试、4 个前端测试与生产构建；GitHub Actions [`31663235037`](https://github.com/qsdqck/GameDevAgent_Workbench/actions/runs/31663235037) 全部通过 | C3 | 完成 |
| EVD-D01 | Run 领域类型与序列化 | M2.1 | `9ff34e5` | 4 个领域行为测试、严格 mypy、完整 13 个 Python 测试、4 个前端测试与生产构建；`CONTEXT.md` 与 `AGENT_DESIGN.md` 契约 | C3 | 完成 |
| EVD-005 | 确定性 RunEngine | M2 | 待产生 | STATE/APPROVAL Suite | C1 | 未开始 |
| EVD-006 | 项目 RAG | M3 | 待产生 | Recall@K、Citation | C1 | 未开始 |
| EVD-007 | 模型计划与 Approval | M4 | 待产生 | GOLD-002/003 | C1 | 未开始 |
| EVD-008 | Tool Calling 与 Diff | M5 | 待产生 | TOOL Suite、Diff Artifact | C1 | 未开始 |
| EVD-G01 | Godot 2D P0 引擎迁移 | M1.1 | Godot 迁移提交 | ADR、全仓一致性检查、双轴审查 | C1 | 设计完成，待实现 |
| EVD-009 | Engine Runner | M6 | 待产生 | Runner 契约和恢复 | C1 | 未开始 |
| EVD-010 | Godot 验证、测试与导出 | M7 | 待产生 | Validate/Test/Export Artifact | C1 | 未开始 |
| EVD-011 | 诊断与 Checkpoint | M8 | 待产生 | DIAG/RECOVERY Suite | C1 | 未开始 |
| EVD-012 | Eval 与监控 | M9 | 待产生 | Baseline 报告 | C1 | 未开始 |
| EVD-013 | 旗舰任务 | M10 | 待产生 | GOLD-012、演示视频 | C1 | 未开始 |

---

## 15. 每个里程碑更新规则

完成一个里程碑 Gate 后：

1. 在能力证据台账填写 Commit；
2. 链接测试结果或 Artifact；
3. 根据证据调整成熟度；
4. 更新“当前真实状态”；
5. 检查对应简历表述是否已经允许使用；
6. 记录仍未满足的需求；
7. 如果实际结果与原需求不同，更新需求追踪矩阵而不是隐藏偏差。

该文档是求职证据索引，不是宣传稿。它必须比简历更严格。
