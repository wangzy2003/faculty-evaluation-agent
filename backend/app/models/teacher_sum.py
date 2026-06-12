from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy import MetaData, Table, inspect
from sqlalchemy.engine import Engine

from app.core.config import settings
from app.db.mysql_session import mysql_engine


@dataclass(frozen=True)
class TeacherSumColumns:
    username: str
    password: str
    display_name: str
    role: str | None
    id: str
    netid: str | None = None


@lru_cache
def get_teacher_sums_table() -> Table:
    metadata = MetaData()
    return Table(settings.mysql_table_teacher_sums, metadata, autoload_with=mysql_engine)


def _pick_column(columns: set[str], preferred: str, candidates: tuple[str, ...]) -> str:
    if preferred and preferred in columns:
        return preferred
    for candidate in candidates:
        if candidate in columns:
            return candidate
    raise KeyError(f"None of {((preferred,) + candidates)} found in table columns: {sorted(columns)}")


@lru_cache
def get_teacher_sum_columns() -> TeacherSumColumns:
    table = get_teacher_sums_table()
    columns = {column.name for column in table.columns}

    username = _pick_column(
        columns,
        settings.auth_username_column,
        ("职工号", "username", "user_name", "login_name", "account"),
    )
    password = _pick_column(
        columns,
        settings.auth_password_column,
        ("password", "密码", "pwd", "passwd"),
    )
    display_name = _pick_column(
        columns,
        settings.auth_name_column,
        ("教师姓名", "teacher_name", "name", "姓名"),
    )
    role = None
    for candidate in (settings.auth_role_column, "岗位", "角色", "role", "user_role"):
        if candidate and candidate in columns:
            role = candidate
            break

    netid = None
    for candidate in (settings.auth_netid_column, "NetID", "netid", "net_id"):
        if candidate and candidate in columns:
            netid = candidate
            break

    id_column = settings.auth_id_column
    if not id_column or id_column not in columns:
        id_column = _pick_column(columns, "id", ("id", "职工号", username))

    return TeacherSumColumns(
        username=username,
        password=password,
        display_name=display_name,
        role=role,
        id=id_column,
        netid=netid,
    )


def describe_teacher_sums_table(engine: Engine | None = None) -> list[dict[str, str]]:
    engine = engine or mysql_engine
    inspector = inspect(engine)
    return [
        {"name": column["name"], "type": str(column["type"])}
        for column in inspector.get_columns(settings.mysql_table_teacher_sums)
    ]
