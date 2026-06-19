from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RBWFEngine API"
    environment: str = "local"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./rbwf_local.db"
    dag_repository_path: str = "../airflow/dags"
    jwt_secret: str = "replace-me-in-production"
    enable_demo_auth: bool = True
    oidc_issuer: str | None = None
    oidc_audience: str | None = None
    oidc_jwks_url: str | None = None
    oidc_clock_skew_seconds: int = 60
    airflow_use_mock: bool = True
    airflow_base_url: str = "http://localhost:8080"
    airflow_username: str = "airflow"
    airflow_password: str = "airflow"

    model_config = SettingsConfigDict(env_prefix="RBWF_", env_file=".env")


@lru_cache
def get_settings() -> Settings:
    return Settings()
