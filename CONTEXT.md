# GameDev Agent Workbench

This context describes the canonical language for one auditable Agent run over a version-controlled project.

## Language

**Task**:
A user request with a goal, constraints, and acceptance conditions. A Task may have more than one Run over time.
_Avoid_: Job, prompt, chat

**Run**:
One durable attempt to complete a Task against a specific Project revision. A Run owns its state, steps, approvals, budget, evidence, and recovery history.
_Avoid_: Session, conversation, execution job

**Step**:
One ordered unit of work inside a Run with its own type and lifecycle status.
_Avoid_: Agent, phase, message

**Plan**:
An immutable, versioned proposal that explains the intended changes, evidence, scope, tools, risks, and acceptance checks for a Run.
_Avoid_: Prompt, checklist, mutable plan

**Approval**:
A human decision bound to one Plan version and one Project revision. It authorizes only the explicitly recorded scope.
_Avoid_: Continue, confirmation, blanket permission

**Run Snapshot**:
The stable caller-facing projection of a Run at one point in time. It contains summaries and never exposes persistence models.
_Avoid_: ORM object, database row, checkpoint

**Checkpoint**:
A durable recovery record that lets a Run reconcile its authoritative state and external work after interruption.
_Avoid_: Run Snapshot, cache, autosave

**Evidence**:
A revision-bound project source used to support a plan, decision, diagnosis, or completion claim.
_Avoid_: Assumption, model memory, unsupported claim

**Evidence Source Type**:
The kind of revision-bound project source: document, source code, or recorded decision. Runtime logs, diffs, reports, and exports remain Artifacts.
_Avoid_: Artifact type, tool output type

**Artifact**:
A durable output produced by a tool or evaluation, such as a log, diff, report, or exported file.
_Avoid_: Evidence, console snippet, transient output

**Blocker**:
A condition that prevents a Run from advancing safely without new information, permission, budget, or a recoverable external state.
_Avoid_: Error, warning, failed Run

**Budget Snapshot**:
The consumed and allowed steps, retries, tokens, and cost for a Run at one point in time.
_Avoid_: Billing record, model quota

**Tool Outcome**:
The normalized certainty and success classification of one registered tool call, including the distinct unknown-external-state outcome.
_Avoid_: Process exit code, free-form result
