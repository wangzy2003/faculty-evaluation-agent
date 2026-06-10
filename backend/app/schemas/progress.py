from pydantic import BaseModel


class ProgressItem(BaseModel):
    category: str
    target_value: float
    achieved_value: float
    completion_rate: float
    gap: float
    risk_level: str


class TeacherProgress(BaseModel):
    teacher_id: int
    overall_completion_rate: float
    risk_level: str
    items: list[ProgressItem]
