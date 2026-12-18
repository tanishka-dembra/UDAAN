"""Bootstrap LocalStack DynamoDB tables, S3 bucket + CORS, and demo seed data.

Usage (from backend/ directory, after `docker compose up -d`):
    python -m app.db.init_localstack
"""

import time

from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.db.dynamodb import (
    get_dynamodb_resource,
    get_table_definitions,
    to_dynamodb_item,
)
from app.db.mock_store import _INITIAL_MOCK_TABLES
from app.services.storage_service import StorageService

_TABLE_PK_FIELDS = {
    "users": "user_id",
    "assets": "asset_id",
    "beneficiaries": "beneficiary_id",
    "claims": "claim_id",
    "impact": "impact_id",
}


def wait_for_localstack(settings: Settings, timeout_seconds: int = 30) -> None:
    """Poll LocalStack DynamoDB until it accepts requests."""
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            client = get_dynamodb_resource(settings).meta.client
            client.list_tables()
            return
        except (ClientError, BotoCoreError):
            time.sleep(1.0)
    raise RuntimeError(
        f"LocalStack did not become ready at '{settings.dynamodb_endpoint_url}' "
        f"within {timeout_seconds}s. Make sure `docker compose up -d` is running."
    )


def ensure_tables(settings: Settings) -> None:
    """Create any missing DynamoDB tables in LocalStack."""
    client = get_dynamodb_resource(settings).meta.client
    existing = set(client.list_tables().get("TableNames", []))
    for table_def in get_table_definitions(settings):
        table_name = table_def["TableName"]
        if table_name in existing:
            print(f"[SKIP] DynamoDB table '{table_name}' already exists.")
            continue
        client.create_table(**table_def)
        print(f"[CREATED] DynamoDB table '{table_name}'.")


def ensure_s3_bucket(settings: Settings) -> None:
    """Create the LocalStack S3 bucket and configure browser CORS for Vite."""
    if not settings.s3_bucket_name:
        print("[SKIP] S3_BUCKET_NAME is empty; skipping S3 bucket setup.")
        return

    s3 = StorageService(settings)._s3_client()
    bucket = settings.s3_bucket_name
    try:
        s3.head_bucket(Bucket=bucket)
        print(f"[SKIP] S3 bucket '{bucket}' already exists.")
    except ClientError:
        create_kwargs: dict = {"Bucket": bucket}
        if settings.aws_region != "us-east-1":
            create_kwargs["CreateBucketConfiguration"] = {
                "LocationConstraint": settings.aws_region
            }
        s3.create_bucket(**create_kwargs)
        print(f"[CREATED] S3 bucket '{bucket}'.")

    allowed_origins = settings.cors_origin_list or ["http://localhost:5173"]
    s3.put_bucket_cors(
        Bucket=bucket,
        CORSConfiguration={
            "CORSRules": [
                {
                    "AllowedHeaders": ["*"],
                    "AllowedMethods": ["PUT", "GET", "HEAD"],
                    "AllowedOrigins": allowed_origins,
                    "ExposeHeaders": ["ETag"],
                    "MaxAgeSeconds": 3000,
                }
            ]
        },
    )
    print(f"[CORS] Configured S3 CORS for {allowed_origins}.")


def seed_demo_data(settings: Settings) -> None:
    """Idempotently insert initial demo & Winter Relief records into LocalStack."""
    resource = get_dynamodb_resource(settings)
    table_map = {
        "users": (settings.dynamodb_users_table, _INITIAL_MOCK_TABLES["udaan_users"]),
        "assets": (settings.dynamodb_assets_table, _INITIAL_MOCK_TABLES["udaan_assets"]),
        "beneficiaries": (
            settings.dynamodb_beneficiaries_table,
            _INITIAL_MOCK_TABLES["udaan_beneficiaries"],
        ),
        "claims": (settings.dynamodb_claims_table, _INITIAL_MOCK_TABLES["udaan_claims"]),
        "impact": (
            settings.dynamodb_impact_table,
            _INITIAL_MOCK_TABLES["udaan_impact_records"],
        ),
    }

    inserted = 0
    for key, (table_name, records) in table_map.items():
        table = resource.Table(table_name)
        pk_field = _TABLE_PK_FIELDS[key]
        for record in records.values():
            try:
                table.put_item(
                    Item=to_dynamodb_item(record),
                    ConditionExpression=f"attribute_not_exists({pk_field})",
                )
                inserted += 1
            except ClientError as exc:
                if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                    continue
                raise
    print(f"[SEED] Inserted {inserted} new demo record(s) into LocalStack DynamoDB.")


def bootstrap_localstack() -> None:
    settings = get_settings()
    if settings.data_source != "dynamodb":
        raise RuntimeError(
            "Set DATA_SOURCE='dynamodb' and DYNAMODB_ENDPOINT_URL='http://localhost:4566' "
            "in backend/.env before initializing LocalStack."
        )
    wait_for_localstack(settings)
    ensure_tables(settings)
    ensure_s3_bucket(settings)
    seed_demo_data(settings)
    print("[READY] LocalStack DynamoDB + S3 are ready for UDAAN.")


if __name__ == "__main__":
    bootstrap_localstack()
