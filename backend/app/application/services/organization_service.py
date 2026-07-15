from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    AuditAction,
    ROLE_PERMISSIONS,
    SubscriptionStatus,
    SubscriptionTier,
    SystemRoles,
)
from app.domain.models.sqlalchemy_models import (
    Organization,
    Subscription,
    User,
    UsageRecord,
)
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationList,
    OrganizationResponse,
    OrganizationUpdate,
)

logger = logging.getLogger(__name__)

_TIER_LIMITS: dict[str, dict[str, int]] = {
    SubscriptionTier.FREE.value: {"max_users": 10, "max_storage_mb": 500, "max_api_calls_per_day": 1000},
    SubscriptionTier.STARTER.value: {"max_users": 25, "max_storage_mb": 5000, "max_api_calls_per_day": 10000},
    SubscriptionTier.PROFESSIONAL.value: {"max_users": 100, "max_storage_mb": 50000, "max_api_calls_per_day": 100000},
    SubscriptionTier.ENTERPRISE.value: {"max_users": 9999, "max_storage_mb": 500000, "max_api_calls_per_day": 10000000},
}


class OrganizationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_organization(
        self, data: OrganizationCreate, owner_id: UUID
    ) -> OrganizationResponse:
        existing = await self.db.execute(
            select(Organization).where(Organization.slug == data.slug)
        )
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An organization with this slug already exists",
            )

        org = Organization(
            name=data.name,
            slug=data.slug,
            domain=data.domain,
            logo_url=data.logo_url,
            subscription_tier=SubscriptionTier.FREE.value,
            subscription_status=SubscriptionStatus.ACTIVE.value,
            max_users=_TIER_LIMITS[SubscriptionTier.FREE.value]["max_users"],
            settings=data.settings or {},
            extra_metadata=data.metadata or {},
        )
        self.db.add(org)
        await self.db.flush()

        sub = Subscription(
            organization_id=org.id,
            tier=SubscriptionTier.FREE.value,
            status=SubscriptionStatus.ACTIVE.value,
        )
        self.db.add(sub)

        user_result = await self.db.execute(
            select(User).where(User.id == owner_id)
        )
        user = user_result.scalars().first()
        if user:
            user.organization_id = org.id
            user.role = SystemRoles.ORG_ADMIN.value
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.ORG_CREATED.value,
            user_id=owner_id,
            org_id=org.id,
            details={"name": org.name, "slug": org.slug},
        )
        logger.info("Organization created: id=%s slug=%s by=%s", org.id, org.slug, owner_id)
        return OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            domain=org.domain,
            logo_url=org.logo_url,
            subscription_tier=org.subscription_tier,
            subscription_status=org.subscription_status,
            stripe_customer_id=org.stripe_customer_id,
            settings=org.settings,
            max_users=org.max_users,
            metadata=org.extra_metadata,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=1,
        )

    async def get_organization(self, org_id: UUID) -> OrganizationResponse:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )
        user_count = await self._get_user_count(org_id)
        return OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            domain=org.domain,
            logo_url=org.logo_url,
            subscription_tier=org.subscription_tier,
            subscription_status=org.subscription_status,
            stripe_customer_id=org.stripe_customer_id,
            settings=org.settings,
            max_users=org.max_users,
            metadata=org.extra_metadata,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=user_count,
        )

    async def update_organization(
        self, org_id: UUID, data: OrganizationUpdate, actor_id: UUID
    ) -> OrganizationResponse:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        changed = []
        for field, value in update_data.items():
            if field == "slug" and value and value != org.slug:
                slug_exists = await self.db.execute(
                    select(Organization).where(
                        Organization.slug == value, Organization.id != org_id
                    )
                )
                if slug_exists.scalars().first():
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Slug already in use",
                    )
            setattr(org, field, value)
            changed.append(field)

        await self.db.flush()

        await self._log_audit(
            action=AuditAction.ORG_UPDATED.value,
            user_id=actor_id,
            org_id=org.id,
            details={"changed_fields": changed},
        )
        logger.info("Organization updated: id=%s fields=%s", org.id, changed)

        user_count = await self._get_user_count(org_id)
        return OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            domain=org.domain,
            logo_url=org.logo_url,
            subscription_tier=org.subscription_tier,
            subscription_status=org.subscription_status,
            stripe_customer_id=org.stripe_customer_id,
            settings=org.settings,
            max_users=org.max_users,
            metadata=org.extra_metadata,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=user_count,
        )

    async def delete_organization(self, org_id: UUID, actor_id: UUID) -> None:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        org.is_deleted = True
        org.deleted_at = datetime.now(timezone.utc)

        user_result = await self.db.execute(
            select(User).where(
                User.organization_id == org_id, User.is_deleted == False
            )
        )
        users = user_result.scalars().all()
        for u in users:
            u.is_active = False
            u.is_deleted = True
            u.deleted_at = datetime.now(timezone.utc)
        await self.db.flush()

        logger.info("Organization deleted: id=%s by=%s", org_id, actor_id)

    async def list_organizations(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> OrganizationList:
        query = select(Organization).where(Organization.is_deleted == False)

        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    Organization.name.ilike(pattern),
                    Organization.slug.ilike(pattern),
                )
            )

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        sort_col = getattr(Organization, sort_by, Organization.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        orgs = result.scalars().all()

        items = []
        for org in orgs:
            user_count = await self._get_user_count(org.id)
            items.append(OrganizationResponse(
                id=str(org.id),
                name=org.name,
                slug=org.slug,
                domain=org.domain,
                logo_url=org.logo_url,
                subscription_tier=org.subscription_tier,
                subscription_status=org.subscription_status,
                stripe_customer_id=org.stripe_customer_id,
                settings=org.settings,
                max_users=org.max_users,
                metadata=org.extra_metadata,
                created_at=org.created_at,
                updated_at=org.updated_at,
                user_count=user_count,
            ))

        total_pages = max(1, (total + page_size - 1) // page_size)
        return OrganizationList(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def add_member(self, org_id: UUID, user_id: UUID, role: str) -> OrganizationResponse:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        user_count = await self._get_user_count(org_id)
        if user_count >= org.max_users:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Organization has reached its maximum user limit ({org.max_users})",
            )

        user_result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = user_result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        if role not in [r.value for r in SystemRoles]:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid role: {role}",
            )

        user.organization_id = org_id
        user.role = role
        await self.db.flush()

        updated_count = await self._get_user_count(org_id)
        logger.info("Member added to organization: org=%s user=%s role=%s", org_id, user_id, role)

        return OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            domain=org.domain,
            logo_url=org.logo_url,
            subscription_tier=org.subscription_tier,
            subscription_status=org.subscription_status,
            stripe_customer_id=org.stripe_customer_id,
            settings=org.settings,
            max_users=org.max_users,
            metadata=org.extra_metadata,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=updated_count,
        )

    async def remove_member(self, org_id: UUID, user_id: UUID) -> None:
        user_result = await self.db.execute(
            select(User).where(
                User.id == user_id,
                User.organization_id == org_id,
                User.is_deleted == False,
            )
        )
        user = user_result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found in organization",
            )

        user.organization_id = None
        user.role = SystemRoles.CUSTOMER.value
        await self.db.flush()

        logger.info("Member removed from organization: org=%s user=%s", org_id, user_id)

    async def get_members(
        self, org_id: UUID, page: int = 1, page_size: int = 20
    ) -> list[dict[str, Any]]:
        result = await self.db.execute(
            select(User).where(
                User.organization_id == org_id,
                User.is_deleted == False,
            )
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        users = result.scalars().all()
        return [
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role,
                "is_active": u.is_active,
                "created_at": u.created_at,
            }
            for u in users
        ]

    async def update_org_settings(
        self, org_id: UUID, settings_data: dict[str, Any], actor_id: UUID
    ) -> OrganizationResponse:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        current = org.settings or {}
        current.update(settings_data)
        org.settings = current
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.SETTINGS_CHANGED.value,
            user_id=actor_id,
            org_id=org.id,
            details={"updated_keys": list(settings_data.keys())},
        )

        user_count = await self._get_user_count(org_id)
        return OrganizationResponse(
            id=str(org.id),
            name=org.name,
            slug=org.slug,
            domain=org.domain,
            logo_url=org.logo_url,
            subscription_tier=org.subscription_tier,
            subscription_status=org.subscription_status,
            stripe_customer_id=org.stripe_customer_id,
            settings=org.settings,
            max_users=org.max_users,
            metadata=org.extra_metadata,
            created_at=org.created_at,
            updated_at=org.updated_at,
            user_count=user_count,
        )

    async def get_subscription_limits(self, org_id: UUID) -> dict[str, int]:
        result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )
        return _TIER_LIMITS.get(org.subscription_tier, _TIER_LIMITS[SubscriptionTier.FREE.value])

    async def check_subscription_limit(
        self, org_id: UUID, metric: str
    ) -> bool:
        limits = await self.get_subscription_limits(org_id)
        if metric == "max_users":
            current = await self._get_user_count(org_id)
            return current < limits.get("max_users", 10)

        if metric == "max_storage_mb":
            result = await self.db.execute(
                select(func.coalesce(func.sum(UsageRecord.value), 0)).where(
                    UsageRecord.organization_id == org_id,
                    UsageRecord.metric == "storage_bytes",
                )
            )
            current_bytes = result.scalar() or 0
            current_mb = current_bytes / (1024 * 1024)
            return current_mb < limits.get("max_storage_mb", 500)

        return True

    async def _get_user_count(self, org_id: UUID) -> int:
        result = await self.db.execute(
            select(func.count(User.id)).where(
                User.organization_id == org_id,
                User.is_deleted == False,
            )
        )
        return result.scalar() or 0

    async def _log_audit(
        self,
        action: str,
        user_id: Optional[UUID] = None,
        org_id: Optional[UUID] = None,
        details: Optional[dict] = None,
    ) -> None:
        from app.domain.models.sqlalchemy_models import AuditLog

        log = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            resource_type="organization",
            resource_id=str(org_id) if org_id else None,
            details=details or {},
            severity="info",
        )
        self.db.add(log)
        await self.db.flush()
