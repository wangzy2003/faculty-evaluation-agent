from pydantic import BaseModel


class AchievementRead(BaseModel):
    id: int
    teacher_id: int
    category: str
    name: str
    value: float
    unit: str | None = None

    model_config = {"from_attributes": True}


class AchievementImportResult(BaseModel):
    total_rows: int
    imported_rows: int
    skipped_rows: int
    warnings: list[str] = []
