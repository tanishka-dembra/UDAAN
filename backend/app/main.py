"""FastAPI entry point for UDAAN — Asset-to-Income Bank.

Run locally from `backend/`:
    uvicorn app.main:app --reload --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers


def create_app() -> FastAPI:
    """Application factory creating and configuring the FastAPI instance."""
    settings = get_settings()

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        description=(
            "Stage 1 Foundation API for UDAAN — connecting unused productive assets "
            "from donors to underprivileged beneficiaries via partner NGOs."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Allow the Vite React dev server to call the FastAPI backend safely
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)
    app.include_router(api_router, prefix=settings.api_v1_prefix)

    @app.get("/", tags=["Root"])
    def root() -> dict[str, str]:
        return {
            "message": "UDAAN Asset-to-Income Bank API",
            "docs": "/docs",
            "health": f"{settings.api_v1_prefix}/health",
        }

    return app


app = create_app()

