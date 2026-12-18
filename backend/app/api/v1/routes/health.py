"""Health check and platform metadata endpoint."""

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Check API health and active data layer mode")
def health_check(settings: Settings = Depends(get_settings)) -> dict:
    """Confirm the FastAPI service is running and report Stage 1 integrations."""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "environment": settings.app_env,
        "data_source": settings.data_source,
        "aws_region": settings.aws_region,
        "integrations": {
            "dynamodb": "active" if settings.data_source == "dynamodb" else "mock_mode",
            "s3_media_storage": "planned_stage_2",
            "bedrock_ai_matching": "planned_stage_3",
        },
    }

