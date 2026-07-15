from pydantic import BaseModel, EmailStr, Field
from typing import Optional, Any
from datetime import datetime
from uuid import UUID


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=12)
    full_name: Optional[str] = None
    organization_id: Optional[UUID] = None
    role: str = "customer"
    is_active: bool = True
    preferences: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: Optional[str] = None
    is_active: Optional[bool] = None
    preferences: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: str
    organization_id: Optional[str] = None
    is_active: bool
    is_super_admin: bool
    mfa_enabled: bool
    email_verified: bool
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime
    preferences: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None

    model_config = {"from_attributes": True}

    @classmethod
    def from_orm_model(cls, user: Any) -> "UserResponse":
        return cls(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            avatar_url=user.avatar_url,
            role=user.role,
            organization_id=str(user.organization_id) if user.organization_id else None,
            is_active=user.is_active,
            is_super_admin=user.is_super_admin,
            mfa_enabled=user.mfa_enabled,
            email_verified=user.email_verified,
            last_login_at=user.last_login_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
            preferences=user.preferences,
            metadata=user.extra_metadata,
        )


class UserList(BaseModel):
    items: list[UserResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
