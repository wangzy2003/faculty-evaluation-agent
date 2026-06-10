from pydantic import BaseModel


class ReminderGenerateRequest(BaseModel):
    teacher_id: int
    channel: str = "email"
    tone: str = "polite"


class ReminderText(BaseModel):
    teacher_id: int
    channel: str
    content: str


class ReminderGenerateResponse(BaseModel):
    reminders: list[ReminderText]
