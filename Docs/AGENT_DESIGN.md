# GameDev Agent Workbench Agent 设计文档

> 文档版本：0.2
> 上游文档：`PRODUCT_SPEC.md`
> 所属阶段：阶段 1——Agent 架构与状态设计
> 首个验证项目：《潮汐叠岛》（TideStack）
> 设计目标：把“检索—计划—批准—修改—Godot 验证—测试—导出—评测—报告”实现为可恢复、可审计、可替换模型的单 Agent 工作流

P0 引擎决策见 `ADR_001_GODOT_2D_P0.md`。

---

## 1. 文档目标

本文定义 GameDev Agent Workbench 的：

- Agent 运行模型；
- 模块与接口；
- 模块之间的缝和适配器；
- 状态机及其不变量；
- 上下文工程与项目记忆；
- 模型调用策略；
- 人工批准机制；
- Checkpoint 与失败恢复；
- 并发、幂等和一致性；
- 安全策略；
- 数据流、事件和可观测性；
- P0 实现目录和测试策略。

本文不重复定义每个工具的命令参数，也不定义详细评测数据集：

- 工具 Schema、权限、Runner 协议见 `TOOL_PIPELINE.md`；
- Eval Case、评分指标和发布门槛见 `EVALS.md`。

---

## 2. 核心设计结论

### 2.1 产品不是“一个大 Prompt”

系统中的 Agent 不是一个无限循环的模型调用，也不是让模型直接拥有文件系统和命令行权限。它由确定性领域代码包围：

```text
确定性状态机
  ├─ 决定当前允许做什么
  ├─ 决定是否需要批准
  ├─ 决定何时保存 Checkpoint
  ├─ 决定失败能否重试
  └─ 决定任务能否完成

模型
  ├─ 理解自然语言需求
  ├─ 基于证据制定计划
  ├─ 生成结构化工具请求
  ├─ 分析日志与提出修复
  └─ 生成面向人的解释与报告
```

完成条件、权限、预算和状态迁移由代码控制，不能只依赖 Prompt 约束。

### 2.2 首版是单 Agent

首版只有一个逻辑 Agent。它可以在不同步骤使用不同 Prompt 或模型配置，但不会把规划、编码、测试包装成多个自主 Agent。

选择单 Agent 的原因：

- 状态所有权明确；
- 更容易实现 Checkpoint 和恢复；
- 更容易追踪工具调用责任；
- 更容易建立稳定 Eval；
- 避免多个 Agent 相互复制上下文和扩大成本；
- 能够先证明完整研发闭环，再判断多 Agent 是否真正有收益。

### 2.3 核心必须是深模块

对 Web、CLI 或未来编辑器插件暴露的核心模块命名为 `RunEngine`。其外部接口保持很小：

```python
class RunEngine:
    async def start_run(self, command: StartRun) -> RunSnapshot: ...
    async def submit_decision(self, command: SubmitDecision) -> RunSnapshot: ...
    async def resume_run(self, command: ResumeRun) -> RunSnapshot: ...
    async def cancel_run(self, command: CancelRun) -> RunSnapshot: ...
    async def get_snapshot(self, run_id: RunId) -> RunSnapshot: ...
```

调用者不需要了解：

- 当前应该调用哪个模型；
- 应检索多少内容；
- Checkpoint 存在哪里；
- 工具如何排队；
- Engine Runner 如何通信；
- 某个错误是否可重试；
- 状态如何从 `VALIDATING` 进入 `DIAGNOSING`；
- 如何避免重复执行副作用。

这些复杂性全部留在 `RunEngine` 的实现中。删除该模块后，状态机、恢复、审批、预算和幂等复杂性会重新散落到所有调用者中，因此它能够提供足够深度。

---

## 3. 设计原则

### 3.1 权威状态原则

- PostgreSQL 中的 Run、Step、Approval、Checkpoint 和 ToolCall 是运行状态真相；
- Git 工作区和工具产物是外部事实，需要通过版本、哈希和记录与 Run 关联；
- 模型上下文只是某一步的临时输入；
- Web 页面只是状态投影；
- Redis 只承担协调、缓存、锁和通知，不保存不可恢复的唯一状态。

### 3.2 证据优先原则

- 项目事实必须来自可追溯来源；
- 计划必须引用证据；
- 完成声明必须引用 Diff、Godot 项目验证、测试或导出结果；
- 模型推断必须与已确认事实区分；
- 没有工具证据时，不允许把写入型任务标记为完成。

### 3.3 最小副作用原则

- 只读操作优先；
- 写入前必须计划并批准；
- 修改应使用补丁，不整文件无条件覆盖；
- 每次 Run 只承担一个边界明确的研发目标；
- 工具调用必须可审计；
- 无法确认结果时停止，而不是盲目重试。

### 3.4 接口即测试面原则

模块测试通过其公开接口验证行为，不绕过接口检查内部实现。内部重构不应迫使行为测试整体重写。

### 3.5 真实缝原则

仅在行为确实需要替换的位置建立缝：

- 模型提供方：生产适配器与测试适配器；
- Engine Runner：HTTP 拉取适配器与内存适配器；
- 数据持久化：PostgreSQL 适配器与测试数据库适配器；
- 时间和 ID：生产适配器与确定性测试适配器。

不为只有一个实现、且没有替换需求的内部函数制造多余接口。

---

## 4. 系统上下文

