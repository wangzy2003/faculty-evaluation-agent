from dataclasses import dataclass
from functools import lru_cache

from sqlalchemy import MetaData, Table

from app.core.config import settings
from app.db.mysql_session import mysql_engine


@dataclass(frozen=True)
class TeacherGoalColumns:
    employee_id: str
    teacher_name: str
    position: str
    assess_start: str
    assess_end: str
    teaching: str
    curriculum: str
    research: str
    other: str


@lru_cache
def get_teacher_goals_table() -> Table:
    metadata = MetaData()
    return Table(settings.mysql_table_teacher_goals, metadata, autoload_with=mysql_engine)


@lru_cache
def get_teacher_goal_columns() -> TeacherGoalColumns:
    table = get_teacher_goals_table()
    columns = {column.name for column in table.columns}

    def pick(preferred: str, candidates: tuple[str, ...]) -> str:
        if preferred in columns:
            return preferred
        for candidate in candidates:
            if candidate in columns:
                return candidate
        raise KeyError(f"Missing column in teacher_goals: {preferred} / {candidates}")

    return TeacherGoalColumns(
        employee_id=pick(settings.teacher_goal_employee_id_column, ("职工号", "employee_id", "id")),
        teacher_name=pick(settings.teacher_goal_teacher_name_column, ("教师姓名", "teacher_name", "name")),
        position=pick(settings.teacher_goal_position_column, ("岗位", "position", "role")),
        assess_start=pick(settings.teacher_goal_assess_start_column, ("考核开始时间", "assess_start")),
        assess_end=pick(settings.teacher_goal_assess_end_column, ("考核结束时间", "assess_end")),
        teaching=pick(settings.teacher_goal_teaching_column, ("教学任务", "teaching")),
        curriculum=pick(settings.teacher_goal_curriculum_column, ("课程建设任务", "curriculum")),
        research=pick(settings.teacher_goal_research_column, ("科研任务", "research")),
        other=pick(settings.teacher_goal_other_column, ("其他任务", "other", "others")),
    )
