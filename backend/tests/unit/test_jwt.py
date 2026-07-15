from datetime import datetime, timedelta, timezone
from time import sleep
from unittest.mock import ANY

import jwt as pyjwt
import pytest

from app.core.config import settings
from app.infrastructure.security.jwt import (
    TOKEN_TYPE_ACCESS,
    TOKEN_TYPE_REFRESH,
    create_access_token,
    create_refresh_token,
    decode_token,
)


class TestCreateAccessToken:
    def test_returns_string(self):
        token = create_access_token(subject="user-123")
        assert isinstance(token, str)
        assert len(token.split(".")) == 3

    def test_contains_correct_subject(self):
        token = create_access_token(subject="user-456")
        payload = decode_token(token)
        assert payload["sub"] == "user-456"

    def test_has_access_token_type(self):
        token = create_access_token(subject="user-789")
        payload = decode_token(token)
        assert payload["type"] == TOKEN_TYPE_ACCESS

    def test_has_required_claims(self):
        token = create_access_token(subject="user-abc")
        payload = decode_token(token)
        assert payload["iss"] == settings.JWT_ISSUER
        assert payload["aud"] == settings.JWT_AUDIENCE
        assert "jti" in payload
        assert "iat" in payload
        assert "exp" in payload

    def test_includes_extra_claims(self):
        token = create_access_token(
            subject="user-xyz",
            extra_claims={"role": "admin", "org_id": "org-1"},
        )
        payload = decode_token(token)
        assert payload["role"] == "admin"
        assert payload["org_id"] == "org-1"

    def test_generates_unique_jti(self):
        token1 = create_access_token(subject="user-1")
        token2 = create_access_token(subject="user-1")
        payload1 = decode_token(token1)
        payload2 = decode_token(token2)
        assert payload1["jti"] != payload2["jti"]


class TestCreateRefreshToken:
    def test_returns_string(self):
        token = create_refresh_token(subject="user-123")
        assert isinstance(token, str)
        assert len(token.split(".")) == 3

    def test_has_refresh_token_type(self):
        token = create_refresh_token(subject="user-456")
        payload = decode_token(token)
        assert payload["type"] == TOKEN_TYPE_REFRESH

    def test_longer_expiry_than_access(self):
        access = create_access_token(subject="user-1")
        refresh = create_refresh_token(subject="user-1")
        access_payload = decode_token(access)
        refresh_payload = decode_token(refresh)
        access_exp = access_payload["exp"] - access_payload["iat"]
        refresh_exp = refresh_payload["exp"] - refresh_payload["iat"]
        assert refresh_exp > access_exp


class TestDecodeToken:
    def test_decode_valid_token(self):
        token = create_access_token(subject="user-123")
        payload = decode_token(token)
        assert payload["sub"] == "user-123"

    def test_reject_expired_token(self):
        original = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 0
        token = create_access_token(subject="user-expired")
        sleep(1)
        settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = original
        with pytest.raises(ValueError, match="Token validation failed"):
            decode_token(token)

    def test_allow_expired_with_verify_exp_false(self):
        original = settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES
        settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = 0
        token = create_access_token(subject="user-expired")
        sleep(1)
        settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES = original
        payload = decode_token(token, verify_exp=False)
        assert payload["sub"] == "user-expired"

    def test_reject_tampered_token(self):
        token = create_access_token(subject="user-123")
        parts = token.split(".")
        tampered = f"{parts[0]}.{parts[1]}.invalidsignature"
        with pytest.raises(ValueError, match="Token validation failed"):
            decode_token(tampered)

    def test_reject_garbage_string(self):
        with pytest.raises(ValueError, match="Token validation failed"):
            decode_token("this.is.not.a.jwt")

    def test_reject_empty_string(self):
        with pytest.raises(ValueError, match="Token validation failed"):
            decode_token("")

    def test_reject_wrong_issuer(self):
        token = pyjwt.encode(
            {
                "sub": "user-1",
                "iss": "wrong-issuer",
                "aud": settings.JWT_AUDIENCE,
                "exp": datetime.now(timezone.utc) + timedelta(hours=1),
            },
            settings.SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        with pytest.raises(ValueError, match="Token validation failed"):
            decode_token(token)
