"""
Security utilities for password hashing and JWT tokens.
"""
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from app.core.config import settings

# Password hashing context
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

ACCESS_TOKEN_TYPE = "access"
PASSWORD_RESET_TOKEN_TYPE = "password_reset"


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


def _password_fingerprint(hashed_password: str) -> str:
    """Stable id for the current password hash. Not reversible to the password."""
    return hashlib.sha256(hashed_password.encode("utf-8")).hexdigest()


def create_password_reset_token(user_id: str, hashed_password: str) -> str:
    """Short-lived JWT for password reset (does not grant API access).

    ``pwd`` is a hash of the current password hash. After a successful reset
    the stored hash changes, so the same link no longer matches.
    """
    expire = datetime.utcnow() + timedelta(minutes=settings.PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)
    to_encode = {
        "sub": user_id,
        "exp": expire,
        "typ": PASSWORD_RESET_TOKEN_TYPE,
        "pwd": _password_fingerprint(hashed_password),
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def password_reset_subject(token: str) -> Optional[str]:
    """User id from a reset JWT, before the password fingerprint is checked.

    Callers must still call ``decode_password_reset_token`` with the stored
    hash. This only selects the row.
    """
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
    except JWTError:
        return None
    if payload.get("typ") != PASSWORD_RESET_TOKEN_TYPE:
        return None
    sub = payload.get("sub")
    return str(sub) if sub else None


def decode_password_reset_token(token: str, hashed_password: str) -> Optional[str]:
    """Return user id if token is a valid reset JWT for this password hash."""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        if payload.get("typ") != PASSWORD_RESET_TOKEN_TYPE:
            return None
        sub = payload.get("sub")
        if not sub:
            return None
        if payload.get("pwd") != _password_fingerprint(hashed_password):
            return None
        return str(sub)
    except JWTError:
        return None
