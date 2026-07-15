from __future__ import annotations

import logging
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

import stripe
from fastapi import HTTPException, Request, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import AuditAction, SubscriptionStatus, SubscriptionTier
from app.domain.models.sqlalchemy_models import (
    AuditLog,
    Organization,
    Subscription,
    UsageRecord,
)
from app.schemas.billing import (
    CreateCheckoutSessionRequest,
    CreateCheckoutSessionResponse,
    CreatePortalSessionResponse,
    InvoiceList,
    InvoiceResponse,
    SubscriptionResponse,
    UsageSummary,
)

logger = logging.getLogger(__name__)


class BillingService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        stripe.api_key = settings.STRIPE_SECRET_KEY if hasattr(settings, "STRIPE_SECRET_KEY") else ""

    async def get_subscription(self, org_id: UUID) -> SubscriptionResponse:
        result = await self.db.execute(
            select(Subscription).where(Subscription.organization_id == org_id)
        )
        sub = result.scalars().first()
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription not found for this organization",
            )
        return SubscriptionResponse(
            id=str(sub.id),
            organization_id=str(sub.organization_id),
            tier=sub.tier,
            status=sub.status,
            stripe_subscription_id=sub.stripe_subscription_id,
            stripe_price_id=sub.stripe_price_id,
            current_period_start=sub.current_period_start,
            current_period_end=sub.current_period_end,
            trial_end=sub.trial_end,
            canceled_at=sub.canceled_at,
            metadata=sub.extra_metadata,
            created_at=sub.created_at,
            updated_at=sub.updated_at,
        )

    async def create_checkout_session(
        self, org_id: UUID, request_data: CreateCheckoutSessionRequest
    ) -> CreateCheckoutSessionResponse:
        org_result = await self.db.execute(
            select(Organization).where(
                Organization.id == org_id, Organization.is_deleted == False
            )
        )
        org = org_result.scalars().first()
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found",
            )

        if not org.stripe_customer_id:
            customer = stripe.Customer.create(
                email=None,
                metadata={"org_id": str(org_id), "org_name": org.name},
            )
            org.stripe_customer_id = customer.id
            await self.db.flush()

        session_params: dict[str, Any] = {
            "customer": org.stripe_customer_id,
            "mode": "subscription",
            "line_items": [{"price": request_data.price_id, "quantity": 1}],
            "success_url": request_data.success_url,
            "cancel_url": request_data.cancel_url,
            "metadata": {
                "org_id": str(org_id),
                **(request_data.metadata or {}),
            },
            "payment_method_collection": "if_required",
        }

        if request_data.trial_period_days:
            session_params["subscription_data"] = {
                "trial_period_days": request_data.trial_period_days
            }

        session = stripe.checkout.Session.create(**session_params)

        logger.info(
            "Checkout session created: org=%s session=%s price=%s",
            org_id, session.id, request_data.price_id,
        )

        return CreateCheckoutSessionResponse(
            session_id=session.id,
            session_url=session.url or "",
        )

    async def create_portal_session(
        self, org_id: UUID, return_url: str
    ) -> CreatePortalSessionResponse:
        org_result = await self.db.execute(
            select(Organization).where(Organization.id == org_id)
        )
        org = org_result.scalars().first()
        if not org or not org.stripe_customer_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No Stripe customer found for this organization",
            )

        session = stripe.billing_portal.Session.create(
            customer=org.stripe_customer_id,
            return_url=return_url,
        )

        return CreatePortalSessionResponse(portal_url=session.url or "")

    async def handle_stripe_webhook(
        self, payload: bytes, sig_header: str
    ) -> dict[str, Any]:
        endpoint_secret = getattr(settings, "STRIPE_WEBHOOK_SECRET", None)
        if endpoint_secret:
            try:
                event = stripe.Webhook.construct_event(
                    payload, sig_header, endpoint_secret
                )
            except stripe.error.SignatureVerificationError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid webhook signature",
                )
        else:
            event = stripe.Event.construct_from(
                json.loads(payload), stripe.api_key
            )

        handler_name = f"_handle_{event.type.replace('.', '_')}"
        handler = getattr(self, handler_name, None)
        if handler:
            await handler(event.data.object)
            logger.info("Stripe webhook handled: type=%s", event.type)
        else:
            logger.info("Stripe webhook unhandled: type=%s", event.type)

        return {"received": True, "type": event.type}

    async def _handle_checkout_session_completed(self, session: Any) -> None:
        org_id = session.metadata.get("org_id") if session.metadata else None
        if not org_id:
            logger.warning("Checkout session missing org_id in metadata: %s", session.id)
            return

        org_uuid = UUID(org_id)
        result = await self.db.execute(
            select(Subscription).where(Subscription.organization_id == org_uuid)
        )
        sub = result.scalars().first()

        tier = self._price_id_to_tier(
            session.get("mode") == "subscription"
            and session.get("line_items")
            and session["line_items"]["data"][0]["price"]["id"]
        )

        if sub:
            sub.stripe_subscription_id = session.get("subscription")
            sub.stripe_price_id = (
                session.get("line_items", {}).get("data", [{}])[0].get("price", {}).get("id")
                if session.get("line_items")
                else None
            )
            sub.status = SubscriptionStatus.ACTIVE.value
            if tier:
                sub.tier = tier
        else:
            sub = Subscription(
                organization_id=org_uuid,
                tier=tier or SubscriptionTier.STARTER.value,
                status=SubscriptionStatus.ACTIVE.value,
                stripe_subscription_id=session.get("subscription"),
                stripe_price_id=(
                    session.get("line_items", {}).get("data", [{}])[0].get("price", {}).get("id")
                    if session.get("line_items")
                    else None
                ),
            )
            self.db.add(sub)

        org_result = await self.db.execute(
            select(Organization).where(Organization.id == org_uuid)
        )
        org = org_result.scalars().first()
        if org:
            org.subscription_tier = sub.tier
            org.subscription_status = SubscriptionStatus.ACTIVE.value

        await self.db.flush()
        logger.info("Checkout completed: org=%s tier=%s", org_id, sub.tier)

    async def _handle_invoice_paid(self, invoice: Any) -> None:
        sub_id = invoice.get("subscription")
        if not sub_id:
            return

        result = await self.db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == sub_id
            )
        )
        sub = result.scalars().first()
        if not sub:
            return

        if invoice.get("status") == "paid":
            sub.status = SubscriptionStatus.ACTIVE.value
            if invoice.get("period_start"):
                sub.current_period_start = datetime.fromtimestamp(
                    invoice["period_start"], tz=timezone.utc
                )
            if invoice.get("period_end"):
                sub.current_period_end = datetime.fromtimestamp(
                    invoice["period_end"], tz=timezone.utc
                )

            org_result = await self.db.execute(
                select(Organization).where(
                    Organization.id == sub.organization_id
                )
            )
            org = org_result.scalars().first()
            if org:
                org.subscription_status = SubscriptionStatus.ACTIVE.value

            await self.db.flush()

            await self._log_audit(
                action=AuditAction.BILLING_UPDATED.value,
                org_id=sub.organization_id,
                details={
                    "event": "invoice.paid",
                    "subscription_id": sub_id,
                    "amount": invoice.get("amount_paid"),
                },
            )
            logger.info("Invoice paid: sub=%s org=%s", sub_id, sub.organization_id)

    async def _handle_invoice_payment_failed(self, invoice: Any) -> None:
        sub_id = invoice.get("subscription")
        if not sub_id:
            return

        result = await self.db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == sub_id
            )
        )
        sub = result.scalars().first()
        if sub:
            sub.status = SubscriptionStatus.PAST_DUE.value
            org_result = await self.db.execute(
                select(Organization).where(
                    Organization.id == sub.organization_id
                )
            )
            org = org_result.scalars().first()
            if org:
                org.subscription_status = SubscriptionStatus.PAST_DUE.value
            await self.db.flush()

            logger.warning(
                "Invoice payment failed: sub=%s org=%s", sub_id, sub.organization_id
            )

    async def _handle_customer_subscription_deleted(self, subscription: Any) -> None:
        sub_id = subscription.get("id")
        if not sub_id:
            return

        result = await self.db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == sub_id
            )
        )
        sub = result.scalars().first()
        if sub:
            sub.status = SubscriptionStatus.CANCELED.value
            sub.canceled_at = datetime.now(timezone.utc)
            org_result = await self.db.execute(
                select(Organization).where(
                    Organization.id == sub.organization_id
                )
            )
            org = org_result.scalars().first()
            if org:
                org.subscription_status = SubscriptionStatus.CANCELED.value
                org.subscription_tier = SubscriptionTier.FREE.value
            sub.tier = SubscriptionTier.FREE.value
            await self.db.flush()

            await self._log_audit(
                action=AuditAction.SUBSCRIPTION_CHANGED.value,
                org_id=sub.organization_id,
                details={"event": "subscription.deleted", "previous_sub_id": sub_id},
            )
            logger.info("Subscription canceled: sub=%s org=%s", sub_id, sub.organization_id)

    async def get_invoices(
        self, org_id: UUID, page: int = 1, page_size: int = 20
    ) -> InvoiceList:
        result = await self.db.execute(
            select(Subscription).where(Subscription.organization_id == org_id)
        )
        sub = result.scalars().first()
        if not sub or not sub.stripe_subscription_id:
            return InvoiceList(items=[], total=0)

        try:
            invoice_list = stripe.Invoice.list(
                subscription=sub.stripe_subscription_id,
                limit=page_size,
                offset=(page - 1) * page_size,
            )
        except stripe.error.StripeError:
            return InvoiceList(items=[], total=0)

        items = []
        for inv in invoice_list.data:
            items.append(InvoiceResponse(
                id=inv.id,
                subscription_id=inv.subscription,
                amount_due=Decimal(str(inv.amount_due)) / 100,
                amount_paid=Decimal(str(inv.amount_paid)) / 100,
                currency=inv.currency.upper(),
                status=inv.status,
                invoice_pdf=inv.invoice_pdf,
                created_at=datetime.fromtimestamp(inv.created, tz=timezone.utc),
                period_start=(
                    datetime.fromtimestamp(inv.period_start, tz=timezone.utc)
                    if inv.period_start else None
                ),
                period_end=(
                    datetime.fromtimestamp(inv.period_end, tz=timezone.utc)
                    if inv.period_end else None
                ),
            ))

        return InvoiceList(items=items, total=len(items))

    async def get_usage_summary(
        self, org_id: UUID, start_date: datetime, end_date: datetime
    ) -> UsageSummary:
        result = await self.db.execute(
            select(
                func.coalesce(
                    func.sum(UsageRecord.value).filter(
                        UsageRecord.metric == "ai_tokens"
                    ), 0
                ),
                func.coalesce(
                    func.sum(UsageRecord.value).filter(
                        UsageRecord.metric == "ai_requests"
                    ), 0
                ),
                func.coalesce(
                    func.sum(UsageRecord.value).filter(
                        UsageRecord.metric == "storage_bytes"
                    ), 0
                ),
                func.count(func.distinct(UsageRecord.id)).filter(
                    UsageRecord.metric == "api_calls"
                ),
            ).where(
                UsageRecord.organization_id == org_id,
                UsageRecord.recorded_at >= start_date,
                UsageRecord.recorded_at <= end_date,
            )
        )
        row = result.one()
        ai_tokens = int(row[0] or 0)
        ai_requests = int(row[1] or 0)
        storage_bytes = int(row[2] or 0)

        token_cost = ai_tokens * 0.000003
        storage_cost = (storage_bytes / (1024 * 1024 * 1024)) * 0.023
        total_cost = Decimal(str(round(token_cost + storage_cost, 6)))

        return UsageSummary(
            period_start=start_date,
            period_end=end_date,
            ai_tokens_used=ai_tokens,
            ai_requests=ai_requests,
            storage_bytes=storage_bytes,
            api_calls=ai_requests,
            active_users=0,
            total_cost=total_cost,
        )

    async def track_usage(
        self, org_id: UUID, metric: str, value: float
    ) -> None:
        record = UsageRecord(
            organization_id=org_id,
            metric=metric,
            value=value,
        )
        self.db.add(record)
        await self.db.flush()

    def _price_id_to_tier(self, price_id: Optional[str]) -> Optional[str]:
        if not price_id:
            return None
        tier_map = getattr(settings, "STRIPE_PRICE_TIER_MAP", {})
        return tier_map.get(price_id)

    async def _log_audit(
        self,
        action: str,
        user_id: Optional[UUID] = None,
        org_id: Optional[UUID] = None,
        details: Optional[dict] = None,
    ) -> None:
        log = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            resource_type="billing",
            details=details or {},
            severity="info",
        )
        self.db.add(log)
        await self.db.flush()


import json
