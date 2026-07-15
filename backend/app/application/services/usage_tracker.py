from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.sqlalchemy_models import UsageRecord
from app.infrastructure.cache.redis import redis_manager

logger = logging.getLogger(__name__)

AI_USAGE_PREFIX = "usage:ai:"
API_USAGE_PREFIX = "usage:api:"
RATE_LIMIT_WINDOW = 60
RATE_LIMIT_PREFIX = "rate_limit:"

TIER_LIMITS: dict[str, dict[str, int]] = {
    "free": {"ai_requests_per_day": 50, "api_requests_per_hour": 100, "storage_mb": 100, "team_members": 3},
    "starter": {"ai_requests_per_day": 200, "api_requests_per_hour": 500, "storage_mb": 500, "team_members": 10},
    "professional": {"ai_requests_per_day": 1000, "api_requests_per_hour": 2500, "storage_mb": 5000, "team_members": 50},
    "enterprise": {"ai_requests_per_day": 10000, "api_requests_per_hour": 50000, "storage_mb": -1, "team_members": -1},
}


class TrackUsageService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def track_ai_usage(
        self,
        organization_id: UUID,
        user_id: UUID,
        model: str,
        tokens: int,
        cost: float,
        metadata: Optional[dict[str, Any]] = None,
    ) -> None:
        record = UsageRecord(
            organization_id=organization_id,
            metric="ai_tokens",
            value=float(tokens),
        )
        self.db.add(record)

        cost_record = UsageRecord(
            organization_id=organization_id,
            metric="ai_cost",
            value=cost,
        )
        self.db.add(cost_record)

        date_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        await redis_manager.incr(f"{AI_USAGE_PREFIX}tokens:{organization_id}:{date_key}", tokens)
        await redis_manager.incr(f"{AI_USAGE_PREFIX}requests:{organization_id}:{date_key}")
        await redis_manager.expire(f"{AI_USAGE_PREFIX}tokens:{organization_id}:{date_key}", 86400 * 2)
        await redis_manager.expire(f"{AI_USAGE_PREFIX}requests:{organization_id}:{date_key}", 86400 * 2)

        logger.info(
            "AI usage tracked: org=%s user=%s model=%s tokens=%d cost=%.6f",
            organization_id, user_id, model, tokens, cost,
        )

    async def track_api_usage(
        self,
        organization_id: UUID,
        user_id: UUID,
        endpoint: str,
        method: str,
        status_code: int,
        duration_ms: float,
    ) -> None:
        record = UsageRecord(
            organization_id=organization_id,
            metric="api_request",
            value=1.0,
        )
        self.db.add(record)

        window_key = int(datetime.now(timezone.utc).timestamp() / RATE_LIMIT_WINDOW)
        await redis_manager.incr(
            f"{API_USAGE_PREFIX}requests:{organization_id}:{window_key}"
        )
        await redis_manager.expire(
            f"{API_USAGE_PREFIX}requests:{organization_id}:{window_key}",
            RATE_LIMIT_WINDOW * 2,
        )

        logger.debug(
            "API usage tracked: org=%s endpoint=%s method=%s status=%d duration=%.1fms",
            organization_id, endpoint, method, status_code, duration_ms,
        )

    async def get_usage_stats(
        self,
        organization_id: UUID,
        metric: Optional[str] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
    ) -> dict[str, Any]:
        query = select(
            UsageRecord.metric,
            func.sum(UsageRecord.value).label("total"),
            func.count(UsageRecord.id).label("count"),
        ).where(UsageRecord.organization_id == organization_id)

        if metric:
            query = query.where(UsageRecord.metric == metric)
        if since:
            query = query.where(UsageRecord.recorded_at >= since)
        if until:
            query = query.where(UsageRecord.recorded_at <= until)

        query = query.group_by(UsageRecord.metric)

        result = await self.db.execute(query)
        rows = result.all()

        stats: dict[str, Any] = {}
        for row in rows:
            stats[row.metric] = {
                "total": float(row.total) if row.total else 0.0,
                "count": row.count or 0,
            }

        return stats

    async def check_usage_limits(
        self,
        organization_id: UUID,
        tier: str = "free",
    ) -> dict[str, Any]:
        limits = TIER_LIMITS.get(tier, TIER_LIMITS["free"])
        now = datetime.now(timezone.utc)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        hour_start = now.replace(minute=0, second=0, microsecond=0)

        if limits.get("storage_mb", -1) == -1 or limits.get("team_members", -1) == -1:
            return {"unlimited": True, "limits": limits}

        ai_daily = await redis_manager.get(
            f"{AI_USAGE_PREFIX}requests:{organization_id}:{today_start.strftime('%Y-%m-%d')}"
        ) or 0

        window_key = int(now.timestamp() / RATE_LIMIT_WINDOW)
        api_hourly = await redis_manager.get(
            f"{API_USAGE_PREFIX}requests:{organization_id}:{window_key}"
        ) or 0

        result: dict[str, Any] = {
            "unlimited": False,
            "limits": limits,
            "current_usage": {
                "ai_requests_today": int(ai_daily) if isinstance(ai_daily, (int, float)) else 0,
                "api_requests_current_window": int(api_hourly) if isinstance(api_hourly, (int, float)) else 0,
            },
            "exceeded": [],
        }

        if isinstance(ai_daily, (int, float)) and limits.get("ai_requests_per_day") and int(ai_daily) >= limits["ai_requests_per_day"]:
            result["exceeded"].append("ai_requests_per_day")
        if isinstance(api_hourly, (int, float)) and limits.get("api_requests_per_hour") and int(api_hourly) >= limits["api_requests_per_hour"]:
            result["exceeded"].append("api_requests_per_hour")

        return result

    async def get_usage_history(
        self,
        organization_id: UUID,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        since = datetime.now(timezone.utc) - timedelta(days=days)
        query = select(
            func.date_trunc("day", UsageRecord.recorded_at).label("day"),
            UsageRecord.metric,
            func.sum(UsageRecord.value).label("total"),
        ).where(
            UsageRecord.organization_id == organization_id,
            UsageRecord.recorded_at >= since,
        ).group_by(
            func.date_trunc("day", UsageRecord.recorded_at),
            UsageRecord.metric,
        ).order_by("day")

        result = await self.db.execute(query)
        rows = result.all()

        history: dict[str, dict[str, float]] = {}
        for row in rows:
            day_str = str(row.day.date()) if hasattr(row.day, "date") else str(row.day)
            if day_str not in history:
                history[day_str] = {}
            history[day_str][row.metric] = float(row.total) if row.total else 0.0

        return [{"date": k, **v} for k, v in sorted(history.items())]