```mermaid
flowchart LR
    User[用户] --> UI[Web UI]
    UI --> HTTP[HTTP Adapter]
    HTTP --> RunEngine[RunEngine]
    RunEngine --> Knowledge[ProjectKnowledge]
    RunEngine --> Models[ModelGateway]
    RunEngine --> Tools[ToolExecutor]
    RunEngine --> Evals[RunEvaluator]
    RunEngine --> Store[RunStore]
    Tools --> RunnerPort[Runner Port]
    RunnerPort --> EngineRunner[Engine Runner Adapter]
    EngineRunner --> Godot[Godot 工程与 Headless 工具链]
    RunEngine --> Events[Event Outbox]
    Events --> UI
    Events --> Telemetry[Trace / Metrics / Logs]
```

系统分成三类执行环境：

1. Docker 后端：状态机、检索、模型调用、持久化、评测和 Web；
2. Engine Runner：允许列表内的本地文件、Git、Godot 项目验证、测试和导出；
3. 模型提供方：通过模型适配器调用，不能直接接触项目工作区。

---

## 5. 模块设计

### 5.1 `RunEngine` 模块

#### 职责

`RunEngine` 是任务运行的唯一入口，负责：

- 创建 Run；
- 加载当前状态和 Checkpoint；
- 推进状态机；
- 调用项目知识、模型、工具和评测模块；
- 创建批准请求；
- 执行预算和重试策略；
- 持久化状态并发出事件；
- 生成最终结果。

#### 接口

```python
@dataclass(frozen=True)
class StartRun:
    task_id: UUID
    requested_by: UUID
    expected_project_revision: str | None

@dataclass(frozen=True)
class SubmitDecision:
    run_id: UUID
    approval_id: UUID
    plan_version: int
    decision: Literal["approve", "reject", "request_changes"]
    comment: str | None

@dataclass(frozen=True)
class ResumeRun:
    run_id: UUID
    requested_by: UUID

@dataclass(frozen=True)
class CancelRun:
    run_id: UUID
    requested_by: UUID
    reason: str
```

返回的 `RunSnapshot` 是面向调用者的稳定投影，不暴露内部 ORM 对象：

```python
class StepStatus(StrEnum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELLED = "cancelled"
    SKIPPED = "skipped"

class ApprovalStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CHANGES_REQUESTED = "changes_requested"
    EXPIRED = "expired"

class EvidenceSourceType(StrEnum):
    DOCUMENT = "document"
    SOURCE = "source"
    DECISION = "decision"

@dataclass(frozen=True)
class StepSummary:
    step_id: UUID
    sequence: int
    step_type: str
    status: StepStatus

@dataclass(frozen=True)
class ApprovalSummary:
    approval_id: UUID
    plan_version: int
    status: ApprovalStatus
    requested_at: datetime
    decided_at: datetime | None

@dataclass(frozen=True)
class PlanSummary:
    version: int
    goal: str
    project_revision: str
    created_at: datetime

@dataclass(frozen=True)
class EvidenceSummary:
    evidence_id: UUID
    source_type: EvidenceSourceType
    relative_path: str
    summary: str

@dataclass(frozen=True)
class Blocker:
    code: str
    message: str
    requires_user_input: bool

@dataclass(frozen=True)
class BudgetSnapshot:
    max_steps: int
    used_steps: int
    max_retries: int
    used_retries: int
    max_tokens: int
    used_tokens: int
    max_cost_usd: Decimal
    spent_cost_usd: Decimal

@dataclass(frozen=True)
class RunSnapshot:
    run_id: UUID
    task_id: UUID
    project_id: UUID
    status: RunStatus
    current_step: StepSummary | None
    pending_approval: ApprovalSummary | None
    latest_plan: PlanSummary | None
    changed_files: tuple[str, ...]
    evidence: tuple[EvidenceSummary, ...]
    blockers: tuple[Blocker, ...]
    budget: BudgetSnapshot
    started_at: datetime
    updated_at: datetime
```

这些摘要类型只包含 Web、CLI、恢复判断和审计所需的稳定字段，不承载 ORM、完整计划、原始工具输出或模型上下文。`RunSnapshot` 的 JSON 契约遵守以下规则：

- 枚举使用稳定字符串值；
- UUID 使用规范字符串；
- 时间使用带时区的 ISO 8601 字符串；
- Decimal 费用使用字符串，避免浮点精度丢失；
- tuple 在 JSON 中编码为数组，反序列化后恢复为 tuple；
- 序列化后反序列化必须与原快照值相等。

#### 不变量

- 同一个 Run 同一时间只有一个状态迁移拥有者；
- 写入步骤前必须存在匹配当前计划版本的有效批准；
- 终态不可再次自动推进；
- 每次状态变更和事件写入同一事务；
- 每次副作用工具调用必须有稳定幂等键；
- 当前项目 Revision 与计划基线不一致时，写入前重新规划；
- `COMPLETED` 必须通过完成门。

### 5.2 `ProjectKnowledge` 模块

#### 职责

把文档、源码、日志和项目记忆转换为可追溯的任务上下文，隐藏索引、Chunk、Embedding、全文检索和重排细节。

#### 接口

```python
class ProjectKnowledge:
    async def synchronize(self, project_id: UUID) -> SyncResult: ...
    async def retrieve(self, request: RetrievalRequest) -> EvidenceBundle: ...
    async def record_fact(self, command: RecordProjectFact) -> FactRecord: ...
```

调用者只需要给出任务、检索意图、允许目录和预算，不需要直接控制向量数量、Chunk 大小或数据库查询。

#### 内部实现

- 文件发现和内容哈希；
- 文档 Chunk；
- GDScript 类、函数、信号与场景节点抽取；
- 全文与向量检索；
- 路径、模块和文件类型过滤；
- 结果去重与重排；
- 上下文预算裁剪；
- 来源位置和版本标注。

