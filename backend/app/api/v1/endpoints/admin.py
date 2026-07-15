from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth_deps import get_current_super_admin
from app.core.config import settings
from app.domain.models.sqlalchemy_models import (
    AIConversation,
    AuditLog,
    FeatureFlag,
    Organization,
    Subscription,
    UsageRecord,
    User,
)
from app.infrastructure.cache.redis import RedisManager
from app.infrastructure.database.session import get_db
from app.schemas.audit import AuditLogList, AuditLogResponse
from app.schemas.organization import OrganizationList, OrganizationResponse, OrganizationUpdate

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users")
async def admin_list_users(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    is_active: bool = Query(None),
    role: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    query = select(User).where(User.is_deleted == False)
    count_query = select(func.count(User.id)).where(User.is_deleted == False)

    if search:
        pattern = f"%{search}%"
        query = query.where(User.email.ilike(pattern) | User.full_name.ilike(pattern))
        count_query = count_query.where(User.email.ilike(pattern) | User.full_name.ilike(pattern))

    if is_active is not None:
        query = query.where(User.is_active == is_active)
        count_query = count_query.where(User.is_active == is_active)

    if role:
        query = query.where(User.role == role)
        count_query = count_query.where(User.role == role)

    query = query.order_by(User.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query.options(selectinload(User.organization)))
    users = result.scalars().all()

    items = []
    for u in users:
        items.append({
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "is_super_admin": u.is_super_admin,
            "mfa_enabled": u.mfa_enabled,
            "email_verified": u.email_verified,
            "organization_id": str(u.organization_id) if u.organization_id else None,
            "organization_name": u.organization.name if u.organization else None,
            "last_login_at": u.last_login_at.isoformat() if u.last_login_at else None,
            "created_at": u.created_at.isoformat(),
        })

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": (total + page_size - 1) // page_size if total > 0 else 1,
    }


@router.get("/organizations", response_model=OrganizationList)
async def admin_list_organizations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    tier: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    query = select(Organization).where(Organization.is_deleted == False)
    count_query = select(func.count(Organization.id)).where(Organization.is_deleted == False)

    if search:
        pattern = f"%{search}%"
        query = query.where(Organization.name.ilike(pattern) | Organization.slug.ilike(pattern))
        count_query = count_query.where(Organization.name.ilike(pattern) | Organization.slug.ilike(pattern))

    if tier:
        query = query.where(Organization.subscription_tier == tier)
        count_query = count_query.where(Organization.subscription_tier == tier)

    query = query.order_by(Organization.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query)
    orgs = result.scalars().all()

    items = []
    for org in orgs:
        user_count_result = await db.execute(
            select(func.count(User.id)).where(
                User.organization_id == org.id,
                User.is_deleted == False,
            )
        )
        resp = OrganizationResponse.model_validate(org)
        resp.user_count = user_count_result.scalar() or 0
        items.append(resp)

    return OrganizationList(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total > 0 else 1,
    )


