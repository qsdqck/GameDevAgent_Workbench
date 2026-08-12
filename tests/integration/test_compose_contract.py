from pathlib import Path
from typing import Any, cast

import yaml


COMPOSE_PATH = Path("deploy/docker-compose.yml")


def test_compose_declares_postgresql_and_redis_health_checks() -> None:
    compose = cast(dict[str, Any], yaml.safe_load(COMPOSE_PATH.read_text("utf-8")))
    services = cast(dict[str, dict[str, Any]], compose["services"])

    postgresql = services["postgresql"]
    redis = services["redis"]

    assert postgresql["image"] == "postgres:18.4-alpine"
    assert postgresql["environment"] == {
        "POSTGRES_DB": "${GDA_POSTGRES_DATABASE:-gamedev_agent}",
        "POSTGRES_USER": "${GDA_POSTGRES_USER:-gamedev_agent}",
        "POSTGRES_PASSWORD": "${GDA_POSTGRES_PASSWORD:-local_dev_only}",
    }
    assert postgresql["ports"] == [
        "127.0.0.1:${GDA_POSTGRES_PORT:-5432}:5432",
    ]
    assert postgresql["volumes"] == ["postgres_data:/var/lib/postgresql"]
    assert postgresql["healthcheck"]["test"][0] == "CMD-SHELL"

    assert redis["image"] == "redis:8.8.1-alpine"
    assert redis["ports"] == ["127.0.0.1:${GDA_REDIS_PORT:-6379}:6379"]
    assert redis["volumes"] == ["redis_data:/data"]
    assert redis["healthcheck"]["test"] == ["CMD", "redis-cli", "ping"]

    assert set(compose["volumes"]) == {"postgres_data", "redis_data"}