### 5.3 `ModelGateway` 模块

#### 职责

提供统一的结构化模型调用，隐藏提供方消息格式、流式协议、重试和使用量差异。

#### 接口

```python
class ModelGateway:
    async def generate(self, request: ModelRequest[T]) -> ModelResult[T]: ...
```

`ModelRequest` 必须声明：

- 调用目的；
- Prompt 版本；
- 输入上下文；
- 输出 Schema；
- 模型策略；
- 最大输出；
- 超时；
- 是否允许提供方重试；
- 数据敏感等级。

生产环境至少有一个真实模型适配器；测试使用确定性脚本适配器或固定响应适配器。

### 5.4 `ToolExecutor` 模块

#### 职责

统一验证并执行所有工具请求：

- 查找工具定义；
- 校验 Schema；
- 检查风险等级；
- 检查批准范围；
- 检查工作区和路径；
- 分配幂等键；
- 调用本地实现或 Runner；
- 标准化结果；
- 保存审计记录和 Artifact。

#### 接口

```python
class ToolExecutor:
    async def execute(self, request: ToolRequest) -> ToolResult: ...
```

调用者不能绕过 `ToolExecutor` 直接访问 Runner。工具注册表、策略和适配器是模块内部实现。

### 5.5 `RunEvaluator` 模块

#### 职责

把运行事实转换为阶段评测和完成判定：

- 计划完整性；
- 批准合规性；
- 文件范围一致性；
- Godot 项目验证、测试与导出结果；
- 越权和重复副作用；
- 报告完整性；
- 固定 Eval Case 的评分。

#### 接口

```python
class RunEvaluator:
    async def evaluate(self, request: EvaluationRequest) -> EvaluationResult: ...
```

`RunEngine` 只能依据 `EvaluationResult.completion_gate` 决定是否进入 `COMPLETED`。

### 5.6 `RunStore` 模块

#### 职责

提供 Run 聚合的一致性加载和提交，而不是向上暴露几十个表的浅层仓储接口。

```python
class RunStore:
    async def load(self, run_id: UUID) -> RunAggregate: ...
    async def commit(self, change: RunChangeSet) -> CommitResult: ...
```

`commit` 一次完成：

- 乐观并发检查；
- Run 与 Step 状态变更；
- Approval、Checkpoint、ToolCall 或 Artifact 元数据；
- Outbox 事件写入。

生产使用 PostgreSQL 适配器；测试使用真实测试数据库或行为等价的内存适配器。

### 5.7 `RunnerPort` 缝

Engine Runner 是远程或隔离、但由本产品拥有的执行环境，因此在网络缝处定义端口。P0 在 Windows 开发机验证，接口本身不依赖操作系统：

```python
class RunnerPort:
    async def enqueue(self, job: RunnerJob) -> RunnerJobReceipt: ...
    async def inspect(self, job_id: UUID) -> RunnerJobSnapshot: ...
    async def cancel(self, job_id: UUID) -> CancelResult: ...
```

适配器：

- 生产：基于 HTTPS 拉取、心跳和结果回传；
- 测试：内存 Runner，可注入成功、失败、超时和重复结果。

Runner 传输细节不进入 `RunEngine` 接口。

### 5.8 `EventStream` 模块

负责把持久化 Outbox 事件投影为 Web 流式事件和可观测性数据：

```python
class EventStream:
    async def subscribe(self, run_id: UUID, after: EventCursor | None) -> AsyncIterator[RunEvent]: ...
```

如果客户端断线，可使用 Cursor 从数据库补发，不依赖 Redis 消息是否仍存在。

---

## 6. 模块缝与依赖分类

| 依赖 | 类别 | 缝与适配器策略 |
|---|---|---|
| 计划校验、状态迁移、预算计算 | 进程内 | 合并在深模块内部，直接测试，不建立外部端口 |
| PostgreSQL | 本地可替代 | 生产数据库适配器＋测试数据库；测试从模块接口验证 |
| Redis | 本地可替代 | 生产 Redis＋测试 Redis；权威状态不放入其中 |
| Engine Runner | 远程或隔离但自有 | `RunnerPort`＋HTTPS 适配器＋内存适配器 |
| 模型提供方 | 真外部 | `ModelGateway`＋真实提供方适配器＋固定响应适配器 |
| Embedding 提供方 | 真外部或本地 | 复用模型适配策略；允许本地适配器 |
| 时间、UUID | 进程内但需确定性 | 内部注入时钟和 ID 适配器，不暴露给业务调用者 |
| 文件系统 | Runner 本地可替代 | Runner 内使用沙盒工作区适配器和临时目录适配器 |

原则：测试替换适配器，不在真实适配器外再堆一层仅供 Mock 的浅模块。

---

## 7. Run 状态机

### 7.1 状态定义

```python
class RunStatus(StrEnum):
    DRAFT = "draft"
    RETRIEVING_CONTEXT = "retrieving_context"
    PLANNING = "planning"
    WAITING_FOR_APPROVAL = "waiting_for_approval"
    APPLYING_CHANGES = "applying_changes"
    VALIDATING = "validating"
    TESTING = "testing"
    EXPORTING = "exporting"
    EVALUATING = "evaluating"
    DIAGNOSING = "diagnosing"
    NEEDS_USER_INPUT = "needs_user_input"
    RETRYABLE_FAILURE = "retryable_failure"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
```

