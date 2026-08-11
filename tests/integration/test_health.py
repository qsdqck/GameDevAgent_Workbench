import json

import pytest
from fastapi.testclient import TestClient

from apps.api.main import create_app


def test_health_reports_api_is_ready() -> None:
    with TestClient(create_app()) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_environment_configuration_changes_public_api_title(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GDA_APP_NAME", "Configured Workbench API")

    with TestClient(create_app()) as client:
        response = client.get("/openapi.json")

    assert response.status_code == 200
    assert response.json()["info"]["title"] == "Configured Workbench API"


def test_app_startup_emits_structured_json_log(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("GDA_ENVIRONMENT", "test")
    monkeypatch.setenv("GDA_LOG_FORMAT", "json")

    with TestClient(create_app()) as client:
        client.get("/health")

    records = [json.loads(line) for line in capsys.readouterr().out.splitlines()]
    startup = next(record for record in records if record["event"] == "api.started")

    assert startup["service"] == "gamedev-agent-api"
    assert startup["environment"] == "test"
    assert startup["level"] == "info"
    assert "timestamp" in startup
