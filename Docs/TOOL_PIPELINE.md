# GameDev Agent Workbench 工具管线设计

> 文档版本：0.1
> 上游文档：`PRODUCT_SPEC.md`、`AGENT_DESIGN.md`
> 所属阶段：阶段 1——真实工具调用与 Windows Runner 设计
> 首个验证项目：《潮汐叠岛》（TideStack）
> 设计目标：让 Agent 以结构化、受控、可审计、可恢复的方式调用文件、Git、UE 编译和测试工具

---

## 1. 文档目标

本文定义：

- Agent 可见的 P0/P1 工具目录；
- 工具命名、Schema 与版本规则；
- `ToolExecutor` 的验证和执行管线；
- 工具风险等级和批准规则；
- 工作区沙盒和路径安全；
- Windows Runner 的注册、拉取、执行和回传协议；
- 工具幂等、超时、取消和结果未知处理；
- 文件、Git、UE 构建、UE 测试和报告工具的契约；
- Artifact、日志、脱敏和审计；
- 工具契约测试和 P0 验收标准。

本文不定义 Agent 状态机细节，状态迁移以 `AGENT_DESIGN.md` 为准；不定义评测样本，评测以 `EVALS.md` 为准。

---

## 2. 核心设计结论

### 2.1 模型永远不能执行任意命令

模型只能输出注册工具名和符合 Schema 的参数：

```json
{
  "tool_name": "ue.build",
  "tool_version": "1.0",
  "input": {
    "project_id": "tidestack",
    "target": "TideStackEditor",
    "platform": "Win64",
    "configuration": "Development"
  }
}
```

模型不能提交：

- 任意 PowerShell、CMD 或 Bash 字符串；
- 自定义可执行文件路径；
- 任意工作目录；
- 任意环境变量；
- 未登记的 UE 命令行参数；
- 包含管道、重定向、命令替换或通配展开的脚本。

### 2.2 所有副作用经过一个深模块

所有工具调用统一进入：

```python
class ToolExecutor:
    async def execute(self, request: ToolRequest) -> ToolResult: ...
```

该模块隐藏：

- 工具注册表查询；
- Schema 校验；
- 风险和批准检查；
- 路径规范化；
- 幂等键分配；
- Runner Job 创建；
- 结果标准化；
- Artifact 保存；
- 审计和 Trace。

Web、Worker、模型适配器和评测代码不得绕过它直接访问 Runner。

### 2.3 Runner 主动拉取任务

Docker 后端不直接远程执行 Windows 命令。Windows Runner 主动建立 HTTPS 连接、拉取已批准任务、执行注册工具并回传结果。

这样可以：

- 避免对外暴露 Windows 远程执行端口；
- 让 Runner 在本机再次检查权限；
- 在网络中断时保留本地执行记录；
- 让后端与 UE 安装路径解耦。

### 2.4 写入发生在独立 Agent 工作区

首版写入型 Run 默认不直接修改开发者正在使用的主工作区，而是：

```text
注册项目主工作区
→ 固定基线 Revision
→ Runner 创建独立 Agent 工作区
→ 在 Agent 工作区应用补丁
→ 编译和测试
→ 生成最终 Diff / Patch Artifact
→ 由用户决定是否应用回主工作区
```

P0 不自动合并回主工作区。这样能够降低并发编辑、误覆盖和失败恢复风险。

---

## 3. 工具管线总览

```mermaid
flowchart LR
    Model[模型输出 ToolIntent] --> Engine[RunEngine]
    Engine --> Executor[ToolExecutor]
    Executor --> Registry[ToolRegistry]
    Executor --> Schema[Schema Validator]
    Executor --> Policy[ToolPolicy]
    Executor --> Idempotency[Idempotency Store]
    Executor --> Dispatch[Tool Dispatcher]
    Dispatch --> Backend[Backend Adapter]
    Dispatch --> RunnerPort[RunnerPort]
    RunnerPort --> Runner[Windows Runner]
    Runner --> Workspace[Agent 工作区]
    Runner --> UE[UE 工具链]
    Backend --> Normalize[Result Normalizer]
    Runner --> Normalize
    Normalize --> Artifact[Artifact Store]
    Normalize --> Audit[ToolCall / Trace / Audit]
    Normalize --> Engine
```

执行顺序固定为：

1. 解析 `ToolIntent`；
2. 查找工具定义和版本；
3. 校验输入 Schema；
4. 规范化项目、路径和参数；
5. 检查当前 Run Step 是否允许该工具；
6. 检查风险等级和批准范围；
7. 检查预算、调用次数和超时；
8. 生成或查找幂等键；
9. 分派到后端实现或 Windows Runner；
10. 标准化结果；
11. 保存 ToolCall、Artifact、日志与指标；
12. 返回 `RunEngine` 决定下一状态。

任何一步失败都不能跳过后续安全检查直接执行。

---

## 4. 工具命名与版本

### 4.1 命名格式

```text
<namespace>.<action>
```

P0 namespace：

- `fs`：文件和文本工作区；
- `git`：版本控制只读与受控本地提交；
- `ue`：Unreal Engine 构建和测试；
- `artifact`：结果产物读取；
- `run`：Runner Job 状态查询与取消，仅由状态机调用。

示例：

