from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps.auth_deps import RoleChecker, get_current_active_user, get_current_super_admin
from app.core.constants import AuditAction, Permissions
from app.domain.models.sqlalchemy_models import AuditLog, Organization, Subscription, User
from app.infrastructure.database.session import get_db
from app.schemas.billing import (
    CreateCheckoutSessionRequest,
    CreateCheckoutSessionResponse,
    CreatePortalSessionRequest,
    CreatePortalSessionResponse,
    InvoiceList,
    InvoiceResponse,
    SubscriptionResponse,
    SubscriptionUpdate,
    UsageSummary,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/billing", tags=["billing"])


@router.get("/subscription", response_model=SubscriptionResponse)
async def get_subscription(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No organization found")

    result = await db.execute(
        select(Subscription).where(Subscription.organization_id == current_user.organization_id)
    )
    subscription = result.scalar_one_or_none()
    if not subscription:
        result = await db.execute(
            select(Organization).where(Organization.id == current_user.organization_id)
        )
        org = result.scalar_one_or_none()
        if not org:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
        subscription = Subscription(
            organization_id=org.id,
            tier=org.subscription_tier or "free",
            status=org.subscription_status or "active",
        )
        db.add(subscription)
        await db.commit()
        await db.refresh(subscription)

    return SubscriptionResponse.model_validate(subscription)


@router.post("/create-checkout", response_model=CreateCheckoutSessionResponse)
async def create_checkout_session(
    body: CreateCheckoutSessionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No organization found")

    if not body.success_url or not body.cancel_url:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="success_url and cancel_url are required")

    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    import stripe
    from app.core.config import settings

    try:
        checkout_params = {
            "success_url": body.success_url,
            "cancel_url": body.cancel_url,
            "line_items": [{"price": body.price_id, "quantity": 1}],
            "mode": "subscription",
            "metadata": {
                "organization_id": str(org.id),
                **(body.metadata or {}),
            },
        }

        if org.stripe_customer_id:
            checkout_params["customer"] = org.stripe_customer_id
        else:
            checkout_params["customer_email"] = current_user.email

        if body.trial_period_days:
            checkout_params["subscription_data"] = {"trial_period_days": body.trial_period_days}

        session = stripe.checkout.Session.create(**checkout_params)

        if not org.stripe_customer_id:
            org.stripe_customer_id = session.customer

        await db.commit()

        return CreateCheckoutSessionResponse(
            session_id=session.id,
            session_url=session.url or "",
        )
    except Exception as e:
        logger.exception("Failed to create checkout session")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e


@router.post("/create-portal", response_model=CreatePortalSessionResponse)
async def create_portal_session(
    body: CreatePortalSessionRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No organization found")

    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one_or_none()
    if not org or not org.stripe_customer_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No Stripe customer found")

    import stripe

    try:
        session = stripe.billing_portal.Session.create(
            customer=org.stripe_customer_id,
            return_url=body.return_url,
        )
        return CreatePortalSessionResponse(portal_url=session.url or "")
    except Exception as e:
        logger.exception("Failed to create portal session")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e)) from e


@router.get("/invoices", response_model=InvoiceList)
async def list_invoices(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No organization found")

    result = await db.execute(
        select(Organization).where(Organization.id == current_user.organization_id)
    )
    org = result.scalar_one_or_none()
    if not org or not org.stripe_customer_id:
        return InvoiceList(items=[], total=0)

    import stripe

    try:
        invoices = stripe.Invoice.list(customer=org.stripe_customer_id, limit=50)
        items = []
        for inv in invoices.auto_paging_iter():
            items.append(
                InvoiceResponse(
                    id=inv.id,
                    subscription_id=inv.subscription,
                    amount_due=Decimal(str(inv.amount_due)) / 100,
                    amount_paid=Decimal(str(inv.amount_paid)) / 100,
                    currency=inv.currency.upper(),
                    status=inv.status or "unknown",
                    invoice_pdf=inv.invoice_pdf,
                    created_at=datetime.fromtimestamp(inv.created, tz=timezone.utc),
                    period_start=datetime.fromtimestamp(inv.period_start, tz=timezone.utc) if inv.period_start else None,
                    period_end=datetime.fromtimestamp(inv.period_end, tz=timezone.utc) if inv.period_end else None,
                )
            )
        return InvoiceList(items=items, total=len(items))
    except Exception as e:
        logger.exception("Failed to list invoices")
        return InvoiceList(items=[], total=0)


@router.get("/usage", response_model=UsageSummary)
async def get_usage(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    if not current_user.organization_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No organization found")

    from app.domain.models.sqlalchemy_models import UsageRecord
    from sqlalchemy import func as sa_func

    now = datetime.now(timezone.utc)
    period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    if now.month == 12:
        period_end = period_start.replace(year=now.year + 1, month=1)
    else:
        period_end = period_start.replace(month=now.month + 1)

    token_result = await db.execute(
        select(sa_func.coalesce(sa_func.sum(UsageRecord.value), 0)).where(
            UsageRecord.organization_id == current_user.organization_id,
            UsageRecord.recorded_at >= period_start,
            UsageRecord.metric.like("ai.%.tokens"),
        )
    )
    cost_result = await db.execute(
        select(sa_func.coalesce(sa_func.sum(UsageRecord.value), 0.0)).where(
            UsageRecord.organization_id == current_user.organization_id,
            UsageRecord.recorded_at >= period_start,
            UsageRecord.metric.like("ai.%.cost"),
        )
    )
    request_result = await db.execute(
        select(sa_func.count(UsageRecord.id)).where(
            UsageRecord.organization_id == current_user.organization_id,
            UsageRecord.recorded_at >= period_start,
            UsageRecord.metric.like("ai.%.tokens"),
        )
    )

    user_count = await db.execute(
        select(sa_func.count(User.id)).where(
            User.organization_id == current_user.organization_id,
            User.is_deleted == False,
            User.is_active == True,
        )
    )

    return UsageSummary(
        period_start=period_start,
        period_end=period_end,
        ai_tokens_used=int(token_result.scalar() or 0),
        ai_requests=int(request_result.scalar() or 0),
        active_users=int(user_count.scalar() or 0),
        total_cost=Decimal(str(cost_result.scalar() or 0.0)),
    )


@router.post("/webhook")
async def stripe_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    import stripe
    from app.core.config import settings

    payload = await request.body()
    sig_header = request.headers.get("Stripe-Signature")

    if not sig_header:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing Stripe-Signature header")

    webhook_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", None)
    if webhook_secret:
        try:
            event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
        except stripe.error.SignatureVerificationError as e:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature") from e
    else:
        data = json.loads(payload)
        event = type("Event", (), {"type": data.get("type"), "data": type("Data", (), {"object": data.get("data", {}).get("object", {})})})()

    event_type = event.type

    if event_type.startswith("customer.subscription."):
        sub_data = event.data.object
        org_result = await db.execute(
            select(Organization).where(Organization.stripe_customer_id == sub_data.customer)
        )
        org = org_result.scalar_one_or_none()
        if org:
            subscription_result = await db.execute(
                select(Subscription).where(Subscription.organization_id == org.id)
            )
            subscription = subscription_result.scalar_one_or_none()
            if not subscription:
                subscription = Subscription(organization_id=org.id)
                db.add(subscription)

            subscription.status = sub_data.status
            subscription.stripe_subscription_id = sub_data.id
            subscription.stripe_price_id = sub_data.items.data[0].price.id if sub_data.items.data else None


            from datetime import datetime

            if hasattr(sub_data, "current_period_start") and sub_data.current_period_start:
                subscription.current_period_start = datetime.fromtimestamp(sub_data.current_period_start, tz=timezone.utc)
            if hasattr(sub_data, "current_period_end") and sub_data.current_period_end:
                subscription.current_period_end = datetime.fromtimestamp(sub_data.current_period_end, tz=timezone.utc)
            if hasattr(sub_data, "trial_end") and sub_data.trial_end:
                subscription.trial_end = datetime.fromtimestamp(sub_data.trial_end, tz=timezone.utc)
            if hasattr(sub_data, "canceled_at") and sub_data.canceled_at:
                subscription.canceled_at = datetime.fromtimestamp(sub_data.canceled_at, tz=timezone.utc)

            org.subscription_status = sub_data.status

            log = AuditLog(
                organization_id=org.id,
                action=AuditAction.SUBSCRIPTION_CHANGED,
                details={
                    "event": event_type,
                    "status": sub_data.status,
                    "subscription_id": sub_data.id,
                },
                severity="info",
            )
            db.add(log)
            await db.commit()

    elif event_type == "invoice.paid":
        inv_data = event.data.object
        org_result = await db.execute(
            select(Organization).where(Organization.stripe_customer_id == inv_data.customer)
        )
        org = org_result.scalar_one_or_none()
        if org:
            log = AuditLog(
                organization_id=org.id,
                action=AuditAction.BILLING_UPDATED,
                details={"event": event_type, "invoice_id": inv_data.id, "amount": inv_data.amount_paid},
                severity="info",
            )
            db.add(log)
            await db.commit()

    return {"received": True, "event": event_type}


import json