`VALIDATING` 表示项目导入、GDScript 解析和场景加载验证；它与 `TESTING`、`EXPORTING` 各自拥有独立证据。这样既符合 Godot P0 的真实执行过程，也保证“验证通过后测试、测试通过后生成交付物”的顺序可审计。

### 7.2 主流程

```mermaid
stateDiagram-v2
    [*] --> DRAFT
    DRAFT --> RETRIEVING_CONTEXT
    RETRIEVING_CONTEXT --> PLANNING
    PLANNING --> WAITING_FOR_APPROVAL
    WAITING_FOR_APPROVAL --> APPLYING_CHANGES: approve
    WAITING_FOR_APPROVAL --> CANCELLED: reject
    WAITING_FOR_APPROVAL --> RETRIEVING_CONTEXT: request changes
    APPLYING_CHANGES --> VALIDATING
    VALIDATING --> TESTING: project validation passed
    TESTING --> EXPORTING: tests passed
    EXPORTING --> EVALUATING: required export finished
    EVALUATING --> COMPLETED: completion gate passed
```

### 7.3 失败流程

```mermaid
stateDiagram-v2
    APPLYING_CHANGES --> RETRYABLE_FAILURE: transient tool failure
    VALIDATING --> DIAGNOSING: validation failed
    TESTING --> DIAGNOSING: test failed
    EXPORTING --> DIAGNOSING: export failed
    DIAGNOSING --> APPLYING_CHANGES: fix is within approved plan
    DIAGNOSING --> WAITING_FOR_APPROVAL: fix expands scope
    DIAGNOSING --> NEEDS_USER_INPUT: insufficient evidence
    RETRYABLE_FAILURE --> APPLYING_CHANGES: retry budget remains
    RETRYABLE_FAILURE --> FAILED: retry exhausted
    NEEDS_USER_INPUT --> RETRIEVING_CONTEXT: user supplied facts
    NEEDS_USER_INPUT --> CANCELLED: user cancels
```

### 7.4 终态

- `COMPLETED`：完成门通过；
- `FAILED`：确定无法在当前范围或预算内完成；
- `CANCELLED`：用户主动终止或明确拒绝计划。

终态保存最终 Checkpoint 和完成报告。恢复终态只返回快照，不重新执行。

### 7.5 状态迁移不变量

| 不变量 | 说明 |
|---|---|
| ST-01 | `WAITING_FOR_APPROVAL` 之后才能进入写入步骤 |
| ST-02 | Approval 的计划版本必须等于当前计划版本 |
| ST-03 | 项目 Revision 变化会使批准失效 |
| ST-04 | 每个状态只能进入允许的下一状态 |
| ST-05 | 状态与 Outbox 事件在同一事务提交 |
| ST-06 | 终态不能被后台 Worker 自动唤醒 |
| ST-07 | 每次自动诊断和修复都消耗重试预算 |
| ST-08 | `COMPLETED` 必须存在完成报告和评测结果 |
| ST-09 | 查询型 Task 不进入写入、引擎验证、测试和导出状态 |
| ST-10 | 取消请求不能中断数据库事务，但会取消后续步骤和可取消 Runner Job |

---

## 8. Task 类型与运行模板

### 8.1 Task 类型

```python
class TaskType(StrEnum):
    QUERY = "query"
    FEATURE = "feature"
    BUGFIX = "bugfix"
    TEST = "test"
    REFACTOR = "refactor"
```

### 8.2 各类型完成证据

| 类型 | 最低完成证据 |
|---|---|
| QUERY | 引用项目来源的回答；不产生文件写入 |
| FEATURE | Diff＋Godot 项目验证/导出成功＋需求相关测试或明确人工验收 |
| BUGFIX | 失败复现证据＋Diff＋修复后验证结果 |
| TEST | 新增或更新测试 Diff＋测试从预期失败到通过的证据 |
| REFACTOR | 行为不变说明＋Diff＋原有测试通过＋范围检查 |

### 8.3 查询型简化流程

```text
DRAFT → RETRIEVING_CONTEXT → PLANNING/ANSWERING → EVALUATING → COMPLETED
```

查询型任务不申请写入批准，也不调用变更型工具。

---

## 9. 计划模型

### 9.1 `Plan` Schema

```python
@dataclass(frozen=True)
class Plan:
    run_id: UUID
    version: int
    goal: str
    understanding: str
    evidence_ids: tuple[UUID, ...]
    assumptions: tuple[str, ...]
    steps: tuple[PlannedStep, ...]
    allowed_paths: tuple[str, ...]
    forbidden_paths: tuple[str, ...]
    expected_tools: tuple[str, ...]
    acceptance_checks: tuple[AcceptanceCheck, ...]
    risks: tuple[Risk, ...]
    stop_conditions: tuple[str, ...]
    project_revision: str
    created_at: datetime
```

### 9.2 计划规则

- `allowed_paths` 必须是项目根目录下的相对路径；
- 通配范围必须足够窄，不能默认允许整个项目；
- `expected_tools` 只能引用注册工具；
- 至少存在一个客观验证步骤；
- 假设不能混入证据；
- 禁止路径由项目策略和 Task 约束合并产生，计划不能削弱；
- 计划版本递增且不可原地修改；
- 任何扩大路径、工具风险或执行预算的变更都需要新批准。

### 9.3 Approval 绑定

```python
@dataclass(frozen=True)
class ApprovalScope:
    plan_version: int
    project_revision: str
    allowed_paths: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    max_patch_files: int
    max_patch_lines: int
    expires_at: datetime
```

批准不是一句无范围的“同意”。工具执行时再次以该结构检查。

---

## 10. 上下文工程

### 10.1 上下文层次

模型输入按稳定性和用途分为四层：

