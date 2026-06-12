from collections.abc import Generator
from typing import Annotated

from fastapi import Depends, Header
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.mysql_session import MySQLSessionLocal
from app.services.auth_service import AuthenticatedUser, get_user_by_id, user_info_from_token_payload
from app.core.security import decode_token

security = HTTPBearer(auto_error=False)


def get_mysql_db() -> Generator[Session, None, None]:
    db = MySQLSessionLocal()
    try:
        yield db
    finally:
        db.close()


def extract_bearer_token(
    credentials: HTTPAuthorizationCredentials | None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
) -> str | None:
    if credentials and credentials.scheme.lower() == "bearer":
        return credentials.credentials
    if authorization and authorization.lower().startswith("bearer "):
        return authorization.split(" ", 1)[1].strip()
    return None


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
    db: Session = Depends(get_mysql_db),
) -> AuthenticatedUser:
    token = extract_bearer_token(credentials, authorization)
    if not token:
        raise ValueError("missing token")

    payload = decode_token(token)
    if payload.get("type") != "access":
        raise ValueError("invalid access token")

    user_id = str(payload.get("sub", ""))
    user = get_user_by_id(db, user_id)
    if user:
        return user
    return user_info_from_token_payload(payload)
