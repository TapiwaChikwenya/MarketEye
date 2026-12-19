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


def password_fingerprint(hashed_password: str) -> str:
    """Short digest of the stored password hash.

    Access tokens carry this value so a password reset invalidates sessions
    issued against the previous hash. The raw hash is never put in the JWT.
    """
    return hashlib.sha256(hashed_password.encode("utf-8")).hexdigest()[:16]


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
    password_hash: Optional[str] = None,
) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode.update({"exp": expire, "typ": ACCESS_TOKEN_TYPE})
    if password_hash:
        to_encode["pwd"] = password_fingerprint(password_hash)
    encoded_jwt = jwt.encode(
        to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM
    )
    return encoded_jwt


def token_matches_password(payload: dict, hashed_password: str) -> bool:
    """Return True when the token was issued for this password hash.

    Tokens minted before the fingerprint claim are rejected so a stolen
    session cannot survive a password reset.
    """
    claimed = payload.get("pwd")
    if not claimed or not hashed_password:
        return False
    return claimed == password_fingerprint(hashed_password)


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