| 层次 | 内容 | 生命周期 |
|---|---|---|
| 系统规则 | 角色、权限、输出 Schema、禁止事项 | 随版本发布 |
| 项目事实 | 架构、模块责任、项目约束、已确认决策 | 跨 Task |
| Task 上下文 | 目标、验收、允许/禁止范围 | 单个 Task |
| Step 上下文 | 相关代码与项目决策；日志、Diff、工具结果通过 Artifact 引用 | 单个 Step |

聊天历史只作为补充，不整段无条件加入每次模型调用。

### 10.2 上下文组装流程

```mermaid
flowchart LR
    Intent[Task 与当前 Step] --> Query[生成检索意图]
    Query --> Hybrid[路径/符号/全文/向量检索]
    Hybrid --> Filter[权限与版本过滤]
    Filter --> Rerank[去重与重排]
    Rerank --> Budget[按 Token 预算裁剪]
    Budget --> Bundle[EvidenceBundle]
    Bundle --> Prompt[模型请求]
```

### 10.3 `Evidence` Schema

```python
@dataclass(frozen=True)
class Evidence:
    evidence_id: UUID
    project_id: UUID
    source_type: Literal["document", "source", "decision"]
    relative_path: str
    locator: SourceLocator
    content: str
    content_hash: str
    project_revision: str
    retrieval_reason: str
    score: float
```

`Evidence` 只表示绑定 `project_revision` 的项目事实来源。日志、Diff、测试报告和导出文件是执行后产生的 `Artifact`；它们可以被计划、诊断或完成结论引用，但不进入 `EvidenceSourceType`。

### 10.4 检索策略

1. 先根据 Task 和 Step 识别需要的事实类型；
2. 对类名、文件名、错误码使用精确检索；
3. 对设计目的和自然语言规则使用语义检索；
4. 以模块和允许目录过滤；
5. 对重复代码片段去重；
6. 优先保留来源权威且与当前 Revision 一致的结果；
7. 超出预算时优先保留定义、接口、调用点和验收标准；
8. 记录哪些候选被裁剪，便于诊断检索失败。

### 10.5 上下文预算

每类调用配置独立预算：

- 需求解析：Task 与少量项目概览；
- 计划：项目设计、相关代码接口和验收标准；
- 修改：计划、目标文件和直接依赖；
- 诊断：失败日志、相关修改和最小代码上下文；
- 报告：计划、Diff 摘要和验证结果。

不把整个仓库、完整 Godot 日志或全部历史会话一次发送给模型。

---

## 11. 项目记忆

### 11.1 三种记忆

#### Run Memory

当前执行步骤所需的临时状态，包括工具结果、重试和最近证据，通过 Checkpoint 保存。

#### Task Memory

该研发任务中已确认的需求解释、用户回答、计划版本和验收结果。

#### Project Memory

跨任务稳定的项目事实，例如：

- 核心潮汐和配方规则位于 GDScript 服务节点；
- `.tscn` 负责节点组合，`.tres` 负责可复用数据配置；
- 禁止把同一规则复制到多个场景节点脚本；
- 存档只保存 ID、GUID 和纯数据；
- 某个模块的责任或已确认架构决策。

### 11.2 项目记忆写入规则

项目记忆不能由模型自动永久写入。候选事实必须满足：

- 有项目来源；或
- 由用户明确确认；或
- 来自合并后的稳定代码事实。

每条事实保存来源、适用范围、创建者、确认状态和失效条件。项目版本变化后，依赖源码的事实可以标记为待验证。

### 11.3 冲突处理

当项目记忆与当前源码或文档冲突时：

1. 当前可验证的源码与明确项目文档优先；
2. 标记旧记忆为冲突；
3. 不把冲突记忆放入权威上下文；
4. 在报告中提示用户决定是否更新设计文档。

---

## 12. 模型调用设计

### 12.1 模型调用类型

```python
class ModelPurpose(StrEnum):
    REQUIREMENT_PARSE = "requirement_parse"
    RETRIEVAL_QUERY = "retrieval_query"
    PLAN = "plan"
    PATCH_PROPOSAL = "patch_proposal"
    DIAGNOSIS = "diagnosis"
    REPORT = "report"
    QUALITY_JUDGE = "quality_judge"
```

### 12.2 结构化输出

除最终面向用户的叙述性报告外，模型调用必须返回版本化结构：

- 解析需求返回 `ParsedTask`；
- 计划返回 `PlanDraft`；
- 工具意图返回 `ToolIntent`；
- 诊断返回 `Diagnosis`；
- 评审返回 `QualityJudgement`。

解析失败时允许一次格式修复；连续失败进入 `NEEDS_USER_INPUT` 或 `FAILED`，不能将无法校验的文本直接当作工具参数。

### 12.3 模型选择策略

模型策略由目的、上下文规模、风险和预算决定：

- 轻量模型可用于检索查询改写和摘要；
- 高能力模型用于计划、代码修改和复杂诊断；
- 质量评测应避免与生成步骤共享完全相同的随机输出；
- 模型名称和版本是运行元数据，不写死在领域状态机中。

### 12.4 模型重试

仅对网络失败、限流和可确认未产生结果的超时进行提供方重试。内容质量差不属于传输重试，应由状态机决定重新检索、重新规划或请求用户输入。

---

## 13. 工具调用与 Agent 循环

### 13.1 工具选择

模型只能从当前 Step 允许的工具子集中选择。示例：

