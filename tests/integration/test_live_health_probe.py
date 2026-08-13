import asyncio
from types import TracebackType
from typing import Any

import psycopg
import pytest

from gamedev_agent.persistence.health import (
    LiveInfrastructureHealthProbe,
    PostgreSQLConnection,
    RedisConnection,
)


class FakeCursor:
    def __enter__(self) -> "FakeCursor":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        return None

    def execute(self, query: str) -> None:
        assert query == "SELECT 1"


class FakeConnection:
    def __enter__(self) -> "FakeConnection":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        return None

    def cursor(self) -> FakeCursor:
        return FakeCursor()


def test_postgresql_probe_uses_a_windows_compatible_connection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_arguments: dict[str, Any] = {}

    def connect(**kwargs: Any) -> FakeConnection:
        captured_arguments.update(kwargs)
        return FakeConnection()

    monkeypatch.setattr(psycopg, "connect", connect)
    probe = LiveInfrastructureHealthProbe(
        postgresql=PostgreSQLConnection(
            host="127.0.0.1",
            port=5432,
            database="gamedev_agent",
            user="gamedev_agent",
            password="local_dev_only",
        ),
        redis=RedisConnection(host="127.0.0.1", port=6379, database=0),
        timeout_seconds=2.0,
    )

    asyncio.run(probe._check_postgresql())

    assert captured_arguments == {
        "host": "127.0.0.1",
        "port": 5432,
        "dbname": "gamedev_agent",
        "user": "gamedev_agent",
        "password": "local_dev_only",
        "connect_timeout": 2,
    }
