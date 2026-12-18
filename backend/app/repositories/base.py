"""Generic repository supporting both local mock storage and Amazon DynamoDB.

Supports primary-key lookups, Global Secondary Index (GSI) queries,
atomic DynamoDB `TransactWriteItems` lifecycle operations, thread-safe mock
critical sections, and consistent boto3 error translation.
"""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from boto3.dynamodb.conditions import Key
from boto3.dynamodb.types import TypeSerializer
from botocore.exceptions import BotoCoreError, ClientError

from app.core.config import Settings, get_settings
from app.core.exceptions import ConflictError, DatabaseError, NotFoundError
from app.db.dynamodb import from_dynamodb_item, get_dynamodb_resource, to_dynamodb_item
from app.db.mock_store import mock_store

_type_serializer = TypeSerializer()


def _serialize_dynamodb_map(data: dict[str, Any]) -> dict[str, Any]:
    """Convert a Python dict into a DynamoDB low-level AttributeValue map."""
    return {
        key: _type_serializer.serialize(value)
        for key, value in to_dynamodb_item(data).items()
    }


def _raise_for_transaction_error(
    exc: ClientError,
    conflict_message: str,
    db_message: str,
    duplicate_claim_message: str | None = None,
) -> None:
    """Translate DynamoDB conditional/transaction failures without hiding outages."""
    error_code = exc.response.get("Error", {}).get("Code")
    if error_code == "ConditionalCheckFailedException":
        raise ConflictError(conflict_message) from exc

    if error_code == "TransactionCanceledException":
        reasons = exc.response.get("CancellationReasons") or []
        reason_codes = [r.get("Code") for r in reasons if isinstance(r, dict)]
        if (
            duplicate_claim_message
            and len(reasons) >= 2
            and isinstance(reasons[1], dict)
            and reasons[1].get("Code") == "ConditionalCheckFailed"
            and (
                not isinstance(reasons[0], dict)
                or reasons[0].get("Code") in (None, "None")
            )
        ):
            raise ConflictError(duplicate_claim_message) from exc
        if any(
            code in {"ConditionalCheckFailed", "TransactionConflict"}
            for code in reason_codes
        ):
            raise ConflictError(conflict_message) from exc

    raise DatabaseError(db_message) from exc