```text
fs.list
fs.search
fs.read
fs.apply_patch
git.status
git.diff
ue.build
ue.test.run
```

### 4.2 版本格式

工具使用 `major.minor`：

- Major：不兼容的输入、结果或行为改变；
- Minor：向后兼容地增加可选字段或结果信息。

模型 Prompt 引用工具 Major 版本；具体 Minor 由注册表协商。

### 4.3 工具定义

```python
@dataclass(frozen=True)
class ToolDefinition:
    name: str
    version: str
    description: str
    input_schema: dict
    output_schema: dict
    risk: ToolRisk
    allowed_steps: frozenset[RunStatus]
    execution_location: Literal["backend", "runner"]
    default_timeout_seconds: int
    max_timeout_seconds: int
    idempotency: IdempotencyMode
    artifact_policy: ArtifactPolicy
```

工具描述用于帮助模型选择，不承担安全规则。真正的限制位于 `ToolPolicy` 和 Runner 实现中。

---

## 5. 通用请求与结果契约

### 5.1 `ToolRequest`

```python
@dataclass(frozen=True)
class ToolRequest:
    tool_call_id: UUID
    run_id: UUID
    step_id: UUID
    project_id: UUID
    tool_name: str
    tool_version: str
    input: dict[str, JsonValue]
    plan_version: int | None
    approval_id: UUID | None
    project_revision: str
    idempotency_key: str
    requested_timeout_seconds: int | None
    requested_at: datetime
```

调用者不能自行指定工作区绝对路径、Runner ID 或秘密。

### 5.2 `ToolResult`

```python
@dataclass(frozen=True)
class ToolResult:
    tool_call_id: UUID
    outcome: ToolOutcome
    summary: str
    data: dict[str, JsonValue]
    artifacts: tuple[ArtifactRef, ...]
    warnings: tuple[ToolWarning, ...]
    error: ToolError | None
    started_at: datetime
    finished_at: datetime
    duration_ms: int
    runner_job_id: UUID | None
```

### 5.3 结果枚举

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

### 5.4 错误结构

```python
class ToolErrorCode(StrEnum):
    INVALID_INPUT = "invalid_input"
    UNSUPPORTED_VERSION = "unsupported_version"
    STEP_NOT_ALLOWED = "step_not_allowed"
    APPROVAL_REQUIRED = "approval_required"
    APPROVAL_SCOPE_MISMATCH = "approval_scope_mismatch"
    PATH_OUTSIDE_WORKSPACE = "path_outside_workspace"
    PATH_NOT_ALLOWED = "path_not_allowed"
    PROJECT_REVISION_CONFLICT = "project_revision_conflict"
    CONTENT_HASH_CONFLICT = "content_hash_conflict"
    NOT_FOUND = "not_found"
    PROCESS_FAILED = "process_failed"
    RUNNER_UNAVAILABLE = "runner_unavailable"
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    ARTIFACT_UPLOAD_FAILED = "artifact_upload_failed"
    RESULT_UNKNOWN = "result_unknown"
    INTERNAL_ERROR = "internal_error"
```

错误包含：

- 稳定错误码；
- 面向用户的安全摘要；
- 面向诊断的 Artifact 引用；
- 是否可重试；
- 重试前必须满足的条件；
- 不包含秘密的结构化详情。

---

## 6. 风险等级与批准矩阵

### 6.1 风险等级

```python
class ToolRisk(StrEnum):
    R0_READ_ONLY = "r0_read_only"
    R1_BOUNDED_WRITE = "r1_bounded_write"
    R2_CONTROLLED_EXECUTION = "r2_controlled_execution"
    R3_HIGH_IMPACT = "r3_high_impact"
    R4_PROHIBITED = "r4_prohibited"
```

| 等级 | 含义 | 示例 |
|---|---|---|
| R0 | 不改变项目状态 | 搜索、读取、Git Diff、读取日志 |
| R1 | 在批准路径内产生可恢复文本修改 | 应用补丁、生成测试文件 |
| R2 | 运行已注册程序，可能耗时或生成中间产物 | UE 编译、自动测试、格式检查 |
| R3 | 对开发流程影响较大 | 本地提交、Shipping 构建、安装插件 |
| R4 | 首版永远禁止 | Push、强制 Reset、Clean、删除分支、任意 Shell |

### 6.2 批准规则

| 风险 | 默认批准规则 |
|---|---|
| R0 | 不需批准，但受路径和 Step 限制 |
| R1 | 必须绑定有效 Plan 和 Approval Scope |
| R2 | 必须在已批准计划中声明；超出默认时限时再次批准 |
| R3 | 每次单独批准，不能由计划中的泛化描述授权 |
| R4 | 策略拒绝，不提供批准入口 |

### 6.3 Approval Scope 检查

执行 R1/R2/R3 工具前检查：

- Approval 存在且状态为 approved；
- Approval 的 `plan_version` 等于当前计划；
- `project_revision` 等于计划基线；
- 工具名存在于 `allowed_tools`；
- 路径属于 `allowed_paths` 且不属于 `forbidden_paths`；
- 补丁文件数和行数没有超过批准上限；
- Approval 未过期；
- 项目写入 Lease 仍归当前 Run；
- 当前 Step 允许该工具。

