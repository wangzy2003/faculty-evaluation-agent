from datetime import UTC, datetime, timedelta
from typing import Any

import jwt

from app.core.config import settings


def create_token(subject: str, token_type: str, expires_minutes: int, extra: dict[str, Any] | None = None) -> str:
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def create_access_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    return create_token(subject, "access", settings.jwt_access_expire_minutes, extra)


def create_refresh_token(subject: str, extra: dict[str, Any] | None = None) -> str:
    return create_token(subject, "refresh", settings.jwt_refresh_expire_minutes, extra)


def decode_token(token: str) -> dict[str, Any]:
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