def utc_now_iso() -> str:
    """Return an ISO-8601 UTC timestamp string suitable for DynamoDB sort keys."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


class TableRepository:
    """Unified CRUD + GSI query repository for a single DynamoDB table."""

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

    def query_by_index(
        self,
        index_name: str,
        key_name: str,
        key_value: Any,
    ) -> list[dict[str, Any]]:
        """Query records efficiently using a DynamoDB Global Secondary Index (GSI)."""
        if self.is_mock:
            with mock_store.lock:
                return [
                    dict(item)
                    for item in mock_store.get_table(self.table_name).values()
                    if item.get(key_name) == key_value
                ]

        try:
            table = self._dynamodb_table()
            response = table.query(
                IndexName=index_name,
                KeyConditionExpression=Key(key_name).eq(key_value),
            )
            raw_items = response.get("Items", [])
            while "LastEvaluatedKey" in response:
                response = table.query(
                    IndexName=index_name,
                    KeyConditionExpression=Key(key_name).eq(key_value),
                    ExclusiveStartKey=response["LastEvaluatedKey"],
                )
                raw_items.extend(response.get("Items", []))
            return [from_dynamodb_item(item) for item in raw_items]
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to query index '{index_name}' on table '{self.table_name}'."
            ) from exc

    def list_items(self, filters: dict[str, Any] | None = None) -> list[dict[str, Any]]:
        """Return records, optionally filtered by exact field matches."""
        active_filters = {k: v for k, v in (filters or {}).items() if v is not None}

        if self.is_mock:
            with mock_store.lock:
                items = [
                    dict(item)
                    for item in mock_store.get_table(self.table_name).values()
                ]
        else:
            try:
                table = self._dynamodb_table()
                response = table.scan()
                raw_items = response.get("Items", [])
                while "LastEvaluatedKey" in response:
                    response = table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
                    raw_items.extend(response.get("Items", []))
                items = [from_dynamodb_item(item) for item in raw_items]
            except (ClientError, BotoCoreError) as exc:
                raise DatabaseError(
                    f"Failed to read from DynamoDB table '{self.table_name}'."
                ) from exc

        if not active_filters:
            return [dict(item) for item in items]

        return [
            dict(item)
            for item in items
            if all(item.get(key) == value for key, value in active_filters.items())
        ]

    def get_by_id(self, item_id: str) -> dict[str, Any]:
        """Fetch one record by its partition key or raise NotFoundError."""
        if self.is_mock:
            with mock_store.lock:
                item = mock_store.get_table(self.table_name).get(item_id)
                if not item:
                    raise NotFoundError(self.resource_label, item_id)
                return dict(item)

        try:
            response = self._dynamodb_table().get_item(Key={self.pk_field: item_id})
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to fetch {self.resource_label} from DynamoDB."
            ) from exc

        item = response.get("Item")
        if not item:
            raise NotFoundError(self.resource_label, item_id)
        return from_dynamodb_item(item)

    def create_item(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Insert a new record with conditional duplicate prevention in DynamoDB."""
        record = dict(payload)
        record.setdefault(self.pk_field, self.generate_id())

        if self.is_mock:
            with mock_store.lock:
                table = mock_store.get_table(self.table_name)
                pk = record[self.pk_field]
                if pk in table:
                    raise ConflictError(f"{self.resource_label} '{pk}' already exists.")
                table[pk] = dict(record)
                return dict(record)

        try:
            self._dynamodb_table().put_item(
                Item=to_dynamodb_item(record),
                ConditionExpression=f"attribute_not_exists({self.pk_field})",
            )
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                raise ConflictError(f"{self.resource_label} already exists.") from exc
            raise DatabaseError(
                f"Failed to write {self.resource_label} to DynamoDB."
            ) from exc
        except BotoCoreError as exc:
            raise DatabaseError(
                f"Failed to write {self.resource_label} to DynamoDB."
            ) from exc
        return record

    def update_fields(self, item_id: str, updates: dict[str, Any]) -> dict[str, Any]:
        """Update specified attributes on an existing record and return the result."""
        clean_updates = {k: v for k, v in updates.items() if v is not None}

        if self.is_mock:
            with mock_store.lock:
                table = mock_store.get_table(self.table_name)
                existing = table.get(item_id)
                if not existing:
                    raise NotFoundError(self.resource_label, item_id)
                merged = {**existing, **clean_updates}
                table[item_id] = merged
                return dict(merged)

        existing = self.get_by_id(item_id)
        if not clean_updates:
            return existing

        try:
            expr_names = {f"#attr_{idx}": key for idx, key in enumerate(clean_updates)}
            expr_values = {
                f":val_{idx}": value
                for idx, value in enumerate(to_dynamodb_item(clean_updates).values())
            }
            set_clauses = [
                f"#attr_{idx} = :val_{idx}" for idx in range(len(clean_updates))
            ]
            response = self._dynamodb_table().update_item(
                Key={self.pk_field: item_id},
                UpdateExpression="SET " + ", ".join(set_clauses),
                ExpressionAttributeNames=expr_names,
                ExpressionAttributeValues=expr_values,
                ConditionExpression=f"attribute_exists({self.pk_field})",
                ReturnValues="ALL_NEW",
            )
            return from_dynamodb_item(response["Attributes"])
        except (ClientError, BotoCoreError) as exc:
            raise DatabaseError(
                f"Failed to update {self.resource_label} in DynamoDB."
            ) from exc


