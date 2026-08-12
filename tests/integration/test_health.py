import json
from unittest.mock import AsyncMock

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app
from gamedev_agent.settings import load_settings


def healthy_infrastructure_probe() -> AsyncMock:
    probe = AsyncMock()
    probe.check.return_value = {
        "postgresql": {"status": "ok", "latency_ms": 12},
        "redis": {"status": "ok", "latency_ms": 4},
    }
    return probe


def test_health_reports_api_is_ready() -> None:
    with TestClient(
        create_app(infrastructure_probe=healthy_infrastructure_probe()),
    ) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "services": {
            "api": {"status": "ok", "latency_ms": 0},
            "postgresql": {"status": "ok", "latency_ms": 12},
            "redis": {"status": "ok", "latency_ms": 4},
        },
    }


def test_health_reports_degraded_when_redis_is_unavailable() -> None:
    infrastructure_probe = AsyncMock()
    infrastructure_probe.check.return_value = {
        "postgresql": {"status": "ok", "latency_ms": 9},
        "redis": {"status": "error", "latency_ms": 1500},
    }

    with TestClient(
        create_app(infrastructure_probe=infrastructure_probe),
    ) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "degraded",
        "services": {
            "api": {"status": "ok", "latency_ms": 0},
            "postgresql": {"status": "ok", "latency_ms": 9},
            "redis": {"status": "error", "latency_ms": 1500},
        },
    }


def test_environment_configuration_changes_public_api_title(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GDA_APP_NAME", "Configured Workbench API")

    with TestClient(
        create_app(infrastructure_probe=healthy_infrastructure_probe()),
    ) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Configured Workbench API"


def test_infrastructure_configuration_has_one_source_of_truth(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GDA_POSTGRES_HOST", "database.internal")
    monkeypatch.setenv("GDA_POSTGRES_PORT", "5544")
    monkeypatch.setenv("GDA_REDIS_HOST", "cache.internal")
    monkeypatch.setenv("GDA_REDIS_PORT", "6388")

    settings = load_settings()

    assert settings.postgres_host == "database.internal"
    assert settings.postgres_port == 5544
    assert settings.redis_host == "cache.internal"
    assert settings.redis_port == 6388


def test_app_startup_emits_structured_json_log(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("GDA_ENVIRONMENT", "test")
    monkeypatch.setenv("GDA_LOG_FORMAT", "json")

    with TestClient(
        create_app(infrastructure_probe=healthy_infrastructure_probe()),
    ) as client:
        client.get("/health")

    records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    startup = next(record for record in records if record["event"] == "api.started")

    assert startup["service"] == "gamedev-agent-api"
    assert startup["environment"] == "test"
    assert startup["level"] == "info"
    assert "timestamp" in startup
