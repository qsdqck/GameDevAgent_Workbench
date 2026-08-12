from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version
from typing import Literal

import structlog
from fastapi import FastAPI
from pydantic import BaseModel

from gamedev_agent.persistence.health import (
    InfrastructureHealthProbe,
    LiveInfrastructureHealthProbe,
    PostgreSQLConnection,
    RedisConnection,
)
from gamedev_agent.settings import load_settings
from gamedev_agent.telemetry import configure_logging


class ServiceHealthResponse(BaseModel):
    status: Literal["ok", "error"]
    latency_ms: int


class ServiceStatuses(BaseModel):
    api: ServiceHealthResponse
    postgresql: ServiceHealthResponse
    redis: ServiceHealthResponse


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    services: ServiceStatuses


def create_app(
    infrastructure_probe: InfrastructureHealthProbe | None = None,
) -> FastAPI:
    settings = load_settings()
    configure_logging(level=settings.log_level, log_format=settings.log_format)
    logger = structlog.get_logger().bind(
        environment=settings.environment,
        service=settings.service_name,
    )
    health_probe = infrastructure_probe or LiveInfrastructureHealthProbe(
        postgresql=PostgreSQLConnection(
            host=settings.postgres_host,
            port=settings.postgres_port,
            database=settings.postgres_database,
            user=settings.postgres_user,
            password=settings.postgres_password,
        ),
        redis=RedisConnection(
            host=settings.redis_host,
            port=settings.redis_port,
            database=settings.redis_database,
        ),
        timeout_seconds=settings.infrastructure_timeout_seconds,
    )

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        logger.info("api.started")
        yield
        logger.info("api.stopped")

    app = FastAPI(
        title=settings.app_name,
        version=version("gamedev-agent-workbench"),
        lifespan=lifespan,
    )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    async def health() -> HealthResponse:
        infrastructure = await health_probe.check()
        postgresql = infrastructure["postgresql"]
        redis = infrastructure["redis"]
        overall_status: Literal["ok", "degraded"] = (
            "ok"
            if postgresql["status"] == "ok" and redis["status"] == "ok"
            else "degraded"
        )
        return HealthResponse(
            status=overall_status,
            services=ServiceStatuses(
                api=ServiceHealthResponse(status="ok", latency_ms=0),
                postgresql=ServiceHealthResponse(**postgresql),
                redis=ServiceHealthResponse(**redis),
            ),
        )

    return app


app = create_app()
