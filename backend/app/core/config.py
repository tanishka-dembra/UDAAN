"""Application settings loaded from environment variables (.env).

Beginner note:
`pydantic-settings` reads values from `backend/.env` and validates their types
automatically at startup. Never put real AWS secret keys in code; rely on
IAM roles, AWS CLI profiles, or environment variables at runtime.
"""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the UDAAN FastAPI backend."""

    app_name: str = "UDAAN - Asset-to-Income Bank API"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Comma-separated origins allowed to call this API from the browser
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Switch between Stage 1 local mock data ("mock") and AWS DynamoDB ("dynamodb")
    data_source: Literal["mock", "dynamodb"] = "mock"

    # AWS / DynamoDB settings (credentials are resolved by boto3's standard chain)
    aws_region: str = "ap-south-1"
    dynamodb_endpoint_url: str = ""

    # DynamoDB table names for the 5 core Stage 1 entities
    dynamodb_users_table: str = "udaan_users"
    dynamodb_assets_table: str = "udaan_assets"
    dynamodb_beneficiaries_table: str = "udaan_beneficiaries"
    dynamodb_claims_table: str = "udaan_claims"
    dynamodb_impact_table: str = "udaan_impact_records"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS_ORIGINS into a clean list of URLs."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so .env is parsed only once."""
    return Settings()

