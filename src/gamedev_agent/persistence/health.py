import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from math import ceil
from time import perf_counter
from typing import Literal, Protocol, TypedDict

import psycopg
import structlog
from redis.asyncio import Redis


class ServiceHealth(TypedDict):
    status: Literal["ok", "error"]
    latency_ms: int


class InfrastructureHealth(TypedDict):
    postgresql: ServiceHealth
    redis: ServiceHealth


@dataclass(frozen=True)
class PostgreSQLConnection:
    host: str
    port: int
    database: str
    user: str
    password: str


@dataclass(frozen=True)
class RedisConnection:
    host: str
    port: int
    database: int


class InfrastructureHealthProbe(Protocol):
    async def check(self) -> InfrastructureHealth: ...


class LiveInfrastructureHealthProbe:
    def __init__(
        self,
        *,
        postgresql: PostgreSQLConnection,
        redis: RedisConnection,
        timeout_seconds: float,
    ) -> None:
        self._postgresql = postgresql
        self._redis = redis
        self._timeout_seconds = timeout_seconds
        self._logger = structlog.get_logger()

    async def check(self) -> InfrastructureHealth:
        postgresql, redis = await asyncio.gather(
            self._measure("postgresql", self._check_postgresql),
            self._measure("redis", self._check_redis),
        )
        return {"postgresql": postgresql, "redis": redis}

    async def _measure(
        self,
        service: str,
        operation: Callable[[], Awaitable[None]],
    ) -> ServiceHealth:
        started_at = perf_counter()
        try:
            await asyncio.wait_for(operation(), timeout=self._timeout_seconds)
        except Exception as error:
            latency_ms = round((perf_counter() - started_at) * 1000)
            self._logger.warning(
                "infrastructure.health_failed",
                service=service,
                latency_ms=latency_ms,
                error_type=type(error).__name__,
            )
            return ServiceHealth(status="error", latency_ms=latency_ms)

        latency_ms = round((perf_counter() - started_at) * 1000)
        self._logger.info(
            "infrastructure.health_ok",
            service=service,
            latency_ms=latency_ms,
        )
        return ServiceHealth(status="ok", latency_ms=latency_ms)

    async def _check_postgresql(self) -> None:
        await asyncio.to_thread(self._check_postgresql_sync)

    def _check_postgresql_sync(self) -> None:
        with psycopg.connect(
            host=self._postgresql.host,
            port=self._postgresql.port,
            dbname=self._postgresql.database,
            user=self._postgresql.user,
            password=self._postgresql.password,
            connect_timeout=max(1, ceil(self._timeout_seconds)),
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")

    async def _check_redis(self) -> None:
        client = Redis(
            host=self._redis.host,
            port=self._redis.port,
            db=self._redis.database,
            socket_connect_timeout=self._timeout_seconds,
            socket_timeout=self._timeout_seconds,
        )
        try:
            await client.ping()
        finally:
            await client.aclose()
