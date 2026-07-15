from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from decimal import Decimal


class SubscriptionResponse(BaseModel):
    id: str
    organization_id: str
    tier: str
    status: str
    stripe_subscription_id: Optional[str] = None
    stripe_price_id: Optional[str] = None
    current_period_start: Optional[datetime] = None
    current_period_end: Optional[datetime] = None
    trial_end: Optional[datetime] = None
    canceled_at: Optional[datetime] = None
    metadata: Optional[dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SubscriptionUpdate(BaseModel):
    tier: str = Field(..., pattern=r"^(free|starter|professional|enterprise)$")


class CreateCheckoutSessionRequest(BaseModel):
    price_id: str
    success_url: str
    cancel_url: str
    trial_period_days: Optional[int] = None
    metadata: Optional[dict[str, Any]] = None


class CreateCheckoutSessionResponse(BaseModel):
    session_id: str
    session_url: str


class CreatePortalSessionRequest(BaseModel):
    return_url: str


class CreatePortalSessionResponse(BaseModel):
    portal_url: str


class InvoiceResponse(BaseModel):
    id: str
    subscription_id: Optional[str] = None
    amount_due: Decimal
    amount_paid: Decimal
    currency: str
    status: str
    invoice_pdf: Optional[str] = None
    created_at: datetime
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None

    model_config = {"from_attributes": True}


class InvoiceList(BaseModel):
    items: list[InvoiceResponse]
    total: int


class PlanResponse(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    price: Decimal
    currency: str
    interval: str
    features: list[str] = Field(default_factory=list)
    tier: str
    is_active: bool = True


class UsageSummary(BaseModel):
    period_start: datetime
    period_end: datetime
    ai_tokens_used: int = 0
    ai_requests: int = 0
    storage_bytes: int = 0
    api_calls: int = 0
    active_users: int = 0
    total_cost: Decimal = Decimal("0.00")