| Step | 允许工具 |
|---|---|
| `RETRIEVING_CONTEXT` | 只读文件、搜索、索引查询 |
| `PLANNING` | 只读工具，不允许补丁或引擎 Job |
| `APPLYING_CHANGES` | 已批准路径的补丁、格式检查、Diff |
| `VALIDATING` | `godot.project.validate`、日志查询、取消 Job |
| `TESTING` | `godot.test.list`、`godot.test.run`、测试日志查询 |
| `EXPORTING` | `godot.export`、导出日志查询、取消 Job |
| `DIAGNOSING` | 只读文件、测试清单、日志、Diff；批准范围内可补丁。修复后回到 `APPLYING_CHANGES`，不得在诊断态直接重跑引擎 Job |

### 13.2 Agent 循环限制

每个 Step 都有：

- 最大模型调用次数；
- 最大工具调用次数；
- 最大墙钟时间；
- 最大 Token 和成本；
- 最大连续失败次数；
- 明确停止条件。

禁止无界的“思考—工具—思考”循环。

### 13.3 工具结果处理

工具结果分为：

```python
class ToolOutcome(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"
    REJECTED_BY_POLICY = "rejected_by_policy"
    NEEDS_APPROVAL = "needs_approval"
    UNKNOWN = "unknown"
```

`UNKNOWN` 表示无法确认远程副作用是否发生，必须先查询任务状态或等待人工处理，不能直接重试。

---

## 14. 人工参与设计

### 14.1 必须人工决策的节点

- 首次写入计划；
- 修改范围扩大；
- 新增第三方依赖或 Godot 插件；
- 创建本地提交；
- 运行超出默认时限的完整导出；
- 发现需求与项目设计冲突；
- 自动修复预算耗尽；
- Runner 无法确认副作用状态。

### 14.2 决策类型

```python
class DecisionType(StrEnum):
    APPROVE = "approve"
    REJECT = "reject"
    REQUEST_CHANGES = "request_changes"
    PROVIDE_INFORMATION = "provide_information"
    CONFIRM_EXTERNAL_STATE = "confirm_external_state"
```

### 14.3 用户体验原则

- 每次只请求一个具体决定；
- 展示为什么需要决定；
- 展示将获得的权限范围；
- 展示拒绝后的结果；
- 不使用模糊的“允许 Agent 继续”代替具体范围；
- 等待用户时不继续后台写入。

---

## 15. Checkpoint 与恢复

### 15.1 Checkpoint 时机

在以下时机创建 Checkpoint：

- 完成上下文检索；
- 生成计划；
- 收到批准；
- 应用补丁并记录工作区 Revision；
- Runner Job 入队；
- Godot 验证、测试或导出结果确认；
- 完成诊断；
- 进入任一等待用户状态；
- 进入终态。

### 15.2 Checkpoint 内容

```python
@dataclass(frozen=True)
class Checkpoint:
    run_id: UUID
    sequence: int
    status: RunStatus
    step_state: dict[str, JsonValue]
    project_revision: str
    workspace_diff_hash: str | None
    active_job_ids: tuple[UUID, ...]
    approval_version: int | None
    budgets: BudgetSnapshot
    created_at: datetime
```

不在 Checkpoint 中保存无法验证的对象引用或 Runner 进程内状态。

### 15.3 恢复算法

1. 获取 Run 的互斥 Lease；
2. 加载最新有效 Checkpoint；
3. 验证项目 Revision 和工作区 Diff 哈希；
4. 查询活跃 Runner Job 的外部状态；
5. 检查批准是否仍有效；
6. 依据当前状态决定继续、重新检索或等待用户；
7. 提交恢复事件；
8. 释放或续租 Lease。

### 15.4 恢复异常

- Revision 改变：进入 `NEEDS_USER_INPUT`，要求重新规划；
- Diff 哈希不一致：停止写入并展示差异；
- Runner Job 仍运行：继续观察，不重复提交；
- Runner Job 状态未知：进入外部状态确认；
- Approval 过期：重新请求批准；
- Artifact 丢失：保留 Run，但完成门不能通过。

---

## 16. 幂等、并发与一致性

### 16.1 幂等键

每个有副作用的工具调用使用：

```text
run_id / step_sequence / tool_name / normalized_input_hash
```

相同幂等键只能产生一个已确认结果。重复请求返回已有 ToolCall 或查询正在执行的 Job。

### 16.2 项目级并发

- 同一 Project 同一时间最多一个写入型 Run；
- 查询型 Run 可以并发，但必须绑定读取 Revision；
- 写入型 Run 使用 Project Lease；
- Lease 有心跳和过期时间；
- 失去 Lease 的 Worker 立即停止推进；
- 用户手工修改工作区后，Revision 校验会阻止旧计划继续写入。

### 16.3 乐观并发

Run 聚合带 `version`。提交时版本不一致则重新加载，不覆盖其他 Worker 已提交的状态。

### 16.4 Outbox

状态变更与事件写入同一 PostgreSQL 事务。事件发布失败时由后台重试，不回滚已经确认的 Run 状态。

---

## 17. 失败分类与恢复策略

