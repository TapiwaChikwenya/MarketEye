"""Auth input guards that do not need a live users table."""

import uuid

import pytest
from pydantic import ValidationError

from fastapi import HTTPException

from app.core.deps import get_current_user
from app.schemas.user import ResetPasswordRequest, UserCreate


def test_register_password_requires_eight_characters():
    UserCreate(email="ok@example.com", password="longenough")
    with pytest.raises(ValidationError):
        UserCreate(email="ok@example.com", password="")
    with pytest.raises(ValidationError):
        UserCreate(email="ok@example.com", password="short")


def test_reset_password_requires_eight_characters():
    ResetPasswordRequest(token="abc", new_password="longenough")
    with pytest.raises(ValidationError):
        ResetPasswordRequest(token="abc", new_password="short")


@pytest.mark.asyncio
async def test_malformed_jwt_subject_is_unauthorized():
    import app.core.deps as deps

    original = deps.decode_access_token
    deps.decode_access_token = lambda _token: {"sub": "not-a-uuid"}
    try:
        with pytest.raises(HTTPException) as caught:
            await get_current_user(db=None, token="token")
        assert caught.value.status_code == 401
    finally:
        deps.decode_access_token = original


def test_uuid_parser_accepts_canonical_subjects():
    value = str(uuid.uuid4())
    assert str(uuid.UUID(value)) == value
