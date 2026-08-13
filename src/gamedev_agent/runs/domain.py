from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from uuid import UUID

from pydantic import TypeAdapter


def _require_timezone(value: datetime, field_name: str) -> None:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must include a timezone")


class TaskType(StrEnum):
    QUERY = "query"
    FEATURE = "feature"
    BUGFIX = "bugfix"
    TEST = "test"
    REFACTOR = "refactor"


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


class ToolOutcome(StrEnum):
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"
    REJECTED_BY_POLICY = "rejected_by_policy"
    NEEDS_APPROVAL = "needs_approval"
    UNKNOWN = "unknown"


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
    LOG = "log"
    DECISION = "decision"
    DIFF = "diff"


@dataclass(frozen=True, slots=True)
class StepSummary:
    step_id: UUID
    sequence: int
    step_type: str
    status: StepStatus


@dataclass(frozen=True, slots=True)
class ApprovalSummary:
    approval_id: UUID
    plan_version: int
    status: ApprovalStatus
    requested_at: datetime
    decided_at: datetime | None

    def __post_init__(self) -> None:
        _require_timezone(self.requested_at, "requested_at")
        if self.decided_at is not None:
            _require_timezone(self.decided_at, "decided_at")


@dataclass(frozen=True, slots=True)
class PlanSummary:
    version: int
    goal: str
    project_revision: str
    created_at: datetime

    def __post_init__(self) -> None:
        _require_timezone(self.created_at, "created_at")


@dataclass(frozen=True, slots=True)
class EvidenceSummary:
    evidence_id: UUID
    source_type: EvidenceSourceType
    relative_path: str
    summary: str


@dataclass(frozen=True, slots=True)
class Blocker:
    code: str
    message: str
    requires_user_input: bool


@dataclass(frozen=True, slots=True)
class BudgetSnapshot:
    max_steps: int
    used_steps: int
    max_retries: int
    used_retries: int
    max_tokens: int
    used_tokens: int
    max_cost_usd: Decimal
    spent_cost_usd: Decimal


@dataclass(frozen=True, slots=True)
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

    def __post_init__(self) -> None:
        _require_timezone(self.started_at, "started_at")
        _require_timezone(self.updated_at, "updated_at")


_RUN_SNAPSHOT_ADAPTER = TypeAdapter(RunSnapshot)


def serialize_run_snapshot(snapshot: RunSnapshot) -> str:
    return _RUN_SNAPSHOT_ADAPTER.dump_json(snapshot).decode("utf-8")


def deserialize_run_snapshot(payload: str | bytes) -> RunSnapshot:
    return _RUN_SNAPSHOT_ADAPTER.validate_json(payload)
