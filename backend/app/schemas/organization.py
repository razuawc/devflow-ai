from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from uuid import UUID
from enum import Enum


class SubscriptionTier(str, Enum):
    FREE = "free"
    STARTER = "starter"
    PROFESSIONAL = "professional"
    ENTERPRISE = "enterprise"


class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"


class OrganizationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=255)
    domain: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class OrganizationUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    domain: Optional[str] = None
    logo_url: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    metadata: Optional[dict[str, Any]] = None


class OrganizationResponse(BaseModel):
    id: str
    name: str
    slug: str
    domain: Optional[str] = None
    logo_url: Optional[str] = None
    subscription_tier: str
    subscription_status: str
    stripe_customer_id: Optional[str] = None
    settings: Optional[dict[str, Any]] = None
    max_users: int
    metadata: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime
    user_count: int = 0

    model_config = {"from_attributes": True}


class OrganizationList(BaseModel):
    items: list[OrganizationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
