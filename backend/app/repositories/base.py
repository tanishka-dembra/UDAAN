"""Generic repository supporting both Stage 1 mock storage and Amazon DynamoDB.

Keeping data-access logic in a single reusable repository prevents duplicating
CRUD and boto3 error handling across all five entities.
"""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.core.exceptions import DatabaseError, NotFoundError
from app.db.dynamodb import from_dynamodb_item, get_dynamodb_resource, to_dynamodb_item
from app.db.mock_store import mock_store


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string suitable for DynamoDB sort keys."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class TableRepository:
    """Unified CRUD repository for a single DynamoDB table (or its mock equivalent)."""

    def __init__(
        self,
        table_name: str,
        pk_field: str,
        id_prefix: str,
        resource_label: str,
        settings: Settings | None = None,
    ) -> None:
        self.table_name = table_name
        self.pk_field = pk_field
        self.id_prefix = id_prefix
        self.resource_label = resource_label
        self.settings = settings or get_settings()

    @property
    def is_mock(self) -> bool:
        return self.settings.data_source == "mock"

    def _dynamodb_table(self):
        resource = get_dynamodb_resource(self.settings)
        return resource.Table(self.table_name)

    def generate_id(self) -> str:
        """Create a readable short unique identifier like 'ast-a1b2c3d4'."""
        return f"{self.id_prefix}-{uuid4().hex[:8]}"

    def list_items(self, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Return all records, optionally filtered by exact field matches."""
        active_filters = {k: v for k, v in (filters or {}).items() if v is not None}

        if self.is_mock:
            items = list(mock_store.get_table(self.table_name).values())
        else:
            try:
                response = self._dynamodb_table().scan()
                raw_items = response.get("Items", [])
                # Handle DynamoDB pagination if table exceeds 1MB scan limit
                while "LastEvaluatedKey" in response:
                    response = self._dynamodb_table().scan(
                        ExclusiveStartKey=response["LastEvaluatedKey"]
                    )
                    raw_items.extend(response.get("Items", []))
                items = [from_dynamodb_item(item) for item in raw_items]
            except (ClientError, BotoCoreError) as exc:
                raise DatabaseError(
                    f"Failed to read from DynamoDB table '{self.table_name}'.",
                    details=str(exc),
                ) from exc

        if not active_filters:
            return items

        return [
            item
            for item in items
            if all(item.get(key) == value for key, value in active_filters.items())
        ]

    def get_by_id(self, item_id: str) -> dict[str, Any]:
        """Fetch one record by its partition key or raise NotFoundError."""
        if self.is_mock:
            item = mock_store.get_table(self.table_name).get(item_id)
            if not item:
                raise NotFoundError(self.resource_label, item_id)
            return dict(item)

        try:
            response = self._dynamodb_table().get_item(Key={self.pk_field: item_id})
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to fetch {self.resource_label} from DynamoDB.",
                details=str(exc),
            ) from exc

        item = response.get("Item")
        if not item:
            raise NotFoundError(self.resource_label, item_id)
        return from_dynamodb_item(item)

    def create_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Insert a new record with a generated ID and return the stored item."""
        record = dict(payload)
        record.setdefault(self.pk_field, self.generate_id())

        if self.is_mock:
            mock_store.get_table(self.table_name)[record[self.pk_field]] = record
            return dict(record)

        try:
            self._dynamodb_table().put_item(Item=to_dynamodb_item(record))
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to write {self.resource_label} to DynamoDB.",
                details=str(exc),
            ) from exc
        return record

    def update_fields(self, item_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        """Update specified attributes on an existing record and return the result."""
        existing = self.get_by_id(item_id)
        merged = {**existing, **{k: v for k, v in updates.items() if v is not None}}

        if self.is_mock:
            mock_store.get_table(self.table_name)[item_id] = merged
            return dict(merged)

        try:
            self._dynamodb_table().put_item(Item=to_dynamodb_item(merged))
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to update {self.resource_label} in DynamoDB.",
                details=str(exc),
            ) from exc
        return merged


def get_repositories(settings: Settings | None = None) -> dict[str, TableRepository]:
    """Build the 5 entity repositories bound to configured DynamoDB table names."""
    cfg = settings or get_settings()
    return {
        "users": TableRepository(
            table_name=cfg.dynamodb_users_table,
            pk_field="user_id",
            id_prefix="usr",
            resource_label="User",
            settings=cfg,
        ),
        "assets": TableRepository(
            table_name=cfg.dynamodb_assets_table,
            pk_field="asset_id",
            id_prefix="ast",
            resource_label="Asset",
            settings=cfg,
        ),
        "beneficiaries": TableRepository(
            table_name=cfg.dynamodb_beneficiaries_table,
            pk_field="beneficiary_id",
            id_prefix="ben",
            resource_label="Beneficiary",
            settings=cfg,
        ),
        "claims": TableRepository(
            table_name=cfg.dynamodb_claims_table,
            pk_field="claim_id",
            id_prefix="clm",
            resource_label="Claim",
            settings=cfg,
        ),
        "impact": TableRepository(
            table_name=cfg.dynamodb_impact_table,
            pk_field="impact_id",
            id_prefix="imp",
            resource_label="ImpactRecord",
            settings=cfg,
        ),
    }

