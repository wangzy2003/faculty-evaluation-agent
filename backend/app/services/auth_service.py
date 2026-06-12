from dataclasses import dataclass
from typing import Literal

from sqlalchemy import insert, or_, select
from sqlalchemy.orm import Session

from app.core.security import create_access_token, create_refresh_token, decode_token
from app.models.admin_sum import get_admin_sum_columns, get_admin_sums_table
from app.models.teacher_sum import get_teacher_sum_columns, get_teacher_sums_table

UserType = Literal["admin", "user"]


@dataclass
class AuthenticatedUser:
    user_id: str
    user_name: str
    display_name: str
    roles: list[str]
    user_type: UserType = "user"


def build_subject(user_type: UserType, user_id: str) -> str:
    return f"{user_type}:{user_id}"


def parse_subject(subject: str) -> tuple[UserType, str]:
    if ":" in subject:
        user_type, user_id = subject.split(":", 1)
        if user_type in {"admin", "user"}:
            return user_type, user_id
    return "user", subject


def _normalize_teacher_roles(raw_role: str | None, username: str) -> list[str]:
    if raw_role:
        role_text = raw_role.strip()
        lowered = role_text.lower()

        if any(keyword in role_text for keyword in ("管理员", "秘书", "行政", "人事")):
            return ["R_SUPER"]
        if any(keyword in lowered for keyword in ("admin", "administrator", "super")):
            return ["R_SUPER"]
        if any(keyword in role_text for keyword in ("教师", "讲师", "教授", "副教授", "助理")):
            return ["R_USER"]
        if role_text.startswith("R_"):
            return [role_text]

    if username.lower() == "admin":
        return ["R_SUPER"]
    return ["R_USER"]


def _teacher_row_to_user(row, columns) -> AuthenticatedUser:
    mapping = row._mapping
    username = str(mapping[columns.username])
    display_name = str(mapping[columns.display_name] or username)
    user_id = str(mapping[columns.id])
    raw_role = str(mapping[columns.role]) if columns.role else None
    return AuthenticatedUser(
        user_id=user_id,
        user_name=display_name,
        display_name=display_name,
        roles=_normalize_teacher_roles(raw_role, username),
        user_type="user",
    )


def _admin_row_to_user(row, columns) -> AuthenticatedUser:
    mapping = row._mapping
    admin_id = str(mapping[columns.id])
    return AuthenticatedUser(
        user_id=admin_id,
        user_name=admin_id,
        display_name=admin_id,
        roles=["R_SUPER"],
        user_type="admin",
    )


def _build_teacher_login_match(table, columns, login_name: str):
    conditions = [table.c[columns.username] == login_name]
    if columns.netid:
        conditions.append(table.c[columns.netid] == login_name)
    return or_(*conditions)


def _verify_password(stored_password, password: str) -> bool:
    if stored_password is None:
        return False
    return str(stored_password) == password


def authenticate_teacher(db: Session, username: str, password: str) -> AuthenticatedUser | None:
    table = get_teacher_sums_table()
    columns = get_teacher_sum_columns()
    login_name = username.strip()

    stmt = select(table).where(_build_teacher_login_match(table, columns, login_name))
    row = db.execute(stmt).first()
    if row is None:
        return None

    if not _verify_password(row._mapping[columns.password], password):
        return None

    return _teacher_row_to_user(row, columns)


def authenticate_admin(db: Session, username: str, password: str) -> AuthenticatedUser | None:
    table = get_admin_sums_table()
    columns = get_admin_sum_columns()
    login_name = username.strip()

    stmt = select(table).where(table.c[columns.username] == login_name)
    row = db.execute(stmt).first()
    if row is None:
        return None

    if not _verify_password(row._mapping[columns.password], password):
        return None

    return _admin_row_to_user(row, columns)


def authenticate_user(db: Session, username: str, password: str, login_type: UserType = "user") -> AuthenticatedUser | None:
    if login_type == "admin":
        return authenticate_admin(db, username, password)
    return authenticate_teacher(db, username, password)


def _teacher_exists(db: Session, table, columns, employee_id: str, netid: str) -> str | None:
    stmt = select(table).where(table.c[columns.id] == employee_id)
    if db.execute(stmt).first():
        return "该职工号已注册"

    if columns.netid:
        stmt = select(table).where(table.c[columns.netid] == netid)
        if db.execute(stmt).first():
            return "该 NetID 已被使用"

    return None


