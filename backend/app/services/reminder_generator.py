from app.schemas.reminder import ReminderGenerateRequest, ReminderGenerateResponse, ReminderText
from app.services.llm_service import llm_service


def generate_personalized_reminder(teacher_id: int, channel: str, tone: str = "polite") -> ReminderText:
    prompt = f"Generate {tone} reminder for teacher {teacher_id} via {channel}."
    content = llm_service.generate_text(prompt)
    return ReminderText(teacher_id=teacher_id, channel=channel, content=content)


def generate_reminders(payload: ReminderGenerateRequest) -> ReminderGenerateResponse:
    reminder = generate_personalized_reminder(
        teacher_id=payload.teacher_id,
        channel=payload.channel,
        tone=payload.tone,
    )
    return ReminderGenerateResponse(reminders=[reminder])
