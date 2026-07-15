from fastapi import APIRouter

from app.api.v1.endpoints import (
    admin,
    ai,
    analytics,
    auth,
    billing,
    documents,
    organizations,
    users,
)

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(organizations.router)
api_v1_router.include_router(ai.router)
api_v1_router.include_router(documents.router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(billing.router)
api_v1_router.include_router(analytics.router)
