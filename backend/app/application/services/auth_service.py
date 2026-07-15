from __future__ import annotations

import base64
import io
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
from uuid import UUID, uuid4

import pyotp
import qrcode
from fastapi import HTTPException, status
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.constants import AuditAction, SystemRoles
from app.domain.models.sqlalchemy_models import (
    OAuthAccount,
    Organization,
    Session,
    User,
)
from app.infrastructure.cache.redis import redis_manager
from app.infrastructure.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    validate_password_strength,
    verify_password,
)
from app.schemas.auth import (
    LoginRequest,
    MFASetupResponse,
    RegisterRequest,
    TokenResponse,
)
from app.schemas.user import UserResponse

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def register(self, request: RegisterRequest) -> UserResponse:
        existing = await self.db.execute(
            select(User).where(
                or_(User.email == request.email, User.is_deleted == False)
            )
        )
        user = existing.scalars().first()
        if user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this email already exists",
            )

        valid, msg = validate_password_strength(request.password)
        if not valid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=msg,
            )

        org: Optional[Organization] = None
        if request.organization_name:
            slug = request.organization_name.lower().replace(" ", "-")
            org = Organization(
                name=request.organization_name,
                slug=slug,
                subscription_tier="free",
                subscription_status="active",
                max_users=10,
                settings={},
                metadata={},
            )
            self.db.add(org)
            await self.db.flush()

        new_user = User(
            email=request.email,
            hashed_password=hash_password(request.password),
            full_name=request.full_name,
            role=SystemRoles.CUSTOMER.value,
            organization_id=org.id if org else None,
            is_active=True,
            is_super_admin=False,
            mfa_enabled=False,
            email_verified=False,
            login_attempts=0,
            preferences={},
            metadata={},
        )
        self.db.add(new_user)
        await self.db.flush()

        if settings.EMAIL_VERIFICATION_REQUIRED:
            await self._send_verification_email(new_user)

        logger.info("User registered: id=%s email=%s", new_user.id, new_user.email)
        return UserResponse.from_orm_model(new_user)

    async def login(
        self, request: LoginRequest, ip: str, user_agent: str
    ) -> TokenResponse:
        result = await self.db.execute(
            select(User).where(
                User.email == request.email, User.is_deleted == False
            )
        )
        user = result.scalars().first()

        if not user or not user.hashed_password:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )

        if user.locked_until and user.locked_until > datetime.now(timezone.utc):
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail=f"Account locked until {user.locked_until.isoformat()}. "
                f"Try again later.",
            )

        if not verify_password(request.password, user.hashed_password):
            user.login_attempts += 1
            if user.login_attempts >= settings.MAX_LOGIN_ATTEMPTS:
                user.locked_until = datetime.now(timezone.utc) + timedelta(
                    minutes=settings.LOGIN_LOCKOUT_MINUTES
                )
                logger.warning(
                    "Account locked due to too many failed login attempts: id=%s",
                    user.id,
                )
            await self.db.flush()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )

        if user.mfa_enabled:
            if not request.mfa_code:
                raise HTTPException(
                    status_code=status.HTTP_428_PRECONDITION_REQUIRED,
                    detail="MFA code is required",
                )
            totp = pyotp.TOTP(user.mfa_secret)
            if not totp.verify(request.mfa_code):
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid MFA code",
                )

        user.login_attempts = 0
        user.locked_until = None
        user.last_login_at = datetime.now(timezone.utc)
        user.last_login_ip = ip
        await self.db.flush()

        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={
                "role": user.role,
                "org_id": str(user.organization_id) if user.organization_id else None,
                "email": user.email,
            },
        )
        refresh_token = create_refresh_token(subject=str(user.id))
        expires_in = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

        session = Session(
            user_id=user.id,
            refresh_token=refresh_token,
            ip_address=ip,
            user_agent=user_agent,
            expires_at=datetime.now(timezone.utc) + timedelta(
                days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
            ),
        )
        self.db.add(session)
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.LOGIN_SUCCESS.value,
            user_id=user.id,
            org_id=user.organization_id,
            ip=ip,
            user_agent=user_agent,
            details={"email": user.email},
        )

        logger.info("User logged in: id=%s email=%s", user.id, user.email)
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=expires_in,
        )

    async def refresh(self, refresh_token: str) -> TokenResponse:
        try:
            payload = decode_token(refresh_token)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired refresh token",
            )

        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token is not a refresh token",
            )

        result = await self.db.execute(
            select(Session).where(
                Session.refresh_token == refresh_token,
                Session.is_revoked == False,
            )
        )
        session = result.scalars().first()
        if not session:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Session not found or already revoked",
            )

        if session.expires_at < datetime.now(timezone.utc):
            session.is_revoked = True
            session.revoked_at = datetime.now(timezone.utc)
            await self.db.flush()
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Refresh token expired",
            )

        user_id = payload["sub"]
        result = await self.db.execute(
            select(User).where(
                User.id == user_id, User.is_deleted == False, User.is_active == True
            )
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive",
            )

        new_access = create_access_token(
            subject=str(user.id),
            extra_claims={
                "role": user.role,
                "org_id": str(user.organization_id) if user.organization_id else None,
                "email": user.email,
            },
        )
        new_refresh = create_refresh_token(subject=str(user.id))
        expires_in = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

        session.refresh_token = new_refresh
        session.expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
        )
        await self.db.flush()

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            token_type="bearer",
            expires_in=expires_in,
        )

    async def logout(self, refresh_token: str) -> None:
        result = await self.db.execute(
            select(Session).where(Session.refresh_token == refresh_token)
        )
        session = result.scalars().first()
        if session:
            session.is_revoked = True
            session.revoked_at = datetime.now(timezone.utc)
            await self.db.flush()

            await self._log_audit(
                action=AuditAction.LOGOUT.value,
                user_id=session.user_id,
                ip=session.ip_address,
                user_agent=session.user_agent,
            )
            logger.info("User logged out: id=%s", session.user_id)

    async def verify_email(self, token: str) -> None:
        cache_key = f"email_verify:{token}"
        user_id_str = await redis_manager.get(cache_key)
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired verification token",
            )

        result = await self.db.execute(
            select(User).where(User.id == UUID(user_id_str))
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user.email_verified = True
        await self.db.flush()
        await redis_manager.delete(cache_key)

        logger.info("Email verified: user_id=%s", user.id)

    async def forgot_password(self, email: str) -> None:
        result = await self.db.execute(
            select(User).where(
                User.email == email, User.is_deleted == False
            )
        )
        user = result.scalars().first()
        if not user:
            return

        token = secrets.token_urlsafe(32)
        cache_key = f"password_reset:{token}"
        await redis_manager.set(cache_key, str(user.id), ttl=3600)

        logger.info(
            "Password reset requested: user_id=%s email=%s token_prefix=%s",
            user.id, user.email, token[:8],
        )

    async def reset_password(self, token: str, new_password: str) -> None:
        cache_key = f"password_reset:{token}"
        user_id_str = await redis_manager.get(cache_key)
        if not user_id_str:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired reset token",
            )

        valid, msg = validate_password_strength(new_password)
        if not valid:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=msg,
            )

        result = await self.db.execute(
            select(User).where(User.id == UUID(user_id_str))
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user.hashed_password = hash_password(new_password)
        await self.db.flush()
        await redis_manager.delete(cache_key)

        await self.db.execute(
            select(Session).where(
                Session.user_id == user.id, Session.is_revoked == False
            )
        )
        sessions = (await self.db.execute(
            select(Session).where(
                Session.user_id == user.id, Session.is_revoked == False
            )
        )).scalars().all()
        for s in sessions:
            s.is_revoked = True
            s.revoked_at = datetime.now(timezone.utc)
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.PASSWORD_RESET.value,
            user_id=user.id,
            org_id=user.organization_id,
        )
        logger.info("Password reset completed: user_id=%s", user.id)

    async def setup_mfa(self, user_id: UUID) -> MFASetupResponse:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=user.email,
            issuer_name=settings.APP_NAME,
        )

        qr = qrcode.make(provisioning_uri)
        buf = io.BytesIO()
        qr.save(buf, format="PNG")
        qr_b64 = base64.b64encode(buf.getvalue()).decode()

        backup_codes = [
            secrets.token_hex(4) for _ in range(8)
        ]

        user.mfa_secret = secret
        user.mfa_backup_codes = backup_codes
        user.mfa_enabled = True
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.MFA_ENABLE.value,
            user_id=user.id,
            org_id=user.organization_id,
        )
        logger.info("MFA enabled: user_id=%s", user.id)

        return MFASetupResponse(
            secret=secret,
            qr_code=f"data:image/png;base64,{qr_b64}",
            backup_codes=backup_codes,
        )

    async def verify_mfa(self, user_id: UUID, code: str) -> bool:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalars().first()
        if not user or not user.mfa_secret:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="MFA not configured",
            )

        totp = pyotp.TOTP(user.mfa_secret)
        if totp.verify(code):
            return True

        if user.mfa_backup_codes and code in user.mfa_backup_codes:
            codes = [c for c in user.mfa_backup_codes if c != code]
            user.mfa_backup_codes = codes
            await self.db.flush()
            return True

        return False

    async def disable_mfa(self, user_id: UUID) -> None:
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalars().first()
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )

        user.mfa_enabled = False
        user.mfa_secret = None
        user.mfa_backup_codes = None
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.MFA_DISABLE.value,
            user_id=user.id,
            org_id=user.organization_id,
        )
        logger.info("MFA disabled: user_id=%s", user.id)

    async def oauth_login(
        self,
        provider: str,
        code: str,
        state: Optional[str],
        ip: str,
        user_agent: str,
    ) -> TokenResponse:
        import httpx

        provider = provider.lower()
        if provider == "google":
            token_url = "https://oauth2.googleapis.com/token"
            userinfo_url = "https://www.googleapis.com/oauth2/v2/userinfo"
            client_id = settings.OAUTH_GOOGLE_CLIENT_ID
            client_secret = settings.OAUTH_GOOGLE_CLIENT_SECRET
        elif provider == "microsoft":
            tenant = settings.OAUTH_MICROSOFT_TENANT
            token_url = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"
            userinfo_url = "https://graph.microsoft.com/v1.0/me"
            client_id = settings.OAUTH_MICROSOFT_CLIENT_ID
            client_secret = settings.OAUTH_MICROSOFT_CLIENT_SECRET
        else:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported OAuth provider: {provider}",
            )

        if not client_id or not client_secret:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail=f"OAuth provider {provider} is not configured",
            )

        async with httpx.AsyncClient() as client:
            token_resp = await client.post(
                token_url,
                data={
                    "code": code,
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "redirect_uri": str(
                        settings.BASE_DIR  # will use explicit redirect in practice
                    ),
                    "grant_type": "authorization_code",
                },
                headers={"Accept": "application/json"},
            )
            if token_resp.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Failed to exchange OAuth code for token",
                )
            tokens = token_resp.json()
            access_token = tokens.get("access_token")

            userinfo_resp = await client.get(
                userinfo_url,
                headers={
                    "Authorization": f"Bearer {access_token}",
                },
            )
            if userinfo_resp.status_code != 200:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Failed to fetch user info from provider",
                )
            userinfo = userinfo_resp.json()

        provider_user_id = str(userinfo.get("id", ""))
        email = userinfo.get("email", "")

        if not email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email not provided by OAuth provider",
            )

        result = await self.db.execute(
            select(OAuthAccount).where(
                OAuthAccount.provider == provider,
                OAuthAccount.provider_user_id == provider_user_id,
            )
        )
        oauth_account = result.scalars().first()

        if oauth_account:
            user_result = await self.db.execute(
                select(User).where(User.id == oauth_account.user_id)
            )
            user = user_result.scalars().first()
        else:
            user_result = await self.db.execute(
                select(User).where(User.email == email)
            )
            user = user_result.scalars().first()

            if not user:
                user = User(
                    email=email,
                    full_name=userinfo.get("name"),
                    avatar_url=userinfo.get("picture"),
                    role=SystemRoles.CUSTOMER.value,
                    is_active=True,
                    email_verified=True,
                    login_attempts=0,
                    preferences={},
                    metadata={},
                )
                self.db.add(user)
                await self.db.flush()

            oauth_account = OAuthAccount(
                user_id=user.id,
                provider=provider,
                provider_user_id=provider_user_id,
                access_token=tokens.get("access_token"),
                refresh_token=tokens.get("refresh_token"),
                expires_at=(
                    datetime.now(timezone.utc) + timedelta(seconds=tokens.get("expires_in", 3600))
                    if tokens.get("expires_in")
                    else None
                ),
            )
            self.db.add(oauth_account)
            await self.db.flush()

        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account is deactivated",
            )

        user.last_login_at = datetime.now(timezone.utc)
        user.last_login_ip = ip
        await self.db.flush()

        jwt_access = create_access_token(
            subject=str(user.id),
            extra_claims={
                "role": user.role,
                "org_id": str(user.organization_id) if user.organization_id else None,
                "email": user.email,
            },
        )
        jwt_refresh = create_refresh_token(subject=str(user.id))
        expires_in = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60

        session = Session(
            user_id=user.id,
            refresh_token=jwt_refresh,
            ip_address=ip,
            user_agent=user_agent,
            expires_at=datetime.now(timezone.utc) + timedelta(
                days=settings.JWT_REFRESH_TOKEN_EXPIRE_DAYS
            ),
        )
        self.db.add(session)
        await self.db.flush()

        await self._log_audit(
            action=AuditAction.LOGIN_SUCCESS.value,
            user_id=user.id,
            org_id=user.organization_id,
            ip=ip,
            user_agent=user_agent,
            details={"provider": provider, "email": user.email},
        )

        return TokenResponse(
            access_token=jwt_access,
            refresh_token=jwt_refresh,
            token_type="bearer",
            expires_in=expires_in,
        )

    async def _send_verification_email(self, user: User) -> None:
        token = secrets.token_urlsafe(48)
        cache_key = f"email_verify:{token}"
        await redis_manager.set(cache_key, str(user.id), ttl=86400)
        logger.info(
            "Verification email queued: user_id=%s email=%s token_prefix=%s",
            user.id, user.email, token[:8],
        )

    async def _log_audit(
        self,
        action: str,
        user_id: Optional[UUID] = None,
        org_id: Optional[UUID] = None,
        ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[dict] = None,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        severity: str = "info",
    ) -> None:
        from app.domain.models.sqlalchemy_models import AuditLog

        log_entry = AuditLog(
            organization_id=org_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details or {},
            ip_address=ip,
            user_agent=user_agent,
            severity=severity,
        )
        self.db.add(log_entry)
        await self.db.flush()