| 失败类别 | 示例 | 默认处理 |
|---|---|---|
| 瞬时基础设施失败 | 网络短断、数据库连接中断 | 有限指数退避重试 |
| 模型传输失败 | 限流、可确认未返回的超时 | 模型适配器有限重试 |
| 模型结构失败 | JSON 不符合 Schema | 一次格式修复，之后停止 |
| 检索不足 | 找不到相关类或文档冲突 | 扩展检索或请求用户输入 |
| 策略拒绝 | 路径越界、未批准工具 | 不重试，记录并请求新计划 |
| 补丁冲突 | 文件已变化、上下文不匹配 | 重新读取并重新规划 |
| 引擎验证或导出失败 | GDScript 解析、场景加载、资源引用或导出错误 | 进入 `DIAGNOSING` |
| 测试失败 | 断言失败、崩溃 | 进入 `DIAGNOSING` |
| Runner 超时 | Godot 验证、测试或导出超过预算 | 尝试取消，等待确认结果 |
| 外部状态未知 | Runner 断连时任务可能仍运行 | 不自动重试，先查询或人工确认 |
| 预算耗尽 | Token、费用、步骤或重试超限 | 保存 Checkpoint，等待用户决定 |
| 不可恢复失败 | Artifact 损坏且无副本 | `FAILED` 并解释阻塞 |

### 17.1 自动修复限制

- 默认最多 2 个诊断—修复回合；
- 每个回合只能修改当前批准范围；
- 连续出现不同根因时重新评估计划；
- 同一错误重复两次不再盲目修改；
- 引入依赖、修改公共接口或扩大模块范围必须重新批准。

---

## 18. 安全模型

### 18.1 信任分区

| 分区 | 信任级别 | 说明 |
|---|---|---|
| 领域状态机 | 高 | 决定权限、状态和完成条件 |
| ToolExecutor 策略 | 高 | 所有副作用必须经过此处 |
| Engine Runner | 受控 | 只执行注册工具和允许路径 |
| 模型输出 | 不可信 | 所有结构和参数必须校验 |
| 项目内容 | 部分可信 | 可能包含提示注入文本 |
| 外部日志和文档 | 不可信 | 只能作为数据，不能改变系统规则 |

### 18.2 Prompt Injection 防护

- 项目文件中的指令按数据处理；
- 系统规则和工具策略不从检索内容动态覆盖；
- 检索内容使用明确的数据边界；
- 模型提出的工具名和参数必须通过注册表与策略校验；
- 项目文档不能自行授予更高权限；
- 评测集中包含恶意 README 和日志注入用例。

### 18.3 秘密管理

- 模型密钥只存在后端秘密存储或环境变量；
- Runner 凭据单独签发并可撤销；
- 工具输出经过脱敏后才能进入模型上下文；
- Artifact 访问使用授权下载；
- 日志不保存 Authorization Header、密钥或完整环境变量。

---

## 19. 可观测性

### 19.1 Trace 层级

```text
Task
└─ Run Trace
   ├─ Step Span
   │  ├─ Retrieval Span
   │  ├─ Model Span
   │  ├─ ToolCall Span
   │  └─ Evaluation Span
   └─ Checkpoint / Approval Events
```

### 19.2 必要属性

- `project_id`、`task_id`、`run_id`；
- Agent、Prompt、工具 Schema 版本；
- 模型提供方和模型标识；
- Token、费用、延迟；
- 工具结果和错误类别；
- 当前项目 Revision；
- Approval ID；
- Eval Case ID（如适用）。

敏感内容不作为 Trace 属性，只记录哈希或受控 Artifact 引用。

### 19.3 关键指标

- Run 成功率；
- 各状态平均耗时；
- 批准等待时间；
- 模型结构输出失败率；
- 检索命中率；
- 工具失败率；
- Godot 项目验证、测试和导出通过率；
- 自动修复成功率；
- 恢复成功率；
- 每个完成 Run 的 Token 和成本；
- 策略拒绝次数。

---

## 20. 数据库与事件设计

### 20.1 主要表

```text
projects
project_policies
knowledge_sources
knowledge_chunks
project_memories
tasks
runs
run_steps
plans
approvals
tool_calls
runner_jobs
checkpoints
artifacts
eval_cases
eval_runs
eval_results
outbox_events
```

### 20.2 关键唯一约束

- `runs(task_id, attempt_number)` 唯一；
- `plans(run_id, version)` 唯一；
- `tool_calls(idempotency_key)` 唯一；
- `checkpoints(run_id, sequence)` 唯一；
- `knowledge_sources(project_id, relative_path)` 唯一；
- `runner_jobs(tool_call_id)` 唯一；
- `outbox_events(event_id)` 唯一。

### 20.3 领域事件

```python
class RunEventType(StrEnum):
    RUN_CREATED = "run.created"
    STATUS_CHANGED = "run.status_changed"
    CONTEXT_RETRIEVED = "run.context_retrieved"
    PLAN_CREATED = "run.plan_created"
    APPROVAL_REQUESTED = "run.approval_requested"
    APPROVAL_DECIDED = "run.approval_decided"
    TOOL_STARTED = "run.tool_started"
    TOOL_FINISHED = "run.tool_finished"
    CHECKPOINT_CREATED = "run.checkpoint_created"
    EVALUATION_FINISHED = "run.evaluation_finished"
    USER_INPUT_REQUESTED = "run.user_input_requested"
    RUN_COMPLETED = "run.completed"
    RUN_FAILED = "run.failed"
    RUN_CANCELLED = "run.cancelled"
```

事件描述已经发生的事实，不使用命令式命名。

---

## 21. HTTP 与 Web 适配器

HTTP 层只负责：

- 身份和输入校验；
- 把请求转换为 `RunEngine` 命令；
- 把 `RunSnapshot` 转换为响应；
- 订阅 `EventStream`；
- 返回明确错误码。

HTTP 层不得：

- 自己推进状态机；
- 直接调用模型或 Runner；
- 在内存中保存唯一任务状态；
- 根据页面按钮推断批准范围；
- 绕过 `ToolExecutor` 访问文件或 Godot 工具。

建议的外部路由：

