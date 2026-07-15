from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth_deps import get_current_active_user
from app.domain.models.sqlalchemy_models import (
    AIConversation,
    AIMessage,
    AuditLog,
    UsageRecord,
    User as DBUser,
)
from app.infrastructure.database.session import get_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _org_filter(org_id, column, record_at_col=None, start_date=None):
    conditions = []
    if org_id:
        conditions.append(column == org_id)
    if start_date and record_at_col is not None:
        conditions.append(record_at_col >= start_date)
    return conditions


@router.get("/dashboard")
async def get_dashboard(
    db: AsyncSession = Depends(get_db),
    current_user: DBUser = Depends(get_current_active_user),
):
    org_id = current_user.organization_id
    if not org_id and not current_user.is_super_admin:
        raise HTTPException(status_code=400, detail="No organization found")

    last_30_days = datetime.now(timezone.utc) - timedelta(days=30)

    token_val = await db.execute(
        select(func.coalesce(func.sum(UsageRecord.value), 0)).where(
            UsageRecord.metric.like("ai.%.tokens"),
            UsageRecord.recorded_at >= last_30_days,
            UsageRecord.organization_id == org_id if org_id else True,
        )
    )
    cost_val = await db.execute(
        select(func.coalesce(func.sum(UsageRecord.value), 0.0)).where(
            UsageRecord.metric.like("ai.%.cost"),
            UsageRecord.recorded_at >= last_30_days,
            UsageRecord.organization_id == org_id if org_id else True,
        )
    )

    daily_rows = await db.execute(
        select(
            func.date_trunc("day", UsageRecord.recorded_at).label("day"),
            func.sum(UsageRecord.value).label("tokens"),
        ).where(
            UsageRecord.metric.like("ai.%.tokens"),
            UsageRecord.recorded_at >= last_30_days,
            UsageRecord.organization_id == org_id if org_id else True,
        ).group_by(text("day")).order_by(text("day"))
    )
    daily_usage = [
        {"date": r.day.isoformat(), "tokens": int(r.tokens)} for r in daily_rows
    ]

    model_rows = await db.execute(
        select(
            AIMessage.model,
            func.count(AIMessage.id).label("count"),
            func.sum(AIMessage.tokens).label("tokens"),
            func.sum(AIMessage.cost).label("cost"),
        ).where(AIMessage.created_at >= last_30_days).group_by(AIMessage.model).order_by(text("tokens desc"))
    )
    model_breakdown = [
        {"model": r.model, "count": int(r.count), "tokens": int(r.tokens or 0), "cost": float(r.cost or 0)}
        for r in model_rows
    ]

    activity_rows = await db.execute(
        select(
            func.date_trunc("day", AuditLog.created_at).label("day"),
            func.count(AuditLog.id).label("actions"),
        ).where(
            AuditLog.action == "login.success",
            AuditLog.created_at >= last_30_days,
            AuditLog.organization_id == org_id if org_id else True,
        ).group_by(text("day")).order_by(text("day"))
    )
    user_activity = [
        {"date": r.day.isoformat(), "logins": int(r.actions)} for r in activity_rows
    ]

    return {
        "period": {"start": last_30_days.isoformat(), "end": datetime.now(timezone.utc).isoformat()},
        "summary": {
            "total_tokens": int(token_val.scalar() or 0),
            "total_cost": float(cost_val.scalar() or 0.0),
            "daily_usage": daily_usage,
        },
        "models": model_breakdown,
        "user_activity": user_activity,
    }


@router.get("/usage/daily")
async def get_daily_usage(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: DBUser = Depends(get_current_active_user),
):
    org_id = current_user.organization_id
    start_date = datetime.now(timezone.utc) - timedelta(days=days)

    rows = await db.execute(
        select(
            func.date_trunc("day", UsageRecord.recorded_at).label("day"),
            UsageRecord.metric,
            func.sum(UsageRecord.value).label("value"),
        ).where(
            UsageRecord.recorded_at >= start_date,
            UsageRecord.organization_id == org_id if org_id else True,
        ).group_by(text("day"), UsageRecord.metric).order_by(text("day"))
    )

    daily: dict[str, dict[str, Any]] = {}
    for r in rows:
        day = r.day.isoformat() if hasattr(r.day, "isoformat") else str(r.day)
        if day not in daily:
            daily[day] = {"date": day, "tokens": 0, "cost": 0.0, "requests": 0}
        if "tokens" in r.metric:
            daily[day]["tokens"] += int(r.value or 0)
            daily[day]["requests"] += 1
        elif "cost" in r.metric:
            daily[day]["cost"] += float(r.value or 0)

    return {"days": days, "data": sorted(daily.values(), key=lambda x: x["date"])}


@router.get("/usage/by-model")
async def get_usage_by_model(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: DBUser = Depends(get_current_active_user),
):
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    rows = await db.execute(
        select(
            AIMessage.model,
            func.count(AIMessage.id).label("message_count"),
            func.sum(AIMessage.tokens).label("total_tokens"),
            func.sum(AIMessage.cost).label("total_cost"),
        ).where(AIMessage.created_at >= start_date).group_by(AIMessage.model).order_by(text("total_tokens desc"))
    )
    return {
        "models": [
            {
                "model": r.model,
                "message_count": int(r.message_count),
                "total_tokens": int(r.total_tokens or 0),
                "total_cost": float(r.total_cost or 0),
            }
            for r in rows
        ]
    }


@router.get("/users/summary")
async def get_user_summary(
    db: AsyncSession = Depends(get_db),
    current_user: DBUser = Depends(get_current_active_user),
):
    org_id = current_user.organization_id
    base = [DBUser.is_deleted == False]
    if org_id:
        base.append(DBUser.organization_id == org_id)

    total = await db.execute(select(func.count(DBUser.id)).where(*base))
    active = await db.execute(select(func.count(DBUser.id)).where(*base, DBUser.is_active == True))
    mfa = await db.execute(select(func.count(DBUser.id)).where(*base, DBUser.mfa_enabled == True))

    role_rows = await db.execute(
        select(DBUser.role, func.count(DBUser.id).label("count")).where(*base).group_by(DBUser.role)
    )

    return {
        "total_users": int(total.scalar() or 0),
        "active_users": int(active.scalar() or 0),
        "mfa_enabled": int(mfa.scalar() or 0),
        "roles": {r.role: int(r.count) for r in role_rows},
    }


@router.get("/conversations/summary")
async def get_conversation_summary(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: DBUser = Depends(get_current_active_user),
):
    org_id = current_user.organization_id
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    base = [AIConversation.is_deleted == False, AIConversation.created_at >= start_date]
    if org_id:
        base.append(AIConversation.organization_id == org_id)

    total = await db.execute(select(func.count(AIConversation.id)).where(*base))
    cost = await db.execute(select(func.coalesce(func.sum(AIConversation.total_cost), 0.0)).where(*base))
    tokens = await db.execute(select(func.coalesce(func.sum(AIConversation.total_tokens), 0)).where(*base))

    t = int(total.scalar() or 0)
    return {
        "period_days": days,
        "total_conversations": t,
        "total_cost": float(cost.scalar() or 0.0),
        "total_tokens": int(tokens.scalar() or 0),
        "avg_cost_per_conversation": float((cost.scalar() or 0.0) / max(t, 1)),
        "avg_tokens_per_conversation": int((tokens.scalar() or 0) / max(t, 1)),
    }
