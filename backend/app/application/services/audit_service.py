from __future__ import annotations

import csv
import io
import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.models.sqlalchemy_models import AuditLog
from app.schemas.audit import AuditLogFilter, AuditLogList, AuditLogResponse

logger = logging.getLogger(__name__)


class AuditService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def log_action(
        self,
        action: str,
        user_id: Optional[UUID] = None,
        org_id: Optional[UUID] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        severity: str = "info",
    ) -> None:
        log = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip_address,
            user_agent=user_agent,
            severity=severity,
        )
        self.db.add(log)
        await self.db.flush()

        if severity in ("critical", "error"):
            logger.warning(
                "Audit: action=%s severity=%s user=%s org=%s details=%s",
                action, severity, user_id, org_id, details,
            )

    async def query_logs(
        self,
        filter_params: AuditLogFilter,
        page: int = 1,
        page_size: int = 50,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> AuditLogList:
        query = select(AuditLog)

        if filter_params.action:
            query = query.where(AuditLog.action == filter_params.action)
        if filter_params.resource_type:
            query = query.where(
                AuditLog.resource_type == filter_params.resource_type
            )
        if filter_params.user_id:
            query = query.where(AuditLog.user_id == UUID(filter_params.user_id))
        if filter_params.organization_id:
            query = query.where(
                AuditLog.organization_id == UUID(filter_params.organization_id)
            )
        if filter_params.severity:
            query = query.where(AuditLog.severity == filter_params.severity)
        if filter_params.start_date:
            query = query.where(AuditLog.created_at >= filter_params.start_date)
        if filter_params.end_date:
            query = query.where(AuditLog.created_at <= filter_params.end_date)

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        sort_col = getattr(AuditLog, sort_by, AuditLog.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        logs = result.scalars().all()

        total_pages = max(1, (total + page_size - 1) // page_size)
        return AuditLogList(
            items=[
                AuditLogResponse(
                    id=str(log.id),
                    organization_id=str(log.organization_id) if log.organization_id else None,
                    user_id=str(log.user_id) if log.user_id else None,
                    action=log.action,
                    resource_type=log.resource_type,
                    resource_id=log.resource_id,
                    details=log.details,
                    ip_address=log.ip_address,
                    user_agent=log.user_agent,
                    severity=log.severity,
                    created_at=log.created_at,
                )
                for log in logs
            ],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def export_logs(
        self,
        filter_params: AuditLogFilter,
        format: str = "csv",
    ) -> bytes:
        query = select(AuditLog).order_by(AuditLog.created_at.desc())

        if filter_params.action:
            query = query.where(AuditLog.action == filter_params.action)
        if filter_params.resource_type:
            query = query.where(
                AuditLog.resource_type == filter_params.resource_type
            )
        if filter_params.user_id:
            query = query.where(AuditLog.user_id == UUID(filter_params.user_id))
        if filter_params.organization_id:
            query = query.where(
                AuditLog.organization_id == UUID(filter_params.organization_id)
            )
        if filter_params.severity:
            query = query.where(AuditLog.severity == filter_params.severity)
        if filter_params.start_date:
            query = query.where(AuditLog.created_at >= filter_params.start_date)
        if filter_params.end_date:
            query = query.where(AuditLog.created_at <= filter_params.end_date)

        result = await self.db.execute(query)
        logs = result.scalars().all()

        if format == "csv":
            output = io.StringIO()
            writer = csv.writer(output)
            writer.writerow([
                "ID", "Organization ID", "User ID", "Action",
                "Resource Type", "Resource ID", "Details",
                "IP Address", "User Agent", "Severity", "Created At",
            ])
            for log in logs:
                writer.writerow([
                    str(log.id),
                    str(log.organization_id) if log.organization_id else "",
                    str(log.user_id) if log.user_id else "",
                    log.action,
                    log.resource_type or "",
                    log.resource_id or "",
                    str(log.details or {}),
                    log.ip_address or "",
                    log.user_agent or "",
                    log.severity,
                    log.created_at.isoformat() if log.created_at else "",
                ])
            return output.getvalue().encode("utf-8-sig")

        if format == "json":
            import json

            items = []
            for log in logs:
                items.append({
                    "id": str(log.id),
                    "organization_id": str(log.organization_id) if log.organization_id else None,
                    "user_id": str(log.user_id) if log.user_id else None,
                    "action": log.action,
                    "resource_type": log.resource_type,
                    "resource_id": log.resource_id,
                    "details": log.details,
                    "ip_address": log.ip_address,
                    "user_agent": log.user_agent,
                    "severity": log.severity,
                    "created_at": log.created_at.isoformat() if log.created_at else None,
                })
            return json.dumps(items, indent=2, default=str).encode("utf-8")

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported export format: {format}",
        )

    async def get_action_summary(
        self,
        org_id: Optional[UUID] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> list[dict[str, Any]]:
        query = select(
            AuditLog.action,
            func.count(AuditLog.id).label("count"),
        )

        if org_id:
            query = query.where(AuditLog.organization_id == org_id)
        if start_date:
            query = query.where(AuditLog.created_at >= start_date)
        if end_date:
            query = query.where(AuditLog.created_at <= end_date)

        query = query.group_by(AuditLog.action).order_by(func.count(AuditLog.id).desc())
        result = await self.db.execute(query)
        rows = result.all()

        return [
            {"action": row.action, "count": row.count}
            for row in rows
        ]
