from __future__ import annotations

import re
import logging

from passlib.context import CryptContext

from app.core.config import settings

logger = logging.getLogger(__name__)

_pwd_ctx = CryptContext(
    schemes=["bcrypt"],
    bcrypt__rounds=12,
    deprecated="auto",
)


def hash_password(password: str) -> str:
    return _pwd_ctx.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_ctx.verify(plain, hashed)


def validate_password_strength(password: str) -> tuple[bool, str]:
    if len(password) < settings.PASSWORD_MIN_LENGTH:
        return False, f"Password must be at least {settings.PASSWORD_MIN_LENGTH} characters long"

    checks = {
        "uppercase": (r"[A-Z]", "at least one uppercase letter"),
        "lowercase": (r"[a-z]", "at least one lowercase letter"),
        "digit": (r"\d", "at least one digit"),
        "special": (r"[!@#$%^&*(),.?\":{}|<>~`_\-+=\[\]\\;'\/\]]", "at least one special character"),
    }

    missing = []
    for label, (pattern, desc) in checks.items():
        if not re.search(pattern, password):
            missing.append(desc)

    if missing:
        return False, f"Password must contain {', '.join(missing)}"

    common_patterns = [
        r"(.)\1{2,}",
        r"123",
        r"abc",
        r"qwerty",
        r"password",
        r"admin",
        r"login",
    ]
    for pat in common_patterns:
        if re.search(pat, password.lower()):
            return False, "Password contains a common pattern or sequence"

    return True, "Password meets strength requirements"
