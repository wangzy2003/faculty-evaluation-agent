from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.teacher_goal import get_teacher_goal_columns, get_teacher_goals_table
from app.models.teacher_sum import get_teacher_sum_columns, get_teacher_sums_table
from app.schemas.teacher_goal import TeacherGoalRead, TeacherGoalTasks
from app.services.workbuddy_task_book_service import (
    WorkBuddyTaskBookError,
    process_task_book_upload,
)

ALLOWED_TASK_BOOK_SUFFIXES = {".doc", ".docx", ".pdf"}


@dataclass(frozen=True)
class TeacherAccountProfile:
    employee_id: str
    teacher_name: str
    position: str = ""


def split_task_items(text: str | None) -> list[str]:
    if not text or not str(text).strip():
        return []

    items: list[str] = []
    for raw_line in str(text).splitlines():
        line = raw_line.strip()
        if not line:
            continue
        line = re.sub(r"^\d+\.\s*", "", line)
        if line:
            items.append(line)
    return items


def _format_date(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    text = str(value).strip()
    return text or None


def goals_has_content(tasks: TeacherGoalTasks) -> bool:
    return bool(tasks.teaching or tasks.curriculum or tasks.research or tasks.other)


def get_teacher_goals_by_employee_id(db: Session, employee_id: str) -> TeacherGoalRead | None:
    table = get_teacher_goals_table()
    columns = get_teacher_goal_columns()

    row = db.execute(select(table).where(table.c[columns.employee_id] == employee_id)).first()
    if row is None:
        return None

    mapping = row._mapping
    tasks = TeacherGoalTasks(
        teaching=split_task_items(mapping.get(columns.teaching)),
        curriculum=split_task_items(mapping.get(columns.curriculum)),
        research=split_task_items(mapping.get(columns.research)),
        other=split_task_items(mapping.get(columns.other)),
    )

    return TeacherGoalRead(
        employeeId=str(mapping[columns.employee_id]),
        teacherName=str(mapping.get(columns.teacher_name) or ""),
        position=str(mapping.get(columns.position) or ""),
        assessStart=_format_date(mapping.get(columns.assess_start)),
        assessEnd=_format_date(mapping.get(columns.assess_end)),
        hasUploaded=goals_has_content(tasks),
        tasks=tasks,
    )


def build_empty_teacher_goals(employee_id: str, teacher_name: str = "", position: str = "") -> TeacherGoalRead:
    return TeacherGoalRead(
        employeeId=employee_id,
        teacherName=teacher_name,
        position=position,
        hasUploaded=False,
        tasks=TeacherGoalTasks(),
    )


def get_teacher_goals_for_user(db: Session, employee_id: str, teacher_name: str = "", position: str = "") -> TeacherGoalRead:
    goals = get_teacher_goals_by_employee_id(db, employee_id)
    if goals is None:
        return build_empty_teacher_goals(employee_id, teacher_name, position)
    return goals


def mysql_db_config() -> dict:
    return {
        "host": settings.mysql_host,
        "port": settings.mysql_port,
        "user": settings.mysql_user,
        "password": settings.mysql_password,
        "database": settings.mysql_database,
        "charset": "utf8mb4",
    }


def get_teacher_profile(db: Session, employee_id: str) -> TeacherAccountProfile | None:
    table = get_teacher_sums_table()
    columns = get_teacher_sum_columns()

    row = db.execute(select(table).where(table.c[columns.id] == employee_id)).first()
    if row is None:
        row = db.execute(select(table).where(table.c[columns.username] == employee_id)).first()
    if row is None:
        return None

    mapping = row._mapping
    position = ""
    if columns.role:
        position = str(mapping.get(columns.role) or "")

    return TeacherAccountProfile(
        employee_id=str(mapping[columns.id]),
        teacher_name=str(mapping[columns.display_name] or ""),
        position=position,
    )


def upload_and_parse_task_book(
    file_path: str,
    account: TeacherAccountProfile,
    progress_path: Path | str | None = None,
) -> TeacherGoalRead:
    suffix = Path(file_path).suffix.lower()
    if suffix not in ALLOWED_TASK_BOOK_SUFFIXES:
        raise WorkBuddyTaskBookError("仅支持 .doc、.docx、.pdf 格式的目标任务书")

    progress = Path(progress_path) if progress_path else None
    process_task_book_upload(file_path, account, mysql_db_config(), progress)

    from app.db.mysql_session import MySQLSessionLocal

    db = MySQLSessionLocal()
    try:
        goals = get_teacher_goals_by_employee_id(db, account.employee_id)
        if goals is None:
            raise WorkBuddyTaskBookError("写入数据库后未查询到目标任务数据")
        return goals
    finally:
        db.close()
