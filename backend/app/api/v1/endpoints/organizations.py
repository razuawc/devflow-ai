from __future__ import annotations

import logging
from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth_deps import RoleChecker, get_current_active_user, get_current_super_admin
from app.core.constants import Permissions
from app.domain.models.sqlalchemy_models import Organization, User
from app.infrastructure.database.session import get_db
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationList,
    OrganizationResponse,
    OrganizationUpdate,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=OrganizationList)
async def list_organizations(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: str = Query(None),
    sort_by: str = Query("created_at"),
    sort_order: str = Query("desc", pattern=r"^(asc|desc)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.ORG_READ.value)),
):
    query = select(Organization).where(Organization.is_deleted == False)
    count_query = select(func.count(Organization.id)).where(Organization.is_deleted == False)

    if search:
        pattern = f"%{search}%"
        query = query.where(Organization.name.ilike(pattern) | Organization.slug.ilike(pattern))
        count_query = count_query.where(Organization.name.ilike(pattern) | Organization.slug.ilike(pattern))

    if not current_user.is_super_admin:
        query = query.where(Organization.id == current_user.organization_id)
        count_query = count_query.where(Organization.id == current_user.organization_id)

    sort_col = getattr(Organization, sort_by, Organization.created_at)
    if sort_order == "desc":
        sort_col = sort_col.desc()
    else:
        sort_col = sort_col.asc()
    query = query.order_by(sort_col)

    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0

    offset = (page - 1) * page_size
    query = query.offset(offset).limit(page_size)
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
        user_count = user_count_result.scalar() or 0
        resp = OrganizationResponse.model_validate(org)
        resp.user_count = user_count
        items.append(resp)

    return OrganizationList(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size if total > 0 else 1,
    )


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.ORG_READ.value)),
):
    result = await db.execute(
        select(Organization).where(Organization.id == UUID(org_id), Organization.is_deleted == False)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    if not current_user.is_super_admin and org.id != current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    user_count_result = await db.execute(
        select(func.count(User.id)).where(
            User.organization_id == org.id,
            User.is_deleted == False,
        )
    )
    resp = OrganizationResponse.model_validate(org)
    resp.user_count = user_count_result.scalar() or 0
    return resp


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: str,
    body: OrganizationUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.ORG_UPDATE.value)),
):
    result = await db.execute(
        select(Organization).where(Organization.id == UUID(org_id), Organization.is_deleted == False)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    if not current_user.is_super_admin and org.id != current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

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


@router.delete("/{org_id}")
async def delete_organization(
    org_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(RoleChecker(Permissions.ORG_DELETE.value)),
):
    result = await db.execute(
        select(Organization).where(Organization.id == UUID(org_id), Organization.is_deleted == False)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    org.is_deleted = True
    org.deleted_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": "Organization deleted successfully"}