@router.patch("/organizations/{org_id}", response_model=OrganizationResponse)
async def admin_update_organization(
    org_id: str,
    body: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    result = await db.execute(
        select(Organization).where(Organization.id == UUID(org_id), Organization.is_deleted == False)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    update_data = body.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(org, field, value)
    org.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(org)

    resp = OrganizationResponse.model_validate(org)
    user_count_result = await db.execute(
        select(func.count(User.id)).where(
            User.organization_id == org.id,
            User.is_deleted == False,
        )
    )
    resp.user_count = user_count_result.scalar() or 0
    return resp


@router.get("/audit-logs", response_model=AuditLogList)
async def admin_list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    action: str = Query(None),
    user_id: str = Query(None),
    organization_id: str = Query(None),
    severity: str = Query(None),
    start_date: str = Query(None),
    end_date: str = Query(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    query = select(AuditLog)
    count_query = select(func.count(AuditLog.id))

    if action:
        query = query.where(AuditLog.action == action)
        count_query = count_query.where(AuditLog.action == action)

    if user_id:
        query = query.where(AuditLog.user_id == UUID(user_id))
        count_query = count_query.where(AuditLog.user_id == UUID(user_id))

    if organization_id:
        query = query.where(AuditLog.organization_id == UUID(organization_id))
        count_query = count_query.where(AuditLog.organization_id == UUID(organization_id))

    if severity:
        query = query.where(AuditLog.severity == severity)
        count_query = count_query.where(AuditLog.severity == severity)

    if start_date:
        query = query.where(AuditLog.created_at >= datetime.fromisoformat(start_date))
        count_query = count_query.where(AuditLog.created_at >= datetime.fromisoformat(start_date))

    if end_date:
        query = query.where(AuditLog.created_at <= datetime.fromisoformat(end_date))
        count_query = count_query.where(AuditLog.created_at <= datetime.fromisoformat(end_date))

    query = query.order_by(AuditLog.created_at.desc())
    query = query.offset((page - 1) * page_size).limit(page_size)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    result = await db.execute(query)
    logs = result.scalars().all()

    return AuditLogList(
        items=[AuditLogResponse.model_validate(log) for log in logs],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total > 0 else 1,
    )


@router.get("/health")
async def admin_health():
    from app.infrastructure.database.session import db_manager
    from app.infrastructure.cache.redis import redis_manager

    db_healthy = await db_manager.health_check()
    redis_healthy = await redis_manager.health_check()

    return {
        "status": "healthy" if (db_healthy and redis_healthy) else "degraded",
        "version": settings.APP_VERSION,
        "database": "healthy" if db_healthy else "unhealthy",
        "redis": "healthy" if redis_healthy else "unhealthy",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/metrics")
async def admin_metrics(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    thirty_days_ago = now - timedelta(days=30)

    total_users = await db.execute(select(func.count(User.id)).where(User.is_deleted == False))
    active_users = await db.execute(select(func.count(User.id)).where(User.is_active == True, User.is_deleted == False))
    total_orgs = await db.execute(select(func.count(Organization.id)).where(Organization.is_deleted == False))
    total_conversations = await db.execute(select(func.count(AIConversation.id)).where(AIConversation.is_deleted == False))

    recent_usage = await db.execute(
        select(func.sum(UsageRecord.value)).where(
            UsageRecord.recorded_at >= thirty_days_ago,
            UsageRecord.metric.like("ai.%.tokens"),
        )
    )
    recent_cost = await db.execute(
        select(func.sum(UsageRecord.value)).where(
            UsageRecord.recorded_at >= thirty_days_ago,
            UsageRecord.metric.like("ai.%.cost"),
        )
    )

    today_logins = await db.execute(
        select(func.count(AuditLog.id)).where(
            AuditLog.action == "login.success",
            AuditLog.created_at >= today_start,
        )
    )

    return {
        "total_users": total_users.scalar() or 0,
        "active_users": active_users.scalar() or 0,
        "total_organizations": total_orgs.scalar() or 0,
        "total_conversations": total_conversations.scalar() or 0,
        "ai_tokens_30d": recent_usage.scalar() or 0,
        "ai_cost_30d": recent_cost.scalar() or 0.0,
        "today_logins": today_logins.scalar() or 0,
        "timestamp": now.isoformat(),
    }


@router.get("/feature-flags")
async def admin_get_feature_flags(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    result = await db.execute(select(FeatureFlag).where(FeatureFlag.organization_id == None))
    db_flags = result.scalars().all()

    flags = dict(settings.FEATURE_FLAGS)
    for f in db_flags:
        flags[f.flag_key] = f.flag_value

    return {"feature_flags": flags}


@router.patch("/feature-flags")
async def admin_update_feature_flags(
    flags: dict[str, bool],
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_super_admin),
):
    for key, value in flags.items():
        result = await db.execute(
            select(FeatureFlag).where(
                FeatureFlag.flag_key == key,
                FeatureFlag.organization_id == None,
            )
        )
        flag = result.scalar_one_or_none()
        if flag:
            flag.flag_value = value
        else:
            db.add(FeatureFlag(flag_key=key, flag_value=value))

    await db.commit()
    return {"message": "Feature flags updated", "feature_flags": flags}


@router.get("/background-jobs")
async def admin_background_jobs(
    current_user: User = Depends(get_current_super_admin),
):
    try:
        from app.infrastructure.background_tasks.celery_app import celery_app

        inspect = celery_app.control.inspect()
        active = inspect.active() or {}
        scheduled = inspect.scheduled() or {}
        reserved = inspect.reserved() or {}

        return {
            "active": sum(len(v) for v in active.values()),
            "scheduled": sum(len(v) for v in scheduled.values()),
            "reserved": sum(len(v) for v in reserved.values()),
            "queues": list(active.keys()),
        }
    except Exception as e:
        logger.warning("Failed to inspect celery: %s", e)
        return {
            "active": 0,
            "scheduled": 0,
            "reserved": 0,
            "queues": [],
            "error": str(e),
        }
