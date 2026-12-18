"""Health check and platform integration status endpoint."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.db.dynamodb import check_dynamodb_connection

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API health and active AWS/mock integration status")
def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Confirm FastAPI status and test DynamoDB/S3 readiness when configured."""
    if settings.data_source == "dynamodb":
        db_ok, db_detail = check_dynamodb_connection(settings)
        db_status = "active" if db_ok else f"degraded ({db_detail})"
    else:
        db_ok = True
        db_status = "mock_mode"

    s3_status = (
        "active"
        if (settings.data_source == "dynamodb" and settings.s3_bucket_name)
        else "mock_mode"
    )

    return {
        "status": "healthy" if db_ok else "degraded",
        "service": settings.app_name,
        "environment": settings.app_env,
        "data_source": settings.data_source,
        "localstack": settings.is_localstack,
        "aws_region": settings.aws_region,
        "integrations": {
            "dynamodb": db_status,
            "s3_media_storage": s3_status,
            "atomic_transactions": "dynamodb_transact_write_items"
            if settings.data_source == "dynamodb"
            else "mock_thread_lock",
        },
    }
