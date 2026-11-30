"""Stream tickets are not API credentials."""
from datetime import timedelta

from app.core.security import (
    create_access_token,
    create_password_reset_token,
    create_stream_ticket,
    decode_access_token,
    decode_password_reset_token,
    decode_stream_ticket,
)


def test_stream_ticket_opens_only_the_stream():
    user_id = "user-123"
    ticket = create_stream_ticket(user_id)
    assert decode_stream_ticket(ticket) == user_id
    assert decode_access_token(ticket) is None
    assert decode_password_reset_token(ticket) is None


def test_access_and_reset_tokens_cannot_open_the_stream():
    access = create_access_token({"sub": "user-123"})
    reset = create_password_reset_token("user-123")
    assert decode_stream_ticket(access) is None
    assert decode_stream_ticket(reset) is None
    assert decode_stream_ticket("not-a-jwt") is None
    assert decode_stream_ticket("") is None


def test_expired_stream_ticket_is_rejected():
    ticket = create_stream_ticket("user-123", ttl_seconds=-30)
    assert decode_stream_ticket(ticket) is None


def test_stream_ticket_lifetime_is_shorter_than_an_access_token():
    short = create_stream_ticket("user-123", ttl_seconds=60)
    day = create_access_token({"sub": "user-123"}, expires_delta=timedelta(minutes=1440))
    assert decode_stream_ticket(short) == "user-123"
    assert decode_access_token(day) is not None
    assert decode_stream_ticket(day) is None
