"""
Security utilities for password hashing and JWT tokens.
"""
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_TOKEN_TYPE = "access"
PASSWORD_RESET_TOKEN_TYPE = "password_reset"
STREAM_TOKEN_TYPE = "stream"
STREAM_TOKEN_TTL_SECONDS = 60


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password."""
    return pwd_context.hash(password)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire, "typ": ACCESS_TOKEN_TYPE})
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """Decode an API access token.

    Password-reset JWTs share the signing key but carry ``typ=password_reset``.
    Those must not authenticate API calls. Tokens issued before ``typ`` was
    set are still accepted so existing sessions keep working.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except JWTError:
        return None
    token_type = payload.get("typ")
    if token_type is not None and token_type != ACCESS_TOKEN_TYPE:
        return None
    return payload


def create_stream_ticket(user_id: str, ttl_seconds: int = STREAM_TOKEN_TTL_SECONDS) -> str:
    """Short-lived JWT that can only open the alert SSE stream.

    EventSource cannot send an Authorization header, so the browser puts a
    credential in the query string. That string is copied into proxy logs and
    browser history. A 60-second stream ticket cannot call the rest of the API,
    and ``decode_access_token`` rejects it because the type is not ``access``.
    """
    lifetime = ttl_seconds if ttl_seconds is not None else STREAM_TOKEN_TTL_SECONDS
    expire = datetime.utcnow() + timedelta(seconds=int(lifetime))
    to_encode = {"sub": str(user_id), "exp": expire, "typ": STREAM_TOKEN_TYPE}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_stream_ticket(token: str) -> Optional[str]:
    """Return the user id when ``token`` is an unexpired stream ticket."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except JWTError:
        return None
    if payload.get("typ") != STREAM_TOKEN_TYPE:
        return None
    sub = payload.get("sub")
    return str(sub) if sub else None


def create_password_reset_token(user_id: str) -> str:
    """Short-lived JWT for password reset (does not grant API access)."""
    expire = datetime.utcnow() + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": user_id,
        "exp": expire,
        "typ": PASSWORD_RESET_TOKEN_TYPE,
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_password_reset_token(token: str) -> Optional[str]:
    """Return user id if token is a valid password-reset JWT."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if payload.get("typ") != PASSWORD_RESET_TOKEN_TYPE:
            return None
        sub = payload.get("sub")
        return str(sub) if sub else None
    except JWTError:
        return None
