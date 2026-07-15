from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select, or_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import AuditAction, Permissions, ROLE_PERMISSIONS, SystemRoles
from app.domain.models.sqlalchemy_models import User, ApiKey, Session
from app.infrastructure.security import hash_password, validate_password_strength
from app.schemas.user import UserCreate, UserResponse, UserList, UserUpdate

logger = logging.getLogger(__name__)


class UserService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create_user(self, data: UserCreate, actor_id: UUID) -> UserResponse:
        existing = await self.db.execute(
            select(User).where(User.email == data.email, User.is_deleted == False)
        )
        if existing.scalars().first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )

        if data.password:
            valid, msg = validate_password_strength(data.password)
            if not valid:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=msg,
                )

        user = User(
            email=data.email,
            hashed_password=hash_password(data.password) if data.password else None,
            full_name=data.full_name,
            role=data.role,
            organization_id=data.organization_id,
            is_active=data.is_active,
            preferences=data.preferences or {},
            extra_metadata=data.metadata or {},
        )
        self.db.add(user)
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.USER_CREATED.value,
            actor_id=actor_id,
            user_id=user.id,
            org_id=user.organization_id,
            details={"email": user.email, "role": user.role},
        )
        logger.info("User created: id=%s email=%s by=%s", user.id, user.email, actor_id)
        return UserResponse.from_orm_model(user)

    async def get_user(self, user_id: UUID) -> UserResponse:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return UserResponse.from_orm_model(user)

    async def update_user(
        self, user_id: UUID, data: UserUpdate, actor_id: UUID
    ) -> UserResponse:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        update_data = data.model_dump(exclude_unset=True)
        changed_fields = []

        for field, value in update_data.items():
            if field == "email" and value and value != user.email:
                existing = await self.db.execute(
                    select(User).where(
                        User.email == value, User.id != user_id, User.is_deleted == False
                    )
                )
                if existing.scalars().first():
                    raise HTTPException(
                        status_code=status.HTTP_409_CONFLICT,
                        detail="Email already in use",
                    )
                setattr(user, field, value)
                changed_fields.append(field)
            elif field == "role" and value:
                if value not in [r.value for r in SystemRoles]:
                    raise HTTPException(
                        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                        detail=f"Invalid role: {value}",
                    )
                old_role = user.role
                user.role = value
                changed_fields.append(f"role:{old_role}->{value}")
            elif field not in ("password",) and value is not None:
                setattr(user, field, value)
                changed_fields.append(field)

        await self.db.flush()

        await self._log_audit(
            action=AuditAction.USER_UPDATED.value,
            actor_id=actor_id,
            user_id=user.id,
            org_id=user.organization_id,
            details={"changed_fields": changed_fields},
        )
        logger.info("User updated: id=%s fields=%s by=%s", user.id, changed_fields, actor_id)
        return UserResponse.from_orm_model(user)

    async def delete_user(self, user_id: UUID, actor_id: UUID) -> None:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user.is_deleted = True
        user.deleted_at = datetime.now(timezone.utc)
        user.is_active = False

        await self.db.execute(
            delete(Session).where(Session.user_id == user.id)
        )
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.USER_DELETED.value,
            actor_id=actor_id,
            user_id=user.id,
            org_id=user.organization_id,
        )
        logger.info("User deleted: id=%s by=%s", user.id, actor_id)

    async def list_users(
        self,
        page: int = 1,
        page_size: int = 20,
        org_id: Optional[UUID] = None,
        role: Optional[str] = None,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
        sort_by: str = "created_at",
        sort_order: str = "desc",
    ) -> UserList:
        query = select(User).where(User.is_deleted == False)

        if org_id:
            query = query.where(User.organization_id == org_id)
        if role:
            query = query.where(User.role == role)
        if is_active is not None:
            query = query.where(User.is_active == is_active)
        if search:
            pattern = f"%{search}%"
            query = query.where(
                or_(
                    User.email.ilike(pattern),
                    User.full_name.ilike(pattern),
                )
            )

        count_query = select(func.count()).select_from(query.subquery())
        total_result = await self.db.execute(count_query)
        total = total_result.scalar() or 0

        sort_col = getattr(User, sort_by, User.created_at)
        if sort_order == "asc":
            query = query.order_by(sort_col.asc())
        else:
            query = query.order_by(sort_col.desc())

        query = query.offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(query)
        users = result.scalars().all()

        total_pages = max(1, (total + page_size - 1) // page_size)
        return UserList(
            items=[UserResponse.from_orm_model(u) for u in users],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    async def change_password(
        self, user_id: UUID, current_password: str, new_password: str
    ) -> None:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        from app.infrastructure.security import verify_password

        if not verify_password(current_password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Current password is incorrect",
            )

        valid, msg = validate_password_strength(new_password)
        if not valid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=msg,
            )

        user.hashed_password = hash_password(new_password)
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.PASSWORD_CHANGE.value,
            user_id=user.id,
            org_id=user.organization_id,
        )
        logger.info("Password changed: user_id=%s", user.id)

    async def deactivate_user(self, user_id: UUID, actor_id: UUID) -> UserResponse:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        user.is_active = False
        await self.db.flush()

        await self.db.execute(
            delete(Session).where(Session.user_id == user.id)
        )

        logger.info("User deactivated: id=%s by=%s", user.id, actor_id)
        return UserResponse.from_orm_model(user)

    async def reactivate_user(self, user_id: UUID, actor_id: UUID) -> UserResponse:
        result = await self.db.execute(
            select(User).where(User.id == user_id, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        user.is_active = True
        user.login_attempts = 0
        user.locked_until = None
        await self.db.flush()

        logger.info("User reactivated: id=%s by=%s", user.id, actor_id)
        return UserResponse.from_orm_model(user)

    def check_permission(self, user_role: str, required_permission: str) -> bool:
        try:
            role_enum = SystemRoles(user_role)
        except ValueError:
            return False
        permissions = ROLE_PERMISSIONS.get(role_enum, [])
        return required_permission in permissions

    async def get_user_by_email(self, email: str) -> Optional[UserResponse]:
        result = await self.db.execute(
            select(User).where(User.email == email, User.is_deleted == False)
        )
        user = result.scalars().first()
        if not user:
            return None
        return UserResponse.from_orm_model(user)

    async def _log_audit(
        self,
        action: str,
        actor_id: Optional[UUID] = None,
        user_id: Optional[UUID] = None,
        org_id: Optional[UUID] = None,
        details: Optional[dict] = None,
    ) -> None:
        from app.domain.models.sqlalchemy_models import AuditLog

        log = AuditLog(
            organization_id=org_id,
            user_id=actor_id or user_id,
            action=action,
            resource_type="user",
            resource_id=str(user_id) if user_id else None,
            details=details or {},
            severity="info",
        )
        self.db.add(log)
        await self.db.flush()
