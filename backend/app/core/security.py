from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
from typing import Any
from uuid import uuid4

import bcrypt
import jwt
from jwt import PyJWTError

from app.core.config import settings

ALGORITHM = "HS256"
DUMMY_PASSWORD_HASH = bcrypt.hashpw(b"condobase-invalid-password", bcrypt.gensalt()).decode("utf-8")


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(subject: str, role: str, session_id: str | None = None) -> str:
    return _create_token(
        subject=subject,
        token_type="access",
        role=role,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        session_id=session_id,
    )


def create_refresh_token(subject: str, role: str, session_id: str | None = None) -> str:
    return _create_token(
        subject=subject,
        token_type="refresh",
        role=role,
        expires_delta=timedelta(minutes=settings.refresh_token_expire_minutes),
        session_id=session_id,
    )


def decode_token(token: str) -> dict[str, Any]:
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[ALGORITHM])
    except PyJWTError as exc:
        raise ValueError("Token invalido ou expirado.") from exc


def refresh_token_expires_at() -> datetime:
    return datetime.now(UTC) + timedelta(minutes=settings.refresh_token_expire_minutes)


def token_hash(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _create_token(
    subject: str,
    token_type: str,
    role: str,
    expires_delta: timedelta,
    session_id: str | None = None,
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "type": token_type,
        "role": role,
        "sid": session_id or str(uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=ALGORITHM)
