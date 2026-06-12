from pydantic import BaseModel, Field


class TeacherGoalTasks(BaseModel):
    teaching: list[str] = Field(default_factory=list, description="教学任务条目")
    curriculum: list[str] = Field(default_factory=list, description="课程建设任务条目")
    research: list[str] = Field(default_factory=list, description="科研任务条目")
    other: list[str] = Field(default_factory=list, description="其他任务条目")


class TeacherGoalRead(BaseModel):
    employeeId: str
    teacherName: str = ""
    position: str = ""
    assessStart: str | None = None
    assessEnd: str | None = None
    hasUploaded: bool = False
    tasks: TeacherGoalTasks
