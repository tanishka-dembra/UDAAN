"""Standalone helper script to provision UDAAN DynamoDB tables.

Usage (from backend/ directory):
    python -m app.db.init_tables
Requires valid AWS credentials or a running DynamoDB Local endpoint in .env.
"""

from botocore.exceptions import ClientError

from app.core.config import get_settings
from app.db.dynamodb import get_dynamodb_resource, get_table_definitions


def create_udaan_tables() -> None:
    """Create any missing DynamoDB tables defined for UDAAN Stage 1."""
    settings = get_settings()
    dynamodb = get_dynamodb_resource(settings)
    client = dynamodb.meta.client

    existing = set(client.list_tables().get("TableNames", []))
    for table_def in get_table_definitions(settings):
        table_name = table_def["TableName"]
        if table_name in existing:
            print(f"[SKIP] Table '{table_name}' already exists.")
            continue
        try:
            client.create_table(**table_def)
            print(f"[CREATED] Table '{table_name}' provisioning started.")
        except ClientError as exc:
            print(f"[ERROR] Failed to create '{table_name}': {exc}")
            raise


if __name__ == "__main__":
    create_udaan_tables()

