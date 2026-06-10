from fastapi import APIRouter

from app.schemas.reminder import ReminderGenerateRequest, ReminderGenerateResponse
from app.services.reminder_generator import generate_reminders

router = APIRouter()


@router.post("/generate", response_model=ReminderGenerateResponse)
def generate_teacher_reminders(payload: ReminderGenerateRequest) -> ReminderGenerateResponse:
    return generate_reminders(payload)
