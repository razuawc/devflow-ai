import pytest

from app.infrastructure.security.password import (
    hash_password,
    verify_password,
    validate_password_strength,
)


class TestHashPassword:
    def test_hash_returns_string(self):
        hashed = hash_password("SecurePass123!@#")
        assert isinstance(hashed, str)
        assert len(hashed) > 0

    def test_hash_is_deterministically_unique(self):
        h1 = hash_password("SamePass123!@#")
        h2 = hash_password("SamePass123!@#")
        assert h1 != h2

    def test_hash_empty_string(self):
        hashed = hash_password("")
        assert isinstance(hashed, str)


class TestVerifyPassword:
    def test_correct_password_returns_true(self):
        hashed = hash_password("SecurePass123!@#")
        assert verify_password("SecurePass123!@#", hashed) is True

    def test_incorrect_password_returns_false(self):
        hashed = hash_password("SecurePass123!@#")
        assert verify_password("WrongPass123!@#", hashed) is False

    def test_empty_password(self):
        hashed = hash_password("RealPass123!@#")
        assert verify_password("", hashed) is False

    def test_invalid_hash_format(self):
        assert verify_password("test", "not-a-valid-hash") is False


class TestValidatePasswordStrength:
    def test_valid_password(self):
        valid, msg = validate_password_strength("StrongP@ss1")
        assert valid is True
        assert "meets" in msg

    def test_too_short(self):
        valid, msg = validate_password_strength("Sh0r!@")
        assert valid is False
        assert "at least" in msg

    def test_missing_uppercase(self):
        valid, msg = validate_password_strength("lowercase1!@#")
        assert valid is False
        assert "uppercase" in msg

    def test_missing_lowercase(self):
        valid, msg = validate_password_strength("UPPERCASE1!@#")
        assert valid is False
        assert "lowercase" in msg

    def test_missing_digit(self):
        valid, msg = validate_password_strength("NoDigitsHere!@#")
        assert valid is False
        assert "digit" in msg

    def test_missing_special(self):
        valid, msg = validate_password_strength("NoSpecialChar1")
        assert valid is False
        assert "special" in msg

    @pytest.mark.parametrize("weak", [
        "Password123!@#",
        "AdminPass123!@#",
        "Qwerty123!@#",
        "Test12345!@#",
        "aaabbb111!@#",
    ])
    def test_common_patterns_rejected(self, weak):
        valid, msg = validate_password_strength(weak)
        assert valid is False
        assert "common pattern" in msg

    def test_consecutive_characters(self):
        valid, msg = validate_password_strength("AAABBBccc123!@#")
        assert valid is False
