from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth_deps import get_current_active_user, get_current_user, get_optional_current_user
from app.core.config import settings
from app.core.constants import AuditAction, SystemRoles
from app.domain.models.sqlalchemy_models import AuditLog, OAuthAccount, Organization, Session as SessionModel, User
from app.infrastructure.database.session import get_db
from app.infrastructure.security.jwt import create_access_token, create_refresh_token, decode_token
from app.infrastructure.security.password import hash_password, verify_password, validate_password_strength
from app.schemas.auth import (
    EmailVerificationRequest,
    LoginRequest,
    MFASetupResponse,
    MFAVerifyRequest,
    OAuthCallbackParams,
    PasswordResetConfirm,
    PasswordResetRequest,
    RefreshRequest,
    RegisterRequest,
    TokenResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])


def _build_token_response(user: User) -> TokenResponse:
    extra_claims = {
        "email": user.email,
        "role": user.role,
        "org_id": str(user.organization_id) if user.organization_id else None,
    }
    access_token = create_access_token(subject=str(user.id), extra_claims=extra_claims)
    refresh_token = create_refresh_token(subject=str(user.id))
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


async def _log_audit(
    db: AsyncSession,
    action: str,
    user_id: Optional[str] = None,
    org_id: Optional[str] = None,
    details: Optional[dict] = None,
    ip: Optional[str] = None,
    ua: Optional[str] = None,
    severity: str = "info",
):
    log_entry = AuditLog(
        organization_id=UUID(org_id) if org_id else None,
        user_id=UUID(user_id) if user_id else None,
        action=action,
        details=details or {},
        ip_address=ip,
        user_agent=ua,
        severity=severity,
    )
    db.add(log_entry)
    await db.flush()


