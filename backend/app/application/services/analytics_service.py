from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import Date, case, cast, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.sqlalchemy_models import (
    AIMessage,
    AIConversation,
    AuditLog,
    Organization,
    Session,
    UsageRecord,
    User,
)

logger = logging.getLogger(__name__)


class AnalyticsService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_dashboard_metrics(
        self, org_id: Optional[UUID] = None
    ) -> dict[str, Any]:
        total_users = await self._count_users(org_id)
        active_sessions = await self._count_active_sessions(org_id)
        revenue = await self._get_revenue(org_id)
        ai_usage = await self._get_ai_usage(org_id)

        return {
            "total_users": total_users,
            "active_sessions": active_sessions,
            "revenue": revenue,
            "ai_usage": ai_usage,
            "period": "current",
        }

    async def get_trends(
        self,
        metric: str,
        period: str = "daily",
        org_id: Optional[UUID] = None,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=days)

        if metric == "users":
            return await self._user_trends(start_date, period, org_id)
        elif metric == "sessions":
            return await self._session_trends(start_date, period, org_id)
        elif metric == "ai_usage":
            return await self._ai_usage_trends(start_date, period, org_id)
        elif metric == "revenue":
            return await self._revenue_trends(start_date, period, org_id)
        elif metric == "api_calls":
            return await self._api_call_trends(start_date, period, org_id)
        else:
            return []

    async def get_usage_by_model(
        self, org_id: Optional[UUID] = None, days: int = 30
    ) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=days)

        query = select(
            AIMessage.model,
            func.count(AIMessage.id).label("request_count"),
            func.sum(AIMessage.tokens).label("total_tokens"),
            func.sum(AIMessage.cost).label("total_cost"),
        ).where(
            AIMessage.created_at >= start_date,
            AIMessage.role == "assistant",
            AIMessage.model.isnot(None),
        )

        if org_id:
            query = query.join(
                AIConversation,
                AIConversation.id == AIMessage.conversation_id,
            ).where(AIConversation.organization_id == org_id)

        query = query.group_by(AIMessage.model).order_by(
            func.sum(AIMessage.cost).desc()
        )
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "model": row.model,
                "request_count": int(row.request_count or 0),
                "total_tokens": int(row.total_tokens or 0),
                "total_cost": round(float(row.total_cost or 0), 6),
            }
            for row in rows
        ]

    async def get_top_users(
        self,
        org_id: Optional[UUID] = None,
        metric: str = "ai_requests",
        limit: int = 10,
        days: int = 30,
    ) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=days)

        if metric == "ai_requests":
            query = select(
                AIConversation.user_id,
                func.count(AIMessage.id).label("count"),
                func.sum(AIMessage.tokens).label("total_tokens"),
                func.sum(AIMessage.cost).label("total_cost"),
            ).join(
                AIMessage,
                AIMessage.conversation_id == AIConversation.id,
            ).where(
                AIMessage.created_at >= start_date,
                AIMessage.role == "assistant",
                AIConversation.is_deleted == False,
            )

            if org_id:
                query = query.where(AIConversation.organization_id == org_id)

            query = query.group_by(AIConversation.user_id).order_by(
                func.count(AIMessage.id).desc()
            ).limit(limit)

            result = await self.db.execute(query)
            rows = result.all()

            return [
                {
                    "user_id": str(row.user_id),
                    "request_count": int(row.count),
                    "total_tokens": int(row.total_tokens or 0),
                    "total_cost": round(float(row.total_cost or 0), 6),
                }
                for row in rows
            ]

        elif metric == "api_calls":
            query = select(
                UsageRecord.metric,
                func.sum(UsageRecord.value).label("total"),
            ).where(
                UsageRecord.metric == "api_calls",
                UsageRecord.recorded_at >= start_date,
            )
            if org_id:
                query = query.where(UsageRecord.organization_id == org_id)
            query = query.group_by(UsageRecord.metric).limit(limit)

            result = await self.db.execute(query)
            rows = result.all()
            return [
                {"metric": row.metric, "total": float(row.total or 0)}
                for row in rows
            ]

        return []

    async def get_api_usage_stats(
        self, org_id: Optional[UUID] = None, days: int = 30
    ) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        start_date = now - timedelta(days=days)

        query = select(
            func.count(UsageRecord.id).label("total_requests"),
            func.sum(UsageRecord.value).label("total_value"),
        ).where(
            UsageRecord.recorded_at >= start_date,
        )

        if org_id:
            query = query.where(UsageRecord.organization_id == org_id)

        result = await self.db.execute(query)
        row = result.one()

        by_endpoint_query = select(
            UsageRecord.metric,
            func.count(UsageRecord.id).label("count"),
            func.sum(UsageRecord.value).label("total"),
        ).where(
            UsageRecord.recorded_at >= start_date,
        )

        if org_id:
            by_endpoint_query = by_endpoint_query.where(
                UsageRecord.organization_id == org_id
            )

        by_endpoint_query = by_endpoint_query.group_by(UsageRecord.metric).order_by(
            func.count(UsageRecord.id).desc()
        )
        endpoint_result = await self.db.execute(by_endpoint_query)
        endpoint_rows = endpoint_result.all()

        return {
            "total_requests": int(row.total_requests or 0),
            "total_value": float(row.total_value or 0),
            "by_endpoint": [
                {
                    "metric": r.metric,
                    "count": int(r.count),
                    "total": float(r.total or 0),
                }
                for r in endpoint_rows
            ],
        }

    async def _count_users(self, org_id: Optional[UUID] = None) -> int:
        query = select(func.count(User.id)).where(
            User.is_deleted == False, User.is_active == True
        )
        if org_id:
            query = query.where(User.organization_id == org_id)
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def _count_active_sessions(self, org_id: Optional[UUID] = None) -> int:
        now = datetime.now(timezone.utc)
        query = select(func.count(Session.id)).where(
            Session.is_revoked == False,
            Session.expires_at > now,
        )
        if org_id:
            query = query.join(User, User.id == Session.user_id).where(
                User.organization_id == org_id
            )
        result = await self.db.execute(query)
        return result.scalar() or 0

    async def _get_revenue(self, org_id: Optional[UUID] = None) -> float:
        query = select(func.count(Organization.id)).where(
            Organization.is_deleted == False,
            Organization.subscription_status == "active",
        )
        if org_id:
            query = query.where(Organization.id == org_id)
        result = await self.db.execute(query)
        count = result.scalar() or 0
        return count * 99.0

    async def _get_ai_usage(self, org_id: Optional[UUID] = None) -> dict[str, Any]:
        now = datetime.now(timezone.utc)
        start = now - timedelta(days=30)

        query = select(
            func.count(AIMessage.id).label("total_requests"),
            func.sum(AIMessage.tokens).label("total_tokens"),
            func.sum(AIMessage.cost).label("total_cost"),
        ).where(
            AIMessage.created_at >= start,
            AIMessage.role == "assistant",
        )

        if org_id:
            query = query.join(
                AIConversation, AIConversation.id == AIMessage.conversation_id
            ).where(AIConversation.organization_id == org_id)

        result = await self.db.execute(query)
        row = result.one()

        return {
            "total_requests": int(row.total_requests or 0),
            "total_tokens": int(row.total_tokens or 0),
            "total_cost": round(float(row.total_cost or 0), 6),
        }

    async def _user_trends(
        self, start_date: datetime, period: str, org_id: Optional[UUID] = None
    ) -> list[dict[str, Any]]:
        date_trunc = self._trunc_func(period, User.created_at)
        query = select(
            date_trunc.label("date"),
            func.count(User.id).label("count"),
        ).where(
            User.created_at >= start_date,
            User.is_deleted == False,
        )

        if org_id:
            query = query.where(User.organization_id == org_id)

        query = query.group_by(date_trunc).order_by(date_trunc)
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "date": row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date),
                "count": int(row.count),
            }
            for row in rows
        ]

    async def _session_trends(
        self, start_date: datetime, period: str, org_id: Optional[UUID] = None
    ) -> list[dict[str, Any]]:
        date_trunc = self._trunc_func(period, Session.created_at)
        query = select(
            date_trunc.label("date"),
            func.count(Session.id).label("count"),
        ).where(Session.created_at >= start_date)

        if org_id:
            query = query.join(User, User.id == Session.user_id).where(
                User.organization_id == org_id
            )

        query = query.group_by(date_trunc).order_by(date_trunc)
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "date": row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date),
                "count": int(row.count),
            }
            for row in rows
        ]

    async def _ai_usage_trends(
        self, start_date: datetime, period: str, org_id: Optional[UUID] = None
    ) -> list[dict[str, Any]]:
        date_trunc = self._trunc_func(period, AIMessage.created_at)
        query = select(
            date_trunc.label("date"),
            func.count(AIMessage.id).label("request_count"),
            func.sum(AIMessage.tokens).label("total_tokens"),
            func.sum(AIMessage.cost).label("total_cost"),
        ).where(
            AIMessage.created_at >= start_date,
            AIMessage.role == "assistant",
        )

        if org_id:
            query = query.join(
                AIConversation, AIConversation.id == AIMessage.conversation_id
            ).where(AIConversation.organization_id == org_id)

        query = query.group_by(date_trunc).order_by(date_trunc)
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "date": row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date),
                "request_count": int(row.request_count or 0),
                "total_tokens": int(row.total_tokens or 0),
                "total_cost": round(float(row.total_cost or 0), 6),
            }
            for row in rows
        ]

    async def _revenue_trends(
        self, start_date: datetime, period: str, org_id: Optional[UUID] = None
    ) -> list[dict[str, Any]]:
        from app.domain.models.sqlalchemy_models import Subscription

        date_trunc = self._trunc_func(period, Subscription.created_at)
        query = select(
            date_trunc.label("date"),
            func.count(Subscription.id).label("count"),
        ).where(
            Subscription.created_at >= start_date,
            Subscription.status == "active",
        )

        if org_id:
            query = query.where(Subscription.organization_id == org_id)

        query = query.group_by(date_trunc).order_by(date_trunc)
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "date": row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date),
                "count": int(row.count),
                "estimated_revenue": int(row.count) * 99,
            }
            for row in rows
        ]

    async def _api_call_trends(
        self, start_date: datetime, period: str, org_id: Optional[UUID] = None
    ) -> list[dict[str, Any]]:
        date_trunc = self._trunc_func(period, UsageRecord.recorded_at)
        query = select(
            date_trunc.label("date"),
            func.sum(UsageRecord.value).label("total"),
        ).where(
            UsageRecord.recorded_at >= start_date,
            UsageRecord.metric.in_(["api_calls", "ai_requests"]),
        )

        if org_id:
            query = query.where(UsageRecord.organization_id == org_id)

        query = query.group_by(date_trunc).order_by(date_trunc)
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {
                "date": row.date.isoformat() if hasattr(row.date, "isoformat") else str(row.date),
                "total": float(row.total or 0),
            }
            for row in rows
        ]

    def _trunc_func(self, period: str, column: Any):
        if period == "daily":
            return cast(column, Date)
        elif period == "weekly":
            return func.date_trunc("week", column)
        elif period == "monthly":
            return func.date_trunc("month", column)
        return cast(column, Date)