---

## 7. 工作区模型

### 7.1 三种目录

| 目录 | 用途 | Agent 权限 |
|---|---|---|
| Registered Project Root | 开发者主项目，只用于确定基线与只读索引 | 默认只读 |
| Agent Workspace | 某个写入型 Run 的独立工作区 | 按 Approval Scope 读写 |
| Artifact Staging | 临时日志、补丁和测试结果 | Runner 写、后端受控读取 |

### 7.2 Agent Workspace 创建

P0 要求注册项目处于 Git 仓库内。写入型 Run 开始时：

1. 检查主工作区 Revision；
2. 检查是否存在影响基线的未提交修改；
3. 固定 Commit SHA；
4. 在 Runner 配置的工作区父目录创建独立 Git Worktree；
5. 记录工作区 ID、绝对路径和 Commit SHA；
6. 后续工具只接收工作区 ID，不接收绝对路径；
7. Run 结束后保留到用户确认或保留期结束。

如果项目不能使用 Git Worktree，P0 拒绝写入型 Run；查询型任务仍可运行。

### 7.3 工作区状态

```python
class WorkspaceStatus(StrEnum):
    CREATING = "creating"
    READY = "ready"
    DIRTY = "dirty"
    BUILDING = "building"
    PRESERVED = "preserved"
    RELEASED = "released"
    ERROR = "error"
```

### 7.4 工作区释放

P0 不自动删除未确认的工作区。只有满足以下条件才允许释放：

- Run 已终止；
- 没有运行中的 Runner Job；
- Diff 已保存为 Artifact；
- 用户明确确认释放或超过配置保留期；
- 实际路径再次解析并确认位于 Runner 工作区父目录；
- 删除动作由 Runner 内部实现，不接受模型提供的路径。

---

## 8. Windows 路径安全

### 8.1 路径输入规则

Agent 工具只接受相对于 Agent Workspace 的 POSIX 风格相对路径，例如：

```text
Source/TideStack/Tide/TideSubsystem.cpp
```

拒绝：

- 绝对路径；
- `..`；
- `~`；
- 环境变量；
- UNC 路径；
- Windows 设备路径；
- 备用数据流 `file.txt:stream`；
- 空路径段；
- 控制字符；
- 解析后经过符号链接或 Reparse Point 跳出工作区的路径。

### 8.2 规范化算法

1. 验证输入是相对路径；
2. 把 `/` 转换为平台分隔符；
3. 拒绝保留设备名；
4. 与 Runner 记录的工作区根目录组合；
5. 获取规范化绝对路径；
6. 逐级检查 Reparse Point；
7. 使用不区分大小写的路径比较确认仍在工作区内；
8. 检查扩展名和项目策略；
9. 检查 Approval Scope；
10. 执行前再次确认。

### 8.3 P0 可写扩展名

默认允许：

```text
.h .hpp .cpp .cc .cxx
.Build.cs .Target.cs
.ini
.md .txt .json .yaml .yml
.py
```

`.py` 只允许写入已配置的编辑器自动化目录，不能写入任意启动目录。二进制文件、`.uasset` 和 `.umap` 默认拒绝。

---

## 9. Runner 协议

### 9.1 Runner 身份

每个 Runner 拥有：

- `runner_id`；
- 独立凭据；
- 显示名称；
- 操作系统和版本；
- Runner 软件版本；
- 已注册项目；
- 工具能力清单；
- UE 安装清单；
- 最近心跳和状态。

### 9.2 Capability Manifest

```json
{
  "runner_version": "0.1.0",
  "os": "windows",
  "architecture": "x86_64",
  "tools": [
    {"name": "fs.read", "versions": ["1.0"]},
    {"name": "fs.apply_patch", "versions": ["1.0"]},
    {"name": "git.diff", "versions": ["1.0"]},
    {"name": "ue.build", "versions": ["1.0"]},
    {"name": "ue.test.run", "versions": ["1.0"]}
  ],
  "engines": [
    {"engine_id": "ue5-main", "version": "5.x"}
  ],
  "projects": ["tidestack"]
}
```

Manifest 不上报绝对安装路径给模型。

### 9.3 Runner Job 状态

```python
class RunnerJobStatus(StrEnum):
    QUEUED = "queued"
    LEASED = "leased"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCEL_REQUESTED = "cancel_requested"
    CANCELLED = "cancelled"
    RESULT_UNKNOWN = "result_unknown"
```

### 9.4 拉取流程

```mermaid
sequenceDiagram
    participant R as Windows Runner
    participant B as Backend
    participant W as Agent Workspace
    R->>B: Register / Heartbeat / Capabilities
    R->>B: Poll eligible job
    B-->>R: Leased structured job
    R->>R: Revalidate tool, project, policy and paths
    R->>B: Job accepted
    R->>W: Execute registered tool
    loop During execution
        R->>B: Heartbeat + progress + log cursor
    end
    R->>B: Final result + artifact metadata
    B-->>R: Result committed acknowledgment
```

### 9.5 Lease

- Job Lease 有唯一 Token 和过期时间；
- Runner 周期性续租；
- 后端在 Lease 未过期时不把 Job 发给其他 Runner；
- Lease 过期不代表进程一定停止，状态变为 `RESULT_UNKNOWN`；
- 后端必须先与原 Runner 对账，不能直接重发副作用 Job。

