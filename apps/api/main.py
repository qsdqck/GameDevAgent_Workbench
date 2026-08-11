from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import version
from typing import Literal

import structlog
from fastapi import FastAPI
from pydantic import BaseModel

from gamedev_agent.settings import load_settings
from gamedev_agent.telemetry import configure_logging


class HealthResponse(BaseModel):
    status: Literal["ok"]


def create_app() -> FastAPI:
    settings = load_settings()
    configure_logging(level=settings.log_level, log_format=settings.log_format)
    logger = structlog.get_logger().bind(
        environment=settings.environment,
        service=settings.service_name,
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
        return HealthResponse(status="ok")

    return app


app = create_app()