def _extract_client_info(request: Request) -> tuple[Optional[str], Optional[str]]:
    ip = request.headers.get("X-Forwarded-For", request.client.host if request.client else None)
    ua = request.headers.get("User-Agent")
    return ip, ua


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip, ua = _extract_client_info(request)

    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()

    if not user or not user.hashed_password:
        await _log_audit(db, AuditAction.LOGIN_FAILED, details={"email": body.email}, ip=ip, ua=ua, severity="warning")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.locked_until and user.locked_until > datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=f"Account locked until {user.locked_until.isoformat()}",
        )

    if not verify_password(body.password, user.hashed_password):
        user.login_attempts += 1
        if user.login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
            user.locked_until = datetime.now(timezone.utc) + timedelta(minutes=settings.LOGIN_LOCKOUT_MINUTES)
        await db.flush()
        await _log_audit(db, AuditAction.LOGIN_FAILED, user_id=str(user.id), details={"attempts": user.login_attempts}, ip=ip, ua=ua, severity="warning")
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")

    if user.mfa_enabled:
        if not body.mfa_code:
            raise HTTPException(status_code=status.HTTP_428_PRECONDITION_REQUIRED, detail="MFA code required")
        import pyotp

        totp = pyotp.TOTP(user.mfa_secret)
        if not totp.verify(body.mfa_code):
            await _log_audit(db, AuditAction.LOGIN_FAILED, user_id=str(user.id), details={"reason": "mfa_failed"}, ip=ip, ua=ua, severity="warning")
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid MFA code")

    user.login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timezone.utc)
    user.last_login_ip = ip

    token_response = _build_token_response(user)

    session = SessionModel(
        user_id=user.id,
        refresh_token=token_response.refresh_token,
        ip_address=ip,
        user_agent=ua,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)

    await _log_audit(db, AuditAction.LOGIN_SUCCESS, user_id=str(user.id), org_id=str(user.organization_id) if user.organization_id else None, ip=ip, ua=ua)
    await db.commit()
    return token_response


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip, ua = _extract_client_info(request)

    is_valid, strength_msg = validate_password_strength(body.password)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=strength_msg)

    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered")

    org: Optional[Organization] = None
    if body.organization_name:
        import re

        slug = re.sub(r"[^a-z0-9-]", "", body.organization_name.lower().replace(" ", "-"))
        if not slug:
            slug = str(uuid4())[:8]
        existing_slug = await db.execute(select(Organization).where(Organization.slug == slug))
        if existing_slug.scalar_one_or_none():
            slug = f"{slug}-{uuid4().hex[:6]}"
        org = Organization(
            name=body.organization_name,
            slug=slug,
            subscription_tier="free",
            subscription_status="active",
            max_users=10,
        )
        db.add(org)
        await db.flush()

    user = User(
        email=body.email,
        hashed_password=hash_password(body.password),
        full_name=body.full_name,
        role=SystemRoles.ORG_ADMIN.value if org else SystemRoles.CUSTOMER.value,
        organization_id=org.id if org else None,
        is_super_admin=False,
        email_verified=not settings.EMAIL_VERIFICATION_REQUIRED,
    )
    db.add(user)
    await db.flush()

    token_response = _build_token_response(user)

    session = SessionModel(
        user_id=user.id,
        refresh_token=token_response.refresh_token,
        ip_address=ip,
        user_agent=ua,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(session)

    await _log_audit(db, AuditAction.USER_CREATED, user_id=str(user.id), org_id=str(user.organization_id) if user.organization_id else None, ip=ip, ua=ua)
    await db.commit()
    return token_response


@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest, request: Request, db: AsyncSession = Depends(get_db)):
    ip, ua = _extract_client_info(request)
    try:
        payload = decode_token(body.refresh_token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(e)) from e

    if payload.get("type") != "refresh":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type")

    result = await db.execute(
        select(SessionModel).where(
            SessionModel.refresh_token == body.refresh_token,
            SessionModel.is_revoked == False,
        )
    )
    session = result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session not found or revoked")

    user_id = payload.get("sub")
    user_result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = user_result.scalar_one_or_none()
    if not user or not user.is_active or user.is_deleted:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not active")

    session.is_revoked = True
    session.revoked_at = datetime.now(timezone.utc)

    token_response = _build_token_response(user)

    new_session = SessionModel(
        user_id=user.id,
        refresh_token=token_response.refresh_token,
        ip_address=ip,
        user_agent=ua,
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(new_session)

    await db.commit()
    return token_response


@router.post("/logout")
async def logout(request: Request, db: AsyncSession = Depends(get_db)):
    ip, ua = _extract_client_info(request)
    auth_header = request.headers.get("Authorization", "")
    if auth_header.startswith("Bearer "):
        token = auth_header[7:]
        try:
            payload = decode_token(token)
            user_id = payload.get("sub")
            if user_id:
                result = await db.execute(
                    select(SessionModel).where(
                        SessionModel.user_id == UUID(user_id),
                        SessionModel.is_revoked == False,
                    )
                )
                sessions = result.scalars().all()
                for s in sessions:
                    s.is_revoked = True
                    s.revoked_at = datetime.now(timezone.utc)
                await _log_audit(db, AuditAction.LOGOUT, user_id=user_id, ip=ip, ua=ua)
        except Exception:
            pass
    await db.commit()
    return {"message": "Logged out successfully"}


@router.post("/verify-email")
async def verify_email(body: EmailVerificationRequest, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token") from e

    if payload.get("purpose") != "email_verification":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token purpose")

    result = await db.execute(select(User).where(User.id == UUID(payload["sub"])))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.email_verified:
        return {"message": "Email already verified"}

    user.email_verified = True
    await db.commit()
    return {"message": "Email verified successfully"}


@router.post("/forgot-password")
async def forgot_password(body: PasswordResetRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar_one_or_none()
    if not user:
        return {"message": "If the email exists, a reset link has been sent"}

    reset_token = create_access_token(
        subject=str(user.id),
        extra_claims={"purpose": "password_reset"},
    )
    logger.info("Password reset token for %s: %s", body.email, reset_token)
    return {"message": "If the email exists, a reset link has been sent"}


@router.post("/reset-password")
async def reset_password(body: PasswordResetConfirm, db: AsyncSession = Depends(get_db)):
    try:
        payload = decode_token(body.token)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token") from e

    if payload.get("purpose") != "password_reset":
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid token purpose")

    is_valid, strength_msg = validate_password_strength(body.new_password)
    if not is_valid:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=strength_msg)

    result = await db.execute(select(User).where(User.id == UUID(payload["sub"])))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    user.hashed_password = hash_password(body.new_password)
    result = await db.execute(
        select(SessionModel).where(
            SessionModel.user_id == user.id,
            SessionModel.is_revoked == False,
        )
    )
    for s in result.scalars().all():
        s.is_revoked = True
        s.revoked_at = datetime.now(timezone.utc)

    await db.commit()
    return {"message": "Password reset successfully"}


@router.post("/mfa/setup", response_model=MFASetupResponse)
async def setup_mfa(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    import pyotp
    import qrcode
    import io
    import base64

    secret = pyotp.random_base32()
    totp = pyotp.TOTP(secret)
    provisioning_uri = totp.provisioning_uri(name=current_user.email, issuer_name=settings.APP_NAME)

    qr = qrcode.make(provisioning_uri)
    buf = io.BytesIO()
    qr.save(buf, format="PNG")
    qr_b64 = base64.b64encode(buf.getvalue()).decode()

    backup_codes = [uuid4().hex[:12] for _ in range(8)]

    current_user.mfa_secret = secret
    current_user.mfa_backup_codes = backup_codes
    await db.commit()

    return MFASetupResponse(secret=secret, qr_code=f"data:image/png;base64,{qr_b64}", backup_codes=backup_codes)


@router.post("/mfa/verify")
async def verify_mfa(
    body: MFAVerifyRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    import pyotp

    if not current_user.mfa_secret:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="MFA not set up")

    totp = pyotp.TOTP(current_user.mfa_secret)
    if totp.verify(body.code):
        current_user.mfa_enabled = True
        await db.commit()
        return {"message": "MFA enabled successfully", "verified": True}

    if current_user.mfa_backup_codes and body.code in current_user.mfa_backup_codes:
        current_user.mfa_backup_codes = [c for c in current_user.mfa_backup_codes if c != body.code]
        current_user.mfa_enabled = True
        await db.commit()
        return {"message": "MFA enabled with backup code", "verified": True}

    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid MFA code")


@router.post("/mfa/disable")
async def disable_mfa(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    current_user.mfa_enabled = False
    current_user.mfa_secret = None
    current_user.mfa_backup_codes = None
    await db.commit()
    return {"message": "MFA disabled successfully"}


@router.get("/oauth/google")
async def oauth_google(request: Request):
    if not settings.OAUTH_GOOGLE_CLIENT_ID:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Google OAuth not configured")
    from urllib.parse import urlencode

    base = str(request.base_url).rstrip("/")
    callback_url = f"{base}/api/v1/auth/oauth/google/callback"
    params = {
        "client_id": settings.OAUTH_GOOGLE_CLIENT_ID,
        "redirect_uri": callback_url,
        "response_type": "code",
        "scope": "openid email profile",
        "access_type": "offline",
        "prompt": "consent",
    }
    url = f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"
    return {"authorization_url": url}


@router.get("/oauth/microsoft")
async def oauth_microsoft(request: Request):
    if not settings.OAUTH_MICROSOFT_CLIENT_ID:
        raise HTTPException(status_code=status.HTTP_501_NOT_IMPLEMENTED, detail="Microsoft OAuth not configured")
    from urllib.parse import urlencode

    base = str(request.base_url).rstrip("/")
    callback_url = f"{base}/api/v1/auth/oauth/microsoft/callback"
    params = {
        "client_id": settings.OAUTH_MICROSOFT_CLIENT_ID,
        "redirect_uri": callback_url,
        "response_type": "code",
        "scope": "User.Read openid email profile",
    }
    tenant = settings.OAUTH_MICROSOFT_TENANT
    url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/authorize?{urlencode(params)}"
    return {"authorization_url": url}