class ClaimTransactionRepository:
    """Executes atomic multi-table claim and asset lifecycle transitions.

    Uses DynamoDB `TransactWriteItems` when `DATA_SOURCE="dynamodb"` and an
    in-process `threading.RLock` critical section when `DATA_SOURCE="mock"`.
    """

    def __init__(self, repos: dict[str, TableRepository]) -> None:
        self.assets_repo = repos["assets"]
        self.claims_repo = repos["claims"]
        self.beneficiaries_repo = repos["beneficiaries"]
        self.settings = self.claims_repo.settings

    @property
    def is_mock(self) -> bool:
        return self.settings.data_source == "mock"

    def _dynamodb_client(self):
        return get_dynamodb_resource(self.settings).meta.client

    def reserve_asset_and_create_claim(
        self,
        asset_id: str,
        claim_payload: dict[str, Any],
        now: str,
    ) -> dict[str, Any]:
        """Atomically reserve an AVAILABLE asset and create a pending_review claim."""
        claim_id = claim_payload.get("claim_id") or self.claims_repo.generate_id()
        claim_record = {
            **claim_payload,
            "claim_id": claim_id,
            "asset_id": asset_id,
            "status": "pending_review",
            "requested_at": now,
            "updated_at": now,
        }

        if self.is_mock:
            with mock_store.lock:
                assets_table = mock_store.get_table(self.assets_repo.table_name)
                claims_table = mock_store.get_table(self.claims_repo.table_name)

                asset = assets_table.get(asset_id)
                if not asset:
                    raise NotFoundError("Asset", asset_id)
                if asset.get("status") != "available":
                    raise ConflictError("This asset is no longer available for claiming.")
                if claim_id in claims_table:
                    raise ConflictError("Claim ID already exists. Please retry your request.")

                updated_asset = {
                    **asset,
                    "status": "reserved",
                    "active_claim_id": claim_id,
                    "updated_at": now,
                }
                new_claim = dict(claim_record)
                assets_table[asset_id] = updated_asset
                claims_table[claim_id] = new_claim
                return dict(new_claim)

        transact_items = [
            {
                "Update": {
                    "TableName": self.assets_repo.table_name,
                    "Key": _serialize_dynamodb_map({"asset_id": asset_id}),
                    "UpdateExpression": (
                        "SET #status = :reserved, "
                        "#active_claim_id = :claim_id, "
                        "#updated_at = :now"
                    ),
                    "ConditionExpression": (
                        "attribute_exists(asset_id) AND #status = :available"
                    ),
                    "ExpressionAttributeNames": {
                        "#status": "status",
                        "#active_claim_id": "active_claim_id",
                        "#updated_at": "updated_at",
                    },
                    "ExpressionAttributeValues": _serialize_dynamodb_map(
                        {
                            ":reserved": "reserved",
                            ":available": "available",
                            ":claim_id": claim_id,
                            ":now": now,
                        }
                    ),
                }
            },
            {
                "Put": {
                    "TableName": self.claims_repo.table_name,
                    "Item": _serialize_dynamodb_map(claim_record),
                    "ConditionExpression": "attribute_not_exists(claim_id)",
                }
            },
        ]

        try:
            self._dynamodb_client().transact_write_items(TransactItems=transact_items)
        except ClientError as exc:
            _raise_for_transaction_error(
                exc,
                conflict_message="This asset is no longer available for claiming.",
                db_message="Failed to execute asset claim transaction in DynamoDB.",
                duplicate_claim_message="Claim ID already exists. Please retry your request.",
            )
        except BotoCoreError as exc:
            raise DatabaseError(
                "Failed to connect to DynamoDB for asset claim transaction."
            ) from exc

        return dict(claim_record)

    def transition_claim_lifecycle(
        self,
        claim: dict[str, Any],
        next_status: str,
        now: str,
    ) -> dict[str, Any]:
        """Atomically transition a claim and synchronize linked asset/beneficiary records."""
        claim_id = claim["claim_id"]
        asset_id = claim["asset_id"]
        beneficiary_id = claim["beneficiary_id"]

        if self.is_mock:
            return self._transition_mock(claim_id, asset_id, beneficiary_id, next_status, now)

        transact_items = self._build_transition_items(
            claim_id=claim_id,
            asset_id=asset_id,
            beneficiary_id=beneficiary_id,
            next_status=next_status,
            now=now,
        )

        try:
            self._dynamodb_client().transact_write_items(TransactItems=transact_items)
        except ClientError as exc:
            _raise_for_transaction_error(
                exc,
                conflict_message=(
                    "Claim or asset state has changed and this transition is no longer valid."
                ),
                db_message="Failed to update claim lifecycle transaction in DynamoDB.",
            )
        except BotoCoreError as exc:
            raise DatabaseError(
                "Failed to connect to DynamoDB for claim lifecycle transaction."
            ) from exc

        return {**claim, "status": next_status, "updated_at": now}

    def _transition_mock(
        self,
        claim_id: str,
        asset_id: str,
        beneficiary_id: str,
        next_status: str,
        now: str,
    ) -> dict[str, Any]:
        with mock_store.lock:
            claims_table = mock_store.get_table(self.claims_repo.table_name)
            assets_table = mock_store.get_table(self.assets_repo.table_name)
            bens_table = mock_store.get_table(self.beneficiaries_repo.table_name)

            live_claim = claims_table.get(claim_id)
            if not live_claim:
                raise NotFoundError("Claim", claim_id)
            live_asset = assets_table.get(asset_id)
            if not live_asset:
                raise NotFoundError("Asset", asset_id)

            live_ben = bens_table.get(beneficiary_id)
            if next_status in {"approved", "delivered"} and not live_ben:
                raise NotFoundError("Beneficiary", beneficiary_id)

            current_claim_status = live_claim.get("status")
            current_asset_status = live_asset.get("status")
            active_claim_id = live_asset.get("active_claim_id")

            updated_claim = {**live_claim, "status": next_status, "updated_at": now}
            updated_asset: dict[str, Any] | None = None
            updated_ben: dict[str, Any] | None = None

            if next_status == "approved":
                if (
                    current_claim_status != "pending_review"
                    or current_asset_status != "reserved"
                    or active_claim_id != claim_id
                ):
                    raise ConflictError(
                        "Claim or asset state has changed and this transition is no longer valid."
                    )
                updated_asset = {**live_asset, "status": "claimed", "updated_at": now}
                updated_ben = {**live_ben, "readiness_status": "matched", "updated_at": now}

            elif next_status == "in_transit":
                if (
                    current_claim_status != "approved"
                    or current_asset_status != "claimed"
                    or active_claim_id != claim_id
                ):
                    raise ConflictError(
                        "Claim or asset state has changed and this transition is no longer valid."
                    )

            elif next_status == "delivered":
                if (
                    current_claim_status not in {"approved", "in_transit"}
                    or current_asset_status != "claimed"
                    or active_claim_id != claim_id
                ):
                    raise ConflictError(
                        "Claim or asset state has changed and this transition is no longer valid."
                    )
                updated_asset = {
                    **live_asset,
                    "status": "deployed",
                    "active_claim_id": None,
                    "updated_at": now,
                }
                updated_ben = {**live_ben, "readiness_status": "active", "updated_at": now}

            elif next_status == "rejected":
                if (
                    current_claim_status != "pending_review"
                    or current_asset_status != "reserved"
                    or active_claim_id != claim_id
                ):
                    raise ConflictError(
                        "Claim or asset state has changed and this transition is no longer valid."
                    )
                updated_asset = {
                    **live_asset,
                    "status": "available",
                    "active_claim_id": None,
                    "updated_at": now,
                }
            else:
                raise ConflictError(f"Unsupported claim transition target '{next_status}'.")

            claims_table[claim_id] = updated_claim
            if updated_asset is not None:
                assets_table[asset_id] = updated_asset
            if updated_ben is not None:
                bens_table[beneficiary_id] = updated_ben

            return dict(updated_claim)

    def _build_transition_items(
        self,
        claim_id: str,
        asset_id: str,
        beneficiary_id: str,
        next_status: str,
        now: str,
    ) -> list[dict[str, Any]]:
        if next_status == "approved":
            return [
                {
                    "Update": {
                        "TableName": self.claims_repo.table_name,
                        "Key": _serialize_dynamodb_map({"claim_id": claim_id}),
                        "UpdateExpression": "SET #status = :next_status, #updated_at = :now",
                        "ConditionExpression": (
                            "attribute_exists(claim_id) AND #status = :pending_review"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":next_status": "approved",
                                ":pending_review": "pending_review",
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "Update": {
                        "TableName": self.assets_repo.table_name,
                        "Key": _serialize_dynamodb_map({"asset_id": asset_id}),
                        "UpdateExpression": "SET #status = :claimed, #updated_at = :now",
                        "ConditionExpression": (
                            "attribute_exists(asset_id) "
                            "AND #status = :reserved "
                            "AND #active_claim_id = :claim_id"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#active_claim_id": "active_claim_id",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":claimed": "claimed",
                                ":reserved": "reserved",
                                ":claim_id": claim_id,
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "Update": {
                        "TableName": self.beneficiaries_repo.table_name,
                        "Key": _serialize_dynamodb_map({"beneficiary_id": beneficiary_id}),
                        "UpdateExpression": (
                            "SET #readiness_status = :matched, #updated_at = :now"
                        ),
                        "ConditionExpression": "attribute_exists(beneficiary_id)",
                        "ExpressionAttributeNames": {
                            "#readiness_status": "readiness_status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {":matched": "matched", ":now": now}
                        ),
                    }
                },
            ]

        if next_status == "in_transit":
            return [
                {
                    "Update": {
                        "TableName": self.claims_repo.table_name,
                        "Key": _serialize_dynamodb_map({"claim_id": claim_id}),
                        "UpdateExpression": "SET #status = :next_status, #updated_at = :now",
                        "ConditionExpression": (
                            "attribute_exists(claim_id) AND #status = :approved"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":next_status": "in_transit",
                                ":approved": "approved",
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "ConditionCheck": {
                        "TableName": self.assets_repo.table_name,
                        "Key": _serialize_dynamodb_map({"asset_id": asset_id}),
                        "ConditionExpression": (
                            "attribute_exists(asset_id) "
                            "AND #status = :claimed "
                            "AND #active_claim_id = :claim_id"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#active_claim_id": "active_claim_id",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {":claimed": "claimed", ":claim_id": claim_id}
                        ),
                    }
                },
            ]

        if next_status == "delivered":
            return [
                {
                    "Update": {
                        "TableName": self.claims_repo.table_name,
                        "Key": _serialize_dynamodb_map({"claim_id": claim_id}),
                        "UpdateExpression": "SET #status = :next_status, #updated_at = :now",
                        "ConditionExpression": (
                            "attribute_exists(claim_id) "
                            "AND (#status = :approved OR #status = :in_transit)"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":next_status": "delivered",
                                ":approved": "approved",
                                ":in_transit": "in_transit",
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "Update": {
                        "TableName": self.assets_repo.table_name,
                        "Key": _serialize_dynamodb_map({"asset_id": asset_id}),
                        "UpdateExpression": (
                            "SET #status = :deployed, #updated_at = :now "
                            "REMOVE #active_claim_id"
                        ),
                        "ConditionExpression": (
                            "attribute_exists(asset_id) "
                            "AND #status = :claimed "
                            "AND #active_claim_id = :claim_id"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#active_claim_id": "active_claim_id",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":deployed": "deployed",
                                ":claimed": "claimed",
                                ":claim_id": claim_id,
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "Update": {
                        "TableName": self.beneficiaries_repo.table_name,
                        "Key": _serialize_dynamodb_map({"beneficiary_id": beneficiary_id}),
                        "UpdateExpression": (
                            "SET #readiness_status = :active, #updated_at = :now"
                        ),
                        "ConditionExpression": "attribute_exists(beneficiary_id)",
                        "ExpressionAttributeNames": {
                            "#readiness_status": "readiness_status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {":active": "active", ":now": now}
                        ),
                    }
                },
            ]

        if next_status == "rejected":
            return [
                {
                    "Update": {
                        "TableName": self.claims_repo.table_name,
                        "Key": _serialize_dynamodb_map({"claim_id": claim_id}),
                        "UpdateExpression": "SET #status = :next_status, #updated_at = :now",
                        "ConditionExpression": (
                            "attribute_exists(claim_id) AND #status = :pending_review"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":next_status": "rejected",
                                ":pending_review": "pending_review",
                                ":now": now,
                            }
                        ),
                    }
                },
                {
                    "Update": {
                        "TableName": self.assets_repo.table_name,
                        "Key": _serialize_dynamodb_map({"asset_id": asset_id}),
                        "UpdateExpression": (
                            "SET #status = :available, #updated_at = :now "
                            "REMOVE #active_claim_id"
                        ),
                        "ConditionExpression": (
                            "attribute_exists(asset_id) "
                            "AND #status = :reserved "
                            "AND #active_claim_id = :claim_id"
                        ),
                        "ExpressionAttributeNames": {
                            "#status": "status",
                            "#active_claim_id": "active_claim_id",
                            "#updated_at": "updated_at",
                        },
                        "ExpressionAttributeValues": _serialize_dynamodb_map(
                            {
                                ":available": "available",
                                ":reserved": "reserved",
                                ":claim_id": claim_id,
                                ":now": now,
                            }
                        ),
                    }
                },
            ]

        raise ConflictError(f"Unsupported claim transition target '{next_status}'.")

    def update_asset_availability(
        self,
        asset_id: str,
        next_status: str,
        now: str,
    ) -> dict[str, Any]:
        """Conditionally toggle an asset between 'available' and 'maintenance'."""
        if next_status not in {"available", "maintenance"}:
            raise ConflictError(
                "Asset status transitions to reserved, claimed, or deployed are managed by claims."
            )

        if self.is_mock:
            with mock_store.lock:
                assets_table = mock_store.get_table(self.assets_repo.table_name)
                asset = assets_table.get(asset_id)
                if not asset:
                    raise NotFoundError("Asset", asset_id)
                if asset.get("status") not in {"available", "maintenance"}:
                    raise ConflictError(
                        f"Cannot manually change status of an asset that is currently '{asset.get('status')}'."
                    )
                updated = {**asset, "status": next_status, "updated_at": now}
                assets_table[asset_id] = updated
                return dict(updated)

        try:
            response = self.assets_repo._dynamodb_table().update_item(
                Key={"asset_id": asset_id},
                UpdateExpression="SET #status = :next_status, #updated_at = :now",
                ConditionExpression=(
                    "attribute_exists(asset_id) AND (#status = :avail OR #status = :maint)"
                ),
                ExpressionAttributeNames={
                    "#status": "status",
                    "#updated_at": "updated_at",
                },
                ExpressionAttributeValues={
                    ":next_status": next_status,
                    ":avail": "available",
                    ":maint": "maintenance",
                    ":now": now,
                },
                ReturnValues="ALL_NEW",
            )
            return from_dynamodb_item(response["Attributes"])
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") == "ConditionalCheckFailedException":
                # Distinguish missing asset from non-editable status
                self.assets_repo.get_by_id(asset_id)
                raise ConflictError(
                    "Asset is no longer eligible for manual availability changes."
                ) from exc
            raise DatabaseError("Failed to update Asset in DynamoDB.") from exc
        except BotoCoreError as exc:
            raise DatabaseError("Failed to update Asset in DynamoDB.") from exc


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
