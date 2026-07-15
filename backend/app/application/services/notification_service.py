from __future__ import annotations

import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Any, Optional
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None,
        cc: Optional[list[str]] = None,
        bcc: Optional[list[str]] = None,
    ) -> bool:
        if not settings.SMTP_HOST or not settings.SMTP_FROM_EMAIL:
            logger.warning(
                "SMTP not configured. Skipping email to %s with subject '%s'",
                to_email, subject,
            )
            return False

        msg = MIMEMultipart("alternative")
        msg["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        msg["To"] = to_email
        msg["Subject"] = subject

        if cc:
            msg["Cc"] = ", ".join(cc)
        if bcc:
            msg["Bcc"] = ", ".join(bcc)

        msg.attach(MIMEText(body, "plain"))
        if html_body:
            msg.attach(MIMEText(html_body, "html"))

        recipients = [to_email] + (cc or []) + (bcc or [])

        try:
            if settings.SMTP_USE_TLS:
                server = smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT)
                server.starttls()
            else:
                server = smtplib.SMTP_SSL(settings.SMTP_HOST, settings.SMTP_PORT)

            if settings.SMTP_USER and settings.SMTP_PASSWORD:
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)

            server.sendmail(settings.SMTP_FROM_EMAIL, recipients, msg.as_string())
            server.quit()

            logger.info("Email sent to %s: subject='%s'", to_email, subject)
            return True

        except smtplib.SMTPException as e:
            logger.error("Failed to send email to %s: %s", to_email, e)
            return False
        except Exception as e:
            logger.exception("Unexpected error sending email to %s", to_email)
            return False

    async def send_welcome_email(self, user_email: str, user_name: Optional[str] = None) -> bool:
        subject = f"Welcome to {settings.APP_NAME}!"
        body = (
            f"Hi {user_name or 'there'},\n\n"
            f"Welcome to {settings.APP_NAME}! We're excited to have you on board.\n\n"
            f"Get started by exploring the AI-powered features designed to boost your productivity.\n\n"
            f"Best regards,\nThe {settings.APP_NAME} Team"
        )
        html = (
            f"<h2>Welcome to {settings.APP_NAME}!</h2>"
            f"<p>Hi {user_name or 'there'},</p>"
            f"<p>We're excited to have you on board. Get started by exploring "
            f"the AI-powered features designed to boost your productivity.</p>"
            f"<p>Best regards,<br>The {settings.APP_NAME} Team</p>"
        )
        return await self.send_email(user_email, subject, body, html)

    async def send_password_reset_email(self, user_email: str, reset_token: str) -> bool:
        subject = f"{settings.APP_NAME} - Password Reset Request"
        reset_url = f"{settings.BASE_DIR}/reset-password?token={reset_token}"

        body = (
            f"Hi,\n\n"
            f"You recently requested a password reset for your {settings.APP_NAME} account.\n\n"
            f"Click the link below to reset your password:\n{reset_url}\n\n"
            f"This link expires in 1 hour.\n\n"
            f"If you didn't request this, please ignore this email.\n\n"
            f"Best regards,\nThe {settings.APP_NAME} Team"
        )
        html = (
            f"<p>You recently requested a password reset for your {settings.APP_NAME} account.</p>"
            f"<p><a href='{reset_url}' style='padding:12px 24px;background:#4F46E5;color:white;"
            f"text-decoration:none;border-radius:6px;display:inline-block;'>Reset Password</a></p>"
            f"<p>This link expires in 1 hour.</p>"
            f"<p>If you didn't request this, please ignore this email.</p>"
        )
        return await self.send_email(user_email, subject, body, html)

    async def send_email_verification(self, user_email: str, verification_token: str) -> bool:
        subject = f"{settings.APP_NAME} - Verify Your Email"
        verify_url = f"{settings.BASE_DIR}/verify-email?token={verification_token}"

        body = (
            f"Hi,\n\n"
            f"Thank you for creating a {settings.APP_NAME} account.\n\n"
            f"Please verify your email address by clicking the link below:\n{verify_url}\n\n"
            f"This link expires in 24 hours.\n\n"
            f"Best regards,\nThe {settings.APP_NAME} Team"
        )
        html = (
            f"<p>Thank you for creating a {settings.APP_NAME} account.</p>"
            f"<p><a href='{verify_url}' style='padding:12px 24px;background:#4F46E5;color:white;"
            f"text-decoration:none;border-radius:6px;display:inline-block;'>Verify Email</a></p>"
            f"<p>This link expires in 24 hours.</p>"
        )
        return await self.send_email(user_email, subject, body, html)

    async def send_invoice_email(
        self, user_email: str, amount: float, invoice_url: str
    ) -> bool:
        subject = f"{settings.APP_NAME} - Invoice Available"
        body = (
            f"Hi,\n\n"
            f"Your invoice for ${amount:.2f} is now available.\n\n"
            f"View your invoice here: {invoice_url}\n\n"
            f"Thank you for your business!\nThe {settings.APP_NAME} Team"
        )
        html = (
            f"<p>Your invoice for <strong>${amount:.2f}</strong> is now available.</p>"
            f"<p><a href='{invoice_url}'>View Invoice</a></p>"
            f"<p>Thank you for your business!</p>"
        )
        return await self.send_email(user_email, subject, body, html)

    async def send_team_invite(
        self, inviter_name: str, invitee_email: str, org_name: str, invite_token: str
    ) -> bool:
        subject = f"{inviter_name} invited you to join {org_name} on {settings.APP_NAME}"
        accept_url = f"{settings.BASE_DIR}/accept-invite?token={invite_token}"

        body = (
            f"Hi,\n\n"
            f"{inviter_name} has invited you to join {org_name} on {settings.APP_NAME}.\n\n"
            f"Click the link below to accept:\n{accept_url}\n\n"
            f"This invitation expires in 7 days.\n\n"
            f"Best regards,\nThe {settings.APP_NAME} Team"
        )
        html = (
            f"<p>{inviter_name} has invited you to join <strong>{org_name}</strong> "
            f"on {settings.APP_NAME}.</p>"
            f"<p><a href='{accept_url}' style='padding:12px 24px;background:#4F46E5;color:white;"
            f"text-decoration:none;border-radius:6px;display:inline-block;'>Accept Invitation</a></p>"
            f"<p>This invitation expires in 7 days.</p>"
        )
        return await self.send_email(invitee_email, subject, body, html)

    async def send_notification(
        self,
        user_id: UUID,
        title: str,
        message: str,
        notification_type: str = "info",
        reference_type: Optional[str] = None,
        reference_id: Optional[str] = None,
    ) -> dict[str, Any]:
        from app.domain.models.sqlalchemy_models import AuditLog

        log = AuditLog(
            user_id=user_id,
            action=f"notification.{notification_type}",
            resource_type=reference_type,
            resource_id=reference_id,
            details={
                "title": title,
                "message": message,
                "type": notification_type,
            },
            severity="info",
        )
        self.db.add(log)
        await self.db.flush()

        logger.info(
            "In-app notification created: user=%s type=%s title='%s'",
            user_id, notification_type, title,
        )

        return {
            "id": str(log.id),
            "user_id": str(user_id),
            "title": title,
            "message": message,
            "type": notification_type,
            "created_at": log.created_at.isoformat() if log.created_at else None,
        }

    async def get_notification_preferences(
        self, user_id: UUID
    ) -> dict[str, bool]:
        from app.domain.models.sqlalchemy_models import User

        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        prefs = user.preferences or {}
        return {
            "email_notifications": prefs.get("email_notifications", True),
            "in_app_notifications": prefs.get("in_app_notifications", True),
            "marketing_emails": prefs.get("marketing_emails", False),
            "product_updates": prefs.get("product_updates", True),
            "security_alerts": prefs.get("security_alerts", True),
            "billing_alerts": prefs.get("billing_alerts", True),
            "ai_usage_reports": prefs.get("ai_usage_reports", False),
        }

    async def update_notification_preferences(
        self, user_id: UUID, preferences: dict[str, bool]
    ) -> dict[str, bool]:
        from app.domain.models.sqlalchemy_models import User

        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        current = user.preferences or {}
        current.update(preferences)
        user.preferences = current
        await self.db.flush()

        logger.info("Notification preferences updated: user=%s", user_id)
        return await self.get_notification_preferences(user_id)
