from datetime import timedelta

import pytest

from app.core.errors import APIError
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify():
    password_hash = hash_password("super-secret-password")

    assert password_hash != "super-secret-password"
    assert verify_password("super-secret-password", password_hash) is True
    assert verify_password("wrong-password", password_hash) is False


def test_jwt_create_and_decode():
    token = create_access_token("user-123")
    payload = decode_access_token(token)

    assert payload["sub"] == "user-123"
    assert "iat" in payload
    assert "exp" in payload


def test_expired_jwt_is_rejected():
    token = create_access_token("user-123", expires_delta=timedelta(seconds=-1))

    with pytest.raises(APIError) as exc_info:
        decode_access_token(token)

    assert exc_info.value.code == "invalid_token"
