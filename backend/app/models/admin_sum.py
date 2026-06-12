from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy import MetaData, Table, inspect
from sqlalchemy.engine import Engine

from app.core.config import settings
from app.db.mysql_session import mysql_engine


@dataclass(frozen=True)
class AdminSumColumns:
    username: str
    password: str
    id: str


@lru_cache
def get_admin_sums_table() -> Table:
    metadata = MetaData()
    return Table(settings.mysql_table_admin_sums, metadata, autoload_with=mysql_engine)


def _pick_column(columns: set[str], preferred: str, candidates: tuple[str, ...]) -> str:
    if preferred and preferred in columns:
        return preferred
    for candidate in candidates:
        if candidate in columns:
            return candidate
    raise KeyError(f"None of {((preferred,) + candidates)} found in table columns: {sorted(columns)}")


@lru_cache
def get_admin_sum_columns() -> AdminSumColumns:
    table = get_admin_sums_table()
    columns = {column.name for column in table.columns}

    username = _pick_column(
        columns,
        settings.auth_admin_username_column,
        ("admin_id", "username", "admin_name", "account"),
    )
    password = _pick_column(
        columns,
        settings.auth_admin_password_column,
        ("admin_passward", "admin_password", "password", "密码"),
    )
    id_column = settings.auth_admin_id_column
    if not id_column or id_column not in columns:
        id_column = _pick_column(columns, "admin_id", ("admin_id", "id", username))

    return AdminSumColumns(username=username, password=password, id=id_column)


def describe_admin_sums_table(engine: Engine | None = None) -> list[dict[str, str]]:
    engine = engine or mysql_engine
    inspector = inspect(engine)
    return [
        {"name": column["name"], "type": str(column["type"])}
        for column in inspector.get_columns(settings.mysql_table_admin_sums)
    ]
