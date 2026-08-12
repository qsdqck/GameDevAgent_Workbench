from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_prefix="GDA_",
        extra="ignore",
    )

    app_name: str = "GameDev Agent Workbench API"
    service_name: str = "gamedev-agent-api"
    environment: Literal["development", "test", "production"] = "development"
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "console"] = "json"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    postgres_database: str = "gamedev_agent"
    postgres_user: str = "gamedev_agent"
    postgres_password: str = "local_dev_only"
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_database: int = 0
    infrastructure_timeout_seconds: float = 2.0


def load_settings() -> Settings:
    return Settings()
