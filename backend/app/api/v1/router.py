"""Aggregate all API v1 route modules under one router."""

from fastapi import APIRouter

from app.api.v1.routes import (
    assets,
    auth,
    beneficiaries,
    claims,
    dashboard,
    health,
    impact,
    users,
)

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(users.router)
api_router.include_router(assets.router)
api_router.include_router(beneficiaries.router)
api_router.include_router(claims.router)
api_router.include_router(impact.router)