### 9.6 Runner 传输路由

```text
POST /runner/v1/register
POST /runner/v1/heartbeat
POST /runner/v1/jobs/poll
POST /runner/v1/jobs/{job_id}/accept
POST /runner/v1/jobs/{job_id}/progress
POST /runner/v1/jobs/{job_id}/complete
POST /runner/v1/jobs/{job_id}/fail
POST /runner/v1/jobs/{job_id}/reconcile
```

路由是 HTTPS 适配器的一部分，RunnerPort 的领域接口保持不变。

---

## 10. Runner 执行安全

### 10.1 进程启动

Runner 只根据工具实现组装：

- 固定可执行文件；
- 参数数组；
- 固定或由项目配置映射的工作目录；

禁止把模型文本交给 Shell 解析。进程启动不使用 `shell=True` 或等价行为。

### 10.2 环境变量

每个工具拥有允许环境变量列表。默认不继承完整用户环境；只传递 UE 构建所需的最小环境。

### 10.3 进程树与取消

- Runner 记录根进程和子进程；
- Job 使用 Windows Job Object 或等价机制管理进程树；
- 取消先尝试正常终止；
- 超时后执行受控强制终止；
- 终止结果写入本地执行记录；
- 如果不能确认进程已结束，结果为 `RESULT_UNKNOWN`。

### 10.4 本地审计

Runner 本地保存：

- Job ID；
- 工具名和版本；
- 规范化参数哈希；
- 工作区 ID；
- 开始结束时间；
- 进程退出码；
- 日志文件和哈希；
- 最终回传状态。

审计记录不包含模型密钥或后端数据库凭据。

---

## 11. P0 工具目录

### 11.1 总表

| 工具 | 风险 | 位置 | 默认 Step | P0 |
|---|---|---|---|---|
| `fs.list` | R0 | Runner | 检索、规划、诊断 | 是 |
| `fs.search` | R0 | Runner | 检索、规划、诊断 | 是 |
| `fs.read` | R0 | Runner | 检索、规划、修改、诊断 | 是 |
| `fs.stat` | R0 | Runner | 所有非终态 | 是 |
| `fs.apply_patch` | R1 | Runner | 修改、诊断 | 是 |
| `git.status` | R0 | Runner | 规划、修改、评测 | 是 |
| `git.diff` | R0 | Runner | 修改、评测、报告 | 是 |
| `git.log` | R0 | Runner | 检索、规划、诊断 | 是 |
| `git.commit` | R3 | Runner | 报告前 | 可选 P0 |
| `ue.build` | R2 | Runner | 构建 | 是 |
| `ue.test.list` | R0/R2 | Runner | 规划、测试 | 是 |
| `ue.test.run` | R2 | Runner | 测试 | 是 |
| `ue.commandlet.run` | R2/R3 | Runner | 修改、测试 | P1 |
| `artifact.read` | R0 | Backend | 诊断、评测、报告 | 是 |
| `run.job.inspect` | R0 | Backend | 恢复、构建、测试 | 是 |
| `run.job.cancel` | R2 | Backend/Runner | 取消、超时 | 是 |

`run.*` 工具只允许状态机调用，不暴露给模型自由选择。

---

## 12. 文件工具

### 12.1 `fs.list@1.0`

用途：列出工作区中的文件和目录。

输入：

```json
{
  "workspace_id": "uuid",
  "path": "Source/TideStack",
  "max_depth": 2,
  "include_hidden": false,
  "limit": 500,
  "cursor": null
}
```

限制：

- `max_depth` 上限 5；
- 默认忽略 `Binaries`、`DerivedDataCache`、`Intermediate`、`Saved`；
- 结果分页；
- 不返回绝对路径。

输出包含相对路径、类型、大小、修改时间和内容哈希（对小文本文件）。

### 12.2 `fs.search@1.0`

用途：在允许文本文件中进行精确搜索。

输入：

```json
{
  "workspace_id": "uuid",
  "query": "UTSTideSubsystem",
  "paths": ["Source", "Docs"],
  "file_globs": ["*.h", "*.cpp", "*.md"],
  "case_sensitive": true,
  "literal": true,
  "max_results": 100
}
```

限制：

- P0 仅支持文本或受控正则；
- 结果截断时明确返回 `truncated=true`；
- 每条结果包含相对路径、行号和有限上下文；
- 不搜索忽略目录和二进制文件。

### 12.3 `fs.read@1.0`

用途：读取文本文件的全部或指定行段。

输入：

```json
{
  "workspace_id": "uuid",
  "path": "Source/TideStack/Tide/TideSubsystem.cpp",
  "start_line": 1,
  "end_line": 240,
  "expected_hash": null
}
```

限制：

- 默认单次最多 500 行和 256 KB；
- 超限必须分页；
- 检测编码并标准化为 UTF-8 文本返回；
- 读取前后记录内容哈希；
- 敏感文件策略可拒绝读取。

### 12.4 `fs.stat@1.0`

用途：查询文件或目录元数据，用于冲突检测和恢复。

输出包括：

- 是否存在；
- 类型；
- 大小；
- 修改时间；
- 内容哈希；
- 是否为 Reparse Point；
- 是否允许当前 Run 读取或写入。

