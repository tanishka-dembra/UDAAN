"""Application settings loaded from environment variables (.env).

Beginner note:
`pydantic-settings` reads values from `backend/.env` and validates their types
automatically at startup. Never put real AWS secret keys or production JWT
signing keys in source code; supply them through environment variables or IAM.
"""

from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed configuration for the UDAAN FastAPI backend."""

    app_name: str = "UDAAN - Asset-to-Income Bank API"
    app_env: Literal["development", "staging", "production"] = "development"
    debug: bool = True
    api_v1_prefix: str = "/api/v1"

    # Comma-separated origins allowed to call this API from the browser
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Switch between local mock data ("mock") and AWS DynamoDB ("dynamodb")
    data_source: Literal["mock", "dynamodb"] = "mock"

    # AWS / DynamoDB settings (credentials are resolved by boto3's standard chain)
    aws_region: str = "ap-south-1"
    dynamodb_endpoint_url: str = ""
    s3_endpoint_url: str = ""
    aws_access_key_id: str = ""
    aws_secret_access_key: str = ""

    # DynamoDB table names for the 5 core entities
    dynamodb_users_table: str = "udaan_users"
    dynamodb_assets_table: str = "udaan_assets"
    dynamodb_beneficiaries_table: str = "udaan_beneficiaries"
    dynamodb_claims_table: str = "udaan_claims"
    dynamodb_impact_table: str = "udaan_impact_records"

    # Amazon S3 settings for productive asset image uploads
    s3_bucket_name: str = ""
    s3_presigned_expiry_seconds: int = 300
    max_upload_size_bytes: int = 5 * 1024 * 1024  # 5 MB
    allowed_image_types: str = "image/jpeg,image/png,image/webp"

    # JWT Authentication settings
    jwt_secret_key: str = "udaan-local-dev-secret-change-before-deploying"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def validate_production_secrets(self) -> "Settings":
        """Guard against running production with a placeholder JWT secret."""
        if self.app_env == "production" and (
            len(self.jwt_secret_key) < 32
            or "change" in self.jwt_secret_key.lower()
        ):
            raise ValueError(
                "JWT_SECRET_KEY must be a strong secret (>=32 chars) in production."
            )
        return self

    @property
    def is_localstack(self) -> bool:
        """True when targeting a local AWS emulator such as LocalStack."""
        return self.data_source == "dynamodb" and bool(
            self.dynamodb_endpoint_url or self.s3_endpoint_url
        )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS_ORIGINS into a clean list of URLs."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_image_type_list(self) -> list[str]:
        """Parse allowed image MIME types into a normalized list."""
        return [
            mime.strip().lower()
            for mime in self.allowed_image_types.split(",")
            if mime.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance so .env is parsed only once."""
    return Settings()
