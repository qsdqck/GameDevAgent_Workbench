import json
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

import pytest

from gamedev_agent.runs import (
    ApprovalStatus,
    ApprovalSummary,
    Blocker,
    BudgetSnapshot,
    EvidenceSourceType,
    EvidenceSummary,
    PlanSummary,
    RunSnapshot,
    RunStatus,
    StepStatus,
    StepSummary,
    TaskType,
    ToolOutcome,
    deserialize_run_snapshot,
    serialize_run_snapshot,
)


def test_frozen_enums_match_the_design_contract() -> None:
    assert tuple(member.value for member in TaskType) == (
        "query",
        "feature",
        "bugfix",
        "test",
        "refactor",
    )
    assert tuple(member.value for member in RunStatus) == (
        "draft",
        "retrieving_context",
        "planning",
        "waiting_for_approval",
        "applying_changes",
        "validating",
        "testing",
        "exporting",
        "evaluating",
        "diagnosing",
        "needs_user_input",
        "retryable_failure",
        "completed",
        "failed",
        "cancelled",
    )
    assert tuple(member.value for member in ToolOutcome) == (
        "succeeded",
        "failed",
        "timed_out",
        "cancelled",
        "rejected_by_policy",
        "needs_approval",
        "unknown",
    )
    assert tuple(member.value for member in EvidenceSourceType) == (
        "document",
        "source",
        "decision",
    )


def test_run_snapshot_round_trips_through_the_json_contract() -> None:
    started_at = datetime(2026, 8, 13, 3, 30, tzinfo=UTC)
    updated_at = datetime(2026, 8, 13, 3, 31, tzinfo=UTC)
    snapshot = RunSnapshot(
        run_id=UUID("10000000-0000-0000-0000-000000000001"),
        task_id=UUID("20000000-0000-0000-0000-000000000002"),
        project_id=UUID("30000000-0000-0000-0000-000000000003"),
        status=RunStatus.WAITING_FOR_APPROVAL,
        current_step=StepSummary(
            step_id=UUID("40000000-0000-0000-0000-000000000004"),
            sequence=2,
            step_type="plan",
            status=StepStatus.SUCCEEDED,
        ),
        pending_approval=ApprovalSummary(
            approval_id=UUID("50000000-0000-0000-0000-000000000005"),
            plan_version=3,
            status=ApprovalStatus.PENDING,
            requested_at=updated_at,
            decided_at=None,
        ),
        latest_plan=PlanSummary(
            version=3,
            goal="Add a controlled validation step",
            project_revision="abc123",
            created_at=updated_at,
        ),
        changed_files=("scripts/validate.gd",),
        evidence=(
            EvidenceSummary(
                evidence_id=UUID("60000000-0000-0000-0000-000000000006"),
                source_type=EvidenceSourceType.SOURCE,
                relative_path="scripts/validate.gd",
                summary="Existing validation entry point",
            ),
        ),
        blockers=(
            Blocker(
                code="approval_required",
                message="Plan version 3 requires approval",
                requires_user_input=True,
            ),
        ),
        budget=BudgetSnapshot(
            max_steps=12,
            used_steps=2,
            max_retries=2,
            used_retries=0,
            max_tokens=40_000,
            used_tokens=1_250,
            max_cost_usd=Decimal("5.00"),
            spent_cost_usd=Decimal("0.42"),
        ),
        started_at=started_at,
        updated_at=updated_at,
    )

    payload = serialize_run_snapshot(snapshot)
    document = json.loads(payload)

    assert document["status"] == "waiting_for_approval"
    assert document["run_id"] == "10000000-0000-0000-0000-000000000001"
    assert document["changed_files"] == ["scripts/validate.gd"]
    assert document["evidence"][0]["source_type"] == "source"
    assert document["budget"]["max_cost_usd"] == "5.00"
    assert document["started_at"] == "2026-08-13T03:30:00Z"
    assert deserialize_run_snapshot(payload) == snapshot


def test_run_snapshot_supports_an_unstarted_run_and_is_immutable() -> None:
    timestamp = datetime(2026, 8, 13, tzinfo=UTC)
    snapshot = RunSnapshot(
        run_id=UUID("10000000-0000-0000-0000-000000000001"),
        task_id=UUID("20000000-0000-0000-0000-000000000002"),
        project_id=UUID("30000000-0000-0000-0000-000000000003"),
        status=RunStatus.DRAFT,
        current_step=None,
        pending_approval=None,
        latest_plan=None,
        changed_files=(),
        evidence=(),
        blockers=(),
        budget=BudgetSnapshot(
            max_steps=12,
            used_steps=0,
            max_retries=2,
            used_retries=0,
            max_tokens=40_000,
            used_tokens=0,
            max_cost_usd=Decimal("5.00"),
            spent_cost_usd=Decimal("0.00"),
        ),
        started_at=timestamp,
        updated_at=timestamp,
    )

    restored = deserialize_run_snapshot(serialize_run_snapshot(snapshot))

    assert restored == snapshot
    assert restored.changed_files == ()
    with pytest.raises(FrozenInstanceError):
        setattr(snapshot, "status", RunStatus.COMPLETED)


def test_run_snapshot_rejects_a_timestamp_without_a_timezone() -> None:
    timestamp = datetime(2026, 8, 13)

    with pytest.raises(ValueError, match="started_at must include a timezone"):
        RunSnapshot(
            run_id=UUID("10000000-0000-0000-0000-000000000001"),
            task_id=UUID("20000000-0000-0000-0000-000000000002"),
            project_id=UUID("30000000-0000-0000-0000-000000000003"),
            status=RunStatus.DRAFT,
            current_step=None,
            pending_approval=None,
            latest_plan=None,
            changed_files=(),
            evidence=(),
            blockers=(),
            budget=BudgetSnapshot(
                max_steps=12,
                used_steps=0,
                max_retries=2,
                used_retries=0,
                max_tokens=40_000,
                used_tokens=0,
                max_cost_usd=Decimal("5.00"),
                spent_cost_usd=Decimal("0.00"),
            ),
            started_at=timestamp,
            updated_at=timestamp,
        )