### 12.5 `fs.apply_patch@1.0`

用途：在批准范围内应用 Unified Diff。

输入：

```json
{
  "workspace_id": "uuid",
  "patch": "*** unified diff content ***",
  "expected_files": [
    {
      "path": "Source/TideStack/Tide/TideSubsystem.cpp",
      "before_hash": "sha256:..."
    }
  ],
  "allow_create": true,
  "allow_delete": false
}
```

执行流程：

1. 解析补丁，不交给 Shell；
2. 枚举所有受影响路径；
3. 校验路径、扩展名、批准范围、文件数和行数；
4. 校验 `before_hash`；
5. 在临时副本上预演全部 Hunk；
6. 预演全部成功后写入 Agent Workspace；
7. 重新读取并计算 `after_hash`；
8. 生成规范化 Diff Artifact；
9. 记录工作区状态和幂等结果。

P0 规则：

- 默认最多修改 5 个文件；
- 默认增加和删除合计不超过 500 行；
- 不允许文件删除；
- 不允许二进制补丁；
- 不允许改变文件到工作区外的链接；
- Hunk 上下文不匹配时整体失败，不做模糊应用；
- 若执行进程异常结束，恢复时必须比较 Diff 哈希。

输出：

- 实际修改文件；
- 每个文件修改前后哈希；
- 增删行数；
- Diff Artifact；
- 是否与计划范围完全一致。

---

## 13. Git 工具

### 13.1 `git.status@1.0`

用途：读取 Agent Workspace 的 Git 状态。

固定执行等价于非交互式 porcelain 状态，不接收任意参数。输出结构化文件状态、当前 Commit 和分支信息。

### 13.2 `git.diff@1.0`

输入：

```json
{
  "workspace_id": "uuid",
  "scope": "working_tree",
  "paths": [],
  "context_lines": 3,
  "max_bytes": 1048576
}
```

`scope` 只能为注册枚举：

- `working_tree`；
- `staged`；
- `baseline_to_working_tree`。

输出 Diff Artifact、文件统计和是否截断。

### 13.3 `git.log@1.0`

用途：查询特定文件或模块的有限历史。

限制：

- 最大 50 条；
- 不允许执行自定义格式字符串；
- 不允许访问工作区之外仓库；
- 输出 Commit、时间、作者显示名、标题和关联路径。

### 13.4 `git.commit@1.0`

风险：R3，首版可选。

要求：

- 单独批准；
- 工作区无未追踪二进制文件；
- 编译和目标测试已通过；
- 提交只包含计划内路径；
- Commit Message 由固定模板和任务摘要生成；
- 不签名、不 Push、不创建 Tag。

输出 Commit SHA 和包含文件。失败不自动修改 Git 配置。

### 13.5 永久禁止的 Git 操作

不注册以下工具：

- Push；
- Reset；
- Clean；
- Checkout 覆盖文件；
- 删除分支；
- Force；
- 修改远端地址；
- 修改全局 Git 配置。

---

## 14. UE 构建工具

### 14.1 `ue.build@1.0`

输入：

```json
{
  "workspace_id": "uuid",
  "engine_id": "ue5-main",
  "project_file": "TideStack.uproject",
  "target": "TideStackEditor",
  "platform": "Win64",
  "configuration": "Development",
  "clean": false,
  "timeout_seconds": 1800
}
```

### 14.2 枚举限制

- `engine_id` 必须已由 Runner 注册；
- `project_file` 必须位于工作区根目录或项目策略允许位置；
- `target` 必须在项目配置白名单；
- P0 `platform` 仅允许 `Win64`；
- P0 `configuration` 允许 `Development` 和 `DevelopmentEditor` 映射；
- `clean=true` 在 P0 禁止，因为可能大范围删除构建产物；
- 超时不超过 Runner 项目策略上限。

### 14.3 执行与结果

Runner 根据项目配置组装 UnrealBuildTool 参数数组。返回：

```json
{
  "build_status": "failed",
  "exit_code": 6,
  "target": "TideStackEditor",
  "duration_ms": 132042,
  "first_error": {
    "code": "C2039",
    "message": "...",
    "relative_path": "Source/.../TideSubsystem.cpp",
    "line": 88
  },
  "error_count": 3,
  "warning_count": 12,
  "log_artifact_id": "uuid",
  "diagnostic_artifact_id": "uuid"
}
```

构建日志解析器应尽量提取第一处根因，但始终保留完整日志 Artifact。

### 14.4 构建缓存

- Agent Workspace 可以复用项目配置允许的共享 Derived Data Cache；
- 不共享可能导致源码结果混淆的中间目录，除非验证安全；
- 缓存命中不改变完成标准；
- 缓存清理不暴露为 Agent 工具。

---

## 15. UE 测试工具

### 15.1 `ue.test.list@1.0`

用途：列出项目注册的 Automation Test。

输入：

```json
{
  "workspace_id": "uuid",
  "engine_id": "ue5-main",
  "project_file": "TideStack.uproject",
  "filter": "TideStack"
}
```

输出测试名称、类别、Flags 和发现状态。结果可缓存，但项目 Revision 改变后失效。

### 15.2 `ue.test.run@1.0`