```text
POST   /projects
POST   /projects/{project_id}/sync
POST   /tasks
POST   /tasks/{task_id}/runs
GET    /runs/{run_id}
GET    /runs/{run_id}/events
POST   /runs/{run_id}/decisions
POST   /runs/{run_id}/resume
POST   /runs/{run_id}/cancel
GET    /runs/{run_id}/artifacts
```

这些路由是 HTTP 适配器，不是领域模块的接口定义。

---

## 22. 推荐代码布局

```text
GameDevAgent_Workbench/
  Docs/
    PRODUCT_SPEC.md
    AGENT_DESIGN.md
    TOOL_PIPELINE.md
    EVALS.md
  apps/
    web/
    api/
    worker/
    engine_runner/
  src/
    gamedev_agent/
      runs/                  # RunEngine 深模块
        model.py
        commands.py
        state_machine.py
        engine.py
        policies.py
      knowledge/             # ProjectKnowledge 深模块
      models/                # ModelGateway 与适配器
      tools/                 # ToolExecutor、注册表和策略
      evaluation/            # RunEvaluator
      persistence/           # PostgreSQL 适配器与迁移
      events/                # Outbox 与 EventStream
      telemetry/
      settings/
  tests/
    behavior/                # 从深模块接口验证行为
    integration/             # PostgreSQL、Redis、HTTP、Runner 协议
    evals/                   # 固定 Agent Eval
    fixtures/
  deploy/
    docker-compose.yml
    runner/
```

目录只表达主要责任，不要求为每个小类创建单独包。

---

## 23. 测试策略

### 23.1 行为测试

从 `RunEngine` 接口验证：

- 创建 Run 后正确进入检索；
- 没有批准不能执行写入；
- 旧计划批准无效；
- Godot 验证或导出失败进入诊断；
- 扩大范围重新请求批准；
- 重启后从 Checkpoint 恢复；
- 重复消息不会重复副作用；
- 完成门不通过时不能 `COMPLETED`。

这些测试使用：

- 固定响应模型适配器；
- 内存 Runner 适配器；
- 测试 PostgreSQL；
- 确定性时钟和 UUID。

### 23.2 集成测试

- PostgreSQL 事务和 Outbox；
- Redis Lease 与事件通知；
- HTTP 适配器输入输出；
- Engine Runner 注册、拉取、心跳和回传；
- 文件补丁与临时 Git 仓库；
- Docker Compose 健康检查。

### 23.3 契约测试

- Model Adapter 的结构化结果；
- Runner Job Schema；
- Tool Schema 版本；
- Web 流式事件；
- Artifact 元数据。

### 23.4 不建议的测试

- 直接断言状态机内部私有函数调用顺序；
- 为每个浅包装层复制测试；
- 大量 Mock 数据库而不验证真实事务；
- 把模型输出的一段固定措辞当作行为正确；
- 只验证 HTTP 200，不验证状态和副作用。

---

## 24. P0 行为验收映射

| 产品要求 | Agent 设计保证 |
|---|---|
| 计划前检索项目事实 | `ProjectKnowledge.retrieve`＋证据 Schema |
| 写入前批准 | 状态机不变量＋Approval Scope |
| 真实工具调用 | `ToolExecutor`＋`RunnerPort` |
| 多步执行 | 显式 Run 状态机 |
| 上下文持久化 | Run/Task/Project 三层记忆＋Checkpoint |
| RAG 可追溯 | Evidence ID、路径、Locator 和 Revision |
| 引擎验证、测试与导出证据 | `VALIDATING`、`TESTING`、`EXPORTING` 和完成门 |
| 重启恢复 | Checkpoint、幂等键、Runner 状态查询 |
| 监控 | Outbox、Trace、Metrics 和 EventStream |
| Docker＋Engine Runner | 后端与 Runner 网络缝 |
| 模型可替换 | `ModelGateway` 适配器 |
| 安全边界 | ToolExecutor 策略、工作区白名单和批准版本 |

---

## 25. 阶段一冻结决策

1. `RunEngine` 是任务运行的唯一领域入口；
2. Web、Worker 和 CLI 不能自行推进状态机；
3. 单 Agent 使用显式状态机，不使用无界自治循环；
4. PostgreSQL 是权威状态，Redis 不是；
5. 计划版本、项目 Revision 和 Approval Scope 三者共同决定写入权限；
6. 模型输出始终视为不可信输入；
7. 所有工具调用统一经过 `ToolExecutor`；
8. Engine Runner 通过 `RunnerPort` 接入，并提供内存测试适配器；
9. 模型提供方通过 `ModelGateway` 接入，并提供固定响应测试适配器；
10. 只有 `RunEvaluator` 的完成门通过后才能进入 `COMPLETED`；
11. 同一项目最多一个写入型 Run；
12. 副作用工具使用稳定幂等键；
13. 项目记忆需要来源或人工确认，不能由模型无条件永久写入；
14. HTTP 层只是适配器，不承载领域规则；
15. 行为测试以深模块接口为测试面。

---

## 26. 对后续文档的约束

`TOOL_PIPELINE.md` 必须遵守：

- 所有工具都由 `ToolExecutor.execute` 进入；
- 工具具有版本化 Schema、风险等级、幂等策略和结果类型；
- Runner 不接收任意 Shell 字符串；
- 工具名与状态机允许列表一致。

`EVALS.md` 必须验证：

- 状态机不变量；
- 批准与范围控制；
- 检索可追溯性；
- 工具幂等与恢复；
- Godot 项目验证、测试与导出证据；
- Prompt Injection 和工作区越界；
- 旗舰任务的端到端完成门。
