from fastapi import APIRouter

from app.schemas.progress import TeacherProgress
from app.services.progress_analyzer import analyze_teacher_progress

router = APIRouter()


@router.get("/teachers/{teacher_id}/progress", response_model=TeacherProgress)
def get_teacher_progress(teacher_id: int) -> TeacherProgress:
    return analyze_teacher_progress(teacher_id=teacher_id)