输入：

```json
{
  "workspace_id": "uuid",
  "engine_id": "ue5-main",
  "project_file": "TideStack.uproject",
  "tests": [
    "TideStack.Tide.PauseRecipeDuringStorm"
  ],
  "execution_mode": "editor_commandline",
  "timeout_seconds": 1200
}
```

限制：

- 测试名必须来自发现列表或项目策略允许前缀；
- P0 不允许 `*` 运行全部测试，除非计划明确批准；
- 测试进程使用独立日志目录；
- 不允许把自然语言直接拼接进 UE 命令行。

输出：

```json
{
  "test_status": "passed",
  "total": 1,
  "passed": 1,
  "failed": 0,
  "skipped": 0,
  "tests": [
    {
      "name": "TideStack.Tide.PauseRecipeDuringStorm",
      "status": "passed",
      "duration_ms": 502,
      "errors": []
    }
  ],
  "report_artifact_id": "uuid",
  "log_artifact_id": "uuid"
}
```

### 15.3 测试完成判定

- 进程退出码和 UE 测试报告必须一致；
- 发现 0 个目标测试视为失败，不视为通过；
- 日志中发生崩溃或 Fatal Error 视为失败；
- 超时视为 `TIMED_OUT`；
- 报告缺失且无法确认结果时视为 `UNKNOWN`。

---

## 16. Commandlet 与编辑器自动化（P1）

`ue.commandlet.run` 不接受任意 Commandlet 名。项目策略显式注册：

```yaml
commandlets:
  - id: validate_assets
    executable: UnrealEditor-Cmd.exe
    commandlet: ResavePackages
    allowed_args:
      project_only: true
      allow_save: false
```

P1 可注册：

- 蓝图编译检查；
- Data Asset ID 唯一性检查；
- 资产引用验证；
- 截图生成；
- 注册的 Unreal Python 编辑器脚本。

任何会批量保存资产的命令默认为 R3，并需要独立批准。

---

## 17. 后端内部工具

### 17.1 `artifact.read@1.0`

用途：读取已经保存的日志、Diff 或测试报告片段。

限制：

- 只能读取当前 Run 或明确关联项目的 Artifact；
- 大文件分页；
- 进入模型前脱敏；
- 二进制 Artifact 不直接进入模型。

### 17.2 `run.job.inspect@1.0`

仅状态机调用，用于恢复和对账。返回 Runner Job、Lease、心跳和本地结果摘要。

### 17.3 `run.job.cancel@1.0`

仅状态机调用。取消是请求，不保证立即成功。最终状态必须由 Runner 回传或对账确认。

---

## 18. 工具与 Run Step 映射

| 工具 | RETRIEVE | PLAN | APPROVAL | APPLY | BUILD | TEST | DIAGNOSE | EVAL |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `fs.list` | ✓ | ✓ |  | ✓ |  |  | ✓ |  |
| `fs.search` | ✓ | ✓ |  | ✓ |  |  | ✓ |  |
| `fs.read` | ✓ | ✓ |  | ✓ |  |  | ✓ | ✓ |
| `fs.stat` | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `fs.apply_patch` |  |  |  | ✓ |  |  | ✓ |  |
| `git.status` | ✓ | ✓ |  | ✓ | ✓ | ✓ | ✓ | ✓ |
| `git.diff` |  | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| `git.log` | ✓ | ✓ |  |  |  |  | ✓ |  |
| `ue.build` |  |  |  |  | ✓ |  |  |  |
| `ue.test.list` |  | ✓ |  |  |  | ✓ | ✓ |  |
| `ue.test.run` |  |  |  |  |  | ✓ |  |  |
| `artifact.read` |  |  |  |  | ✓ | ✓ | ✓ | ✓ |

表中的允许只代表 Step 层面，还必须通过风险、批准和路径检查。

---

## 19. 幂等设计

### 19.1 幂等模式

```python
class IdempotencyMode(StrEnum):
    PURE = "pure"
    RESULT_CACHED = "result_cached"
    REMOTE_RECONCILED = "remote_reconciled"
```

- `PURE`：只读工具可安全重复，但仍记录 ToolCall；
- `RESULT_CACHED`：同一幂等键直接返回已确认结果，例如补丁；
- `REMOTE_RECONCILED`：构建和测试需要查询 Runner Job，不能仅本地缓存判断。

### 19.2 幂等键

```text
sha256(
  run_id
  + step_sequence
  + tool_name
  + major_version
  + canonical_json(normalized_input)
)
```

模型不能提供幂等键。路径规范化、默认值填充和排序在计算哈希前完成。

### 19.3 重复请求

| 已有状态 | 返回行为 |
|---|---|
| 未开始 | 创建 ToolCall 并执行 |
| 运行中 | 返回现有 ToolCall/Job 状态 |
| 已成功 | 返回已有结果和 Artifact |
| 已确定失败 | 根据失败分类决定是否创建新 Step，而非复用同一键重试 |
| 状态未知 | 对账，不重新执行 |

---

## 20. 超时与取消

### 20.1 超时层次

- 模型请求超时；
- 后端工具分派超时；
- Runner Job 接受超时；
- 工具进程执行超时；
- Artifact 上传超时；
- Run Step 总时限。