def register_teacher(
    db: Session,
    employee_id: str,
    netid: str,
    teacher_name: str,
    position: str,
    password: str,
) -> tuple[AuthenticatedUser | None, str | None]:
    table = get_teacher_sums_table()
    columns = get_teacher_sum_columns()

    employee_id = employee_id.strip()
    netid = netid.strip()
    teacher_name = teacher_name.strip()
    position = position.strip()

    duplicate_msg = _teacher_exists(db, table, columns, employee_id, netid)
    if duplicate_msg:
        return None, duplicate_msg

    values: dict = {
        columns.id: employee_id,
        columns.username: employee_id,
        columns.display_name: teacher_name,
        columns.password: password,
    }
    if columns.netid:
        values[columns.netid] = netid
    if columns.role:
        values[columns.role] = position

    db.execute(insert(table).values(**values))
    db.commit()

    return _teacher_row_to_user(
        db.execute(select(table).where(table.c[columns.id] == employee_id)).first(),
        columns,
    ), None


def get_teacher_by_id(db: Session, user_id: str) -> AuthenticatedUser | None:
    table = get_teacher_sums_table()
    columns = get_teacher_sum_columns()

    stmt = select(table).where(table.c[columns.id] == user_id)
    row = db.execute(stmt).first()
    if row is None:
        return None
    return _teacher_row_to_user(row, columns)


def get_admin_by_id(db: Session, user_id: str) -> AuthenticatedUser | None:
    table = get_admin_sums_table()
    columns = get_admin_sum_columns()

    stmt = select(table).where(table.c[columns.id] == user_id)
    row = db.execute(stmt).first()
    if row is None:
        return None
    return _admin_row_to_user(row, columns)


def get_user_by_id(db: Session, user_id: str, user_type: UserType = "user") -> AuthenticatedUser | None:
    if user_type == "admin":
        return get_admin_by_id(db, user_id)
    return get_teacher_by_id(db, user_id)


def get_user_from_token(db: Session, payload: dict) -> AuthenticatedUser | None:
    user_type = payload.get("userType", "user")
    if user_type not in {"admin", "user"}:
        user_type = "user"

    user_id = str(payload.get("userId") or parse_subject(str(payload.get("sub", "")))[1])
    return get_user_by_id(db, user_id, user_type)


def issue_tokens(user: AuthenticatedUser) -> dict[str, str]:
    subject = build_subject(user.user_type, user.user_id)
    payload = {
        "userId": user.user_id,
        "userName": user.user_name,
        "roles": user.roles,
        "userType": user.user_type,
    }
    return {
        "token": create_access_token(subject, payload),
        "refreshToken": create_refresh_token(subject, payload),
    }


def refresh_login_tokens(refresh_token: str) -> dict[str, str]:
    payload = decode_token(refresh_token)
    if payload.get("type") != "refresh":
        raise ValueError("invalid refresh token")

    subject = str(payload.get("sub", ""))
    user_type, user_id = parse_subject(subject)
    extra = {
        "userId": payload.get("userId", user_id),
        "userName": payload.get("userName", user_id),
        "roles": payload.get("roles", ["R_SUPER"] if user_type == "admin" else ["R_USER"]),
        "userType": payload.get("userType", user_type),
    }
    return {
        "token": create_access_token(subject, extra),
        "refreshToken": create_refresh_token(subject, extra),
    }


def user_info_from_token_payload(payload: dict) -> AuthenticatedUser:
    subject = str(payload.get("sub", ""))
    user_type, user_id = parse_subject(subject)
    if payload.get("userType") in {"admin", "user"}:
        user_type = payload["userType"]

    user_name = str(payload.get("userName") or user_id)
    roles = payload.get("roles") or (["R_SUPER"] if user_type == "admin" else ["R_USER"])
    if not isinstance(roles, list):
        roles = ["R_SUPER"] if user_type == "admin" else ["R_USER"]

    return AuthenticatedUser(
        user_id=str(payload.get("userId") or user_id),
        user_name=user_name,
        display_name=user_name,
        roles=[str(role) for role in roles],
        user_type=user_type,
    )
