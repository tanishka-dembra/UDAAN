"""Amazon DynamoDB client helpers, connectivity checks, and table definitions.

Boto3 resolves AWS credentials automatically from:
  - Environment variables (AWS_ACCESS_KEY_ID / AWS_SECRET_ACCESS_KEY)
  - AWS CLI profile (~/.aws/credentials)
  - IAM Role (AWS Lambda / ECS / EC2)
We NEVER hardcode AWS credentials in source code.
"""

from decimal import Decimal
from typing import Any

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings


def get_dynamodb_resource(settings: Settings):
    """Create a boto3 DynamoDB resource configured for AWS or DynamoDB Local."""
    kwargs: dict[str, Any] = {
        "region_name": settings.aws_region,
        "config": BotoConfig(
            connect_timeout=5,
            read_timeout=10,
            retries={"max_attempts": 3, "mode": "standard"},
        ),
    }
    if settings.dynamodb_endpoint_url:
        kwargs["endpoint_url"] = settings.dynamodb_endpoint_url
        kwargs["aws_access_key_id"] = settings.aws_access_key_id or "test"
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key or "test"
    return boto3.resource("dynamodb", **kwargs)


def check_dynamodb_connection(settings: Settings) -> tuple[bool, str]:
    """Verify DynamoDB connectivity and presence of core tables."""
    try:
        resource = get_dynamodb_resource(settings)
        existing = set(resource.meta.client.list_tables().get("TableNames", []))
        expected = {
            settings.dynamodb_users_table,
            settings.dynamodb_assets_table,
            settings.dynamodb_beneficiaries_table,
            settings.dynamodb_claims_table,
            settings.dynamodb_impact_table,
        }
        missing = sorted(expected - existing)
        if missing:
            return False, f"Connected, missing tables: {', '.join(missing)}"
        return True, "connected"
    except (ClientError, BotoCoreError):
        return False, "unreachable"


def to_dynamodb_item(data: dict[str, Any]) -> dict[str, Any]:
    """Convert Python floats into Decimal because DynamoDB rejects raw floats."""
    converted: dict[str, Any] = {}
    for key, value in data.items():
        if isinstance(value, float):
            converted[key] = Decimal(str(value))
        elif isinstance(value, dict):
            converted[key] = to_dynamodb_item(value)
        elif isinstance(value, list):
            converted[key] = [
                Decimal(str(item)) if isinstance(item, float) else item for item in value
            ]
        elif value is not None:
            converted[key] = value
    return converted


def from_dynamodb_item(item: dict[str, Any]) -> dict[str, Any]:
    """Convert DynamoDB Decimal objects back to native Python int/float for JSON."""
    converted: dict[str, Any] = {}
    for key, value in item.items():
        if isinstance(value, Decimal):
            converted[key] = int(value) if value % 1 == 0 else float(value)
        elif isinstance(value, dict):
            converted[key] = from_dynamodb_item(value)
        elif isinstance(value, list):
            converted[key] = [
                (int(v) if v % 1 == 0 else float(v)) if isinstance(v, Decimal) else v
                for v in value
            ]
        else:
            converted[key] = value
    return converted


def get_table_definitions(settings: Settings) -> list[dict[str, Any]]:
    """Return boto3 create_table definitions for all 5 UDAAN DynamoDB tables."""
    return [
        {
            "TableName": settings.dynamodb_users_table,
            "KeySchema": [{"AttributeName": "user_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "user_id", "AttributeType": "S"},
                {"AttributeName": "email", "AttributeType": "S"},
                {"AttributeName": "role", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "email-index",
                    "KeySchema": [{"AttributeName": "email", "KeyType": "HASH"}],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "role-index",
                    "KeySchema": [
                        {"AttributeName": "role", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": settings.dynamodb_assets_table,
            "KeySchema": [{"AttributeName": "asset_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "asset_id", "AttributeType": "S"},
                {"AttributeName": "donor_id", "AttributeType": "S"},
                {"AttributeName": "status", "AttributeType": "S"},
                {"AttributeName": "category", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "donor-index",
                    "KeySchema": [
                        {"AttributeName": "donor_id", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "status-category-index",
                    "KeySchema": [
                        {"AttributeName": "status", "KeyType": "HASH"},
                        {"AttributeName": "category", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": settings.dynamodb_beneficiaries_table,
            "KeySchema": [{"AttributeName": "beneficiary_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "beneficiary_id", "AttributeType": "S"},
                {"AttributeName": "ngo_id", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "ngo-index",
                    "KeySchema": [
                        {"AttributeName": "ngo_id", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": settings.dynamodb_claims_table,
            "KeySchema": [{"AttributeName": "claim_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "claim_id", "AttributeType": "S"},
                {"AttributeName": "asset_id", "AttributeType": "S"},
                {"AttributeName": "ngo_id", "AttributeType": "S"},
                {"AttributeName": "status", "AttributeType": "S"},
                {"AttributeName": "created_at", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "asset-index",
                    "KeySchema": [
                        {"AttributeName": "asset_id", "KeyType": "HASH"},
                        {"AttributeName": "created_at", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "ngo-status-index",
                    "KeySchema": [
                        {"AttributeName": "ngo_id", "KeyType": "HASH"},
                        {"AttributeName": "status", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
        {
            "TableName": settings.dynamodb_impact_table,
            "KeySchema": [{"AttributeName": "impact_id", "KeyType": "HASH"}],
            "AttributeDefinitions": [
                {"AttributeName": "impact_id", "AttributeType": "S"},
                {"AttributeName": "beneficiary_id", "AttributeType": "S"},
                {"AttributeName": "asset_id", "AttributeType": "S"},
                {"AttributeName": "reporting_month", "AttributeType": "S"},
            ],
            "GlobalSecondaryIndexes": [
                {
                    "IndexName": "beneficiary-period-index",
                    "KeySchema": [
                        {"AttributeName": "beneficiary_id", "KeyType": "HASH"},
                        {"AttributeName": "reporting_month", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
                {
                    "IndexName": "asset-period-index",
                    "KeySchema": [
                        {"AttributeName": "asset_id", "KeyType": "HASH"},
                        {"AttributeName": "reporting_month", "KeyType": "RANGE"},
                    ],
                    "Projection": {"ProjectionType": "ALL"},
                },
            ],
            "BillingMode": "PAY_PER_REQUEST",
        },
    ]