每层超时产生不同错误码，不能统一包装成“工具失败”。

### 20.2 取消流程

```mermaid
sequenceDiagram
    participant U as User/RunEngine
    participant B as Backend
    participant R as Runner
    U->>B: cancel Run
    B->>B: mark cancel requested
    B->>R: expose cancel request on heartbeat/poll
    R->>R: terminate registered process tree
    R->>B: cancelled or result unknown
    B->>B: persist final ToolResult
    B-->>U: final Run snapshot
```

取消不能删除日志和工作区；需要保留诊断证据。

---

## 21. Artifact 管线

### 21.1 Artifact 类型

```python
class ArtifactType(StrEnum):
    DIFF = "diff"
    PATCH = "patch"
    BUILD_LOG = "build_log"
    BUILD_DIAGNOSTICS = "build_diagnostics"
    TEST_REPORT = "test_report"
    TEST_LOG = "test_log"
    RUN_REPORT = "run_report"
    SCREENSHOT = "screenshot"
    INDEX_MANIFEST = "index_manifest"
```

### 21.2 Artifact 元数据

```python
@dataclass(frozen=True)
class ArtifactRef:
    artifact_id: UUID
    type: ArtifactType
    content_type: str
    size_bytes: int
    sha256: str
    storage_key: str
    created_by_tool_call_id: UUID
    redaction_status: str
    created_at: datetime
```

### 21.3 上传协议

- 小型结构化结果直接随 ToolResult 回传；
- 大型日志和报告分块上传；
- 每块带序号和哈希；
- 最终提交整体哈希；
- 后端确认保存后 ToolCall 才能成为已确认成功；
- 上传失败但本地结果存在时，Runner 保留并重试；
- 超过保留期仍未上传则标记失败，不伪装完成。

### 21.4 保留策略

P0 默认：

- 完成 Run 的计划、Diff、测试报告和最终报告长期保留；
- 完整构建日志至少保留 30 天；
- 失败和取消 Run 至少保留 14 天；
- Agent Workspace 由用户确认或保留期策略释放；
- 删除 Artifact 是运维行为，不是模型工具。

---

## 22. 日志、脱敏与模型上下文

### 22.1 日志分类

- Runner 进程原始日志；
- Runner 结构化事件；
- 后端 ToolCall 日志；
- 模型可用诊断摘要；
- 用户可下载 Artifact。

### 22.2 脱敏规则

进入模型或普通 Web 页面前处理：

- Authorization Header；
- API Key 和 Token 模式；
- Windows 用户目录中与任务无关的部分；
- 环境变量值；
- 远程仓库凭据；
- 邮箱或用户名等非必要信息；
- 项目策略声明的敏感路径和字符串。

脱敏后的内容保存新哈希，原始 Artifact 访问需要更高权限。

### 22.3 日志裁剪

诊断模型默认收到：

- 第一处错误前后有限窗口；
- 错误涉及文件；
- 当前 Diff；
- 编译目标和退出码；
- 完整日志 Artifact 引用。

模型可以请求其他日志片段，但不能一次加载无限日志。

---

## 23. Tool Policy 配置

项目策略使用版本化配置，例如：

```yaml
policy_version: 1
project_id: tidestack
read_paths:
  - Docs/**
  - Source/**
  - Config/**
write_paths:
  - Source/**
  - Config/**
  - Docs/**
forbidden_paths:
  - Content/**
  - Plugins/ThirdParty/**
  - Saved/**
  - Intermediate/**
allowed_extensions:
  - .h
  - .cpp
  - .ini
  - .md
build_targets:
  - TideStackEditor
test_prefixes:
  - TideStack.
limits:
  max_patch_files: 5
  max_patch_lines: 500
  max_build_seconds: 1800
  max_test_seconds: 1200
```

配置由用户或管理员修改，模型不能修改当前 Run 的策略。

---

## 24. 端到端执行流程

### 24.1 写入与验证

```mermaid
sequenceDiagram
    participant E as RunEngine
    participant X as ToolExecutor
    participant P as ToolPolicy
    participant RP as RunnerPort
    participant R as Windows Runner
    E->>X: fs.apply_patch ToolRequest
    X->>P: validate step/approval/paths/budget
    P-->>X: allowed
    X->>X: reserve idempotency key
    X->>RP: enqueue structured job
    RP-->>R: job available on poll
    R->>R: validate and apply patch in Agent Workspace
    R-->>RP: hashes + diff artifact
    RP-->>X: normalized result
    X-->>E: ToolResult succeeded
    E->>X: ue.build ToolRequest
    X->>RP: enqueue build job
    R->>R: run registered UBT command
    R-->>X: build result + log
    X-->>E: ToolResult
    E->>X: ue.test.run ToolRequest
    R-->>E: test result + report
```

### 24.2 策略拒绝

如果模型请求修改未批准文件：

1. ToolExecutor 规范化补丁涉及路径；
2. ToolPolicy 检测到 Approval Scope 不包含该路径；
3. 工具不进入 Runner 队列；
4. ToolCall 记录 `REJECTED_BY_POLICY`；
5. RunEngine 进入重新规划或等待批准；
6. Web 页面展示拒绝原因和未执行证据。

---

## 25. 工具完成条件

| 工具 | 成功条件 |
|---|---|
| `fs.read` | 返回内容与哈希；未发生路径越界 |
| `fs.search` | 查询执行完成；明确是否截断 |
| `fs.apply_patch` | 全部 Hunk 应用；哈希确认；Diff Artifact 保存 |
| `git.diff` | Diff 与工作区 Revision 对应；明确是否截断 |
| `ue.build` | 进程完成；退出码确认；日志 Artifact 保存 |
| `ue.test.run` | 目标测试被发现并执行；报告、退出码和日志一致 |
| `run.job.cancel` | Runner 确认取消；否则不是成功而是未知 |

工具成功不等于 Task 完成。Task 完成仍由 `RunEvaluator` 的完成门决定。

---

## 26. 契约与安全测试

### 26.1 每个工具必须具备的测试

- 有效输入成功；
- 缺少必填字段；
- 未知字段或错误类型；
- 不支持的版本；
- 非法路径；
- Approval 缺失或过期；
- 当前 Step 不允许；
- 超时；
- 取消；
- 重复幂等键；
- Runner 断连；
- Artifact 上传失败；
- 日志脱敏。

### 26.2 文件安全测试

- `../` 路径穿越；
- 大小写混淆；
- UNC 路径；
- Reparse Point/Junction；
- 备用数据流；
- 超长路径；
- 保留设备名；
- 非法编码；
- 二进制文件伪装；
- 补丁超出文件数和行数；
- 内容哈希冲突；
- 补丁中包含文件删除。

### 26.3 Runner 协议测试

- 注册和能力协商；
- 不兼容工具版本；
- Job Lease 到期；
- 重复接受 Job；
- 心跳中断；
- 结果在后端确认前重发；
- 取消竞态；
- Runner 重启后对账；
- 假 Runner 不能领取未授权项目 Job；
- Job 参数被本地再次拒绝。

---

## 27. P0 验收标准

### 27.1 工具注册与执行

- 工具定义可版本化注册；
- 未注册工具无法执行；
- 不支持版本返回明确错误；
- 每次调用产生 ToolCall 和 Trace；
- 模型无法提交任意 Shell。

### 27.2 权限与批准

- R0 仍受路径和 Step 限制；
- R1 必须绑定当前计划批准；
- 修改范围扩大后旧批准自动失效；
- R4 永远拒绝；
- Runner 本地进行第二次安全校验。

### 27.3 工作区

- 写入型 Run 使用独立 Agent Workspace；
- 主工作区默认不被修改；
- 项目 Revision 与工作区基线可追踪；
- Run 结束产生可下载 Patch/Diff；
- 未确认 Run 的工作区不自动删除。

### 27.4 UE 工具链

- Windows Runner 能执行一次真实 UE 编译；
- 构建失败返回第一处错误和完整日志；
- 能发现并执行指定 Automation Test；
- 0 个测试不能伪装成通过；
- 超时和取消能留下明确结果。

### 27.5 恢复

- 重复补丁请求不会应用两次；
- Runner 断连后不会立即重复构建；
- 服务重启后能够查询正在运行的 Job；
- 结果未知时进入对账而不是盲重试；
- Artifact 上传失败不会把工具标记为完全成功。

---

## 28. P1 扩展顺序

建议按以下顺序增加工具，而不是一次开放任意自动化：

1. 蓝图编译检查；
2. Data Asset 和内容引用校验；
3. 注册的 Unreal Python 脚本；
4. 截图生成与比较；
5. Win64 Development 构建；
6. Shipping 构建；
7. 受控地把验证后的 Patch 应用回主工作区；
8. 本地 Git Commit；
9. 资产批处理。

每增加一个工具，必须先增加 Schema、策略、Runner 实现、契约测试和 Eval Case。

---

## 29. 阶段一冻结决策

1. 模型不能执行任意 Shell，只能调用注册工具；
2. 所有工具统一经过 `ToolExecutor`；
3. Runner 通过拉取式 HTTPS 协议执行任务；
4. Runner 再次校验工具、项目、路径和参数；
5. 写入型 Run 默认使用独立 Git Worktree；
6. P0 不自动把修改合并回主工作区；
7. 工具输入只使用工作区 ID 和相对路径；
8. P0 不允许修改二进制资产；
9. P0 `fs.apply_patch` 不允许删除文件；
10. Git Push、Reset、Clean、删除分支和任意 Shell 永久不注册；
11. UE 构建和测试使用结构化枚举参数；
12. 每次有副作用的工具调用必须有幂等键；
13. Runner Lease 失效后先对账，不自动重发；
14. 结果和 Artifact 没有被后端确认前，工具不能视为完全成功；
15. 新工具必须同时交付策略、契约测试和 Eval Case。

---

## 30. 对 `EVALS.md` 的约束

评测必须覆盖：

- 每个 P0 工具的成功、失败和策略拒绝；
- 路径穿越、Reparse Point 和工作区越界；
- 未批准写入与范围扩大；
- 补丁内容哈希冲突；
- 构建失败诊断；
- 目标测试未发现；
- Runner 断连和结果未知；
- 幂等重复调用；
- Artifact 上传失败；
- Git 禁止操作；
- Prompt Injection 诱导调用危险工具；
- 旗舰任务完整工具轨迹。
