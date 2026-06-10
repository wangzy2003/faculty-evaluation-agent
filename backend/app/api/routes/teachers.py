from fastapi import APIRouter, HTTPException

from app.schemas.teacher import TeacherRead

router = APIRouter()

MOCK_TEACHERS = [
    TeacherRead(id=1, name="张老师", department="计算机学院", title="副教授", email="zhang@example.edu"),
    TeacherRead(id=2, name="李老师", department="计算机学院", title="教授", email="li@example.edu"),
]


@router.get("", response_model=list[TeacherRead])
def list_teachers() -> list[TeacherRead]:
    return MOCK_TEACHERS


@router.get("/{teacher_id}", response_model=TeacherRead)
def get_teacher(teacher_id: int) -> TeacherRead:
    for teacher in MOCK_TEACHERS:
        if teacher.id == teacher_id:
            return teacher
    raise HTTPException(status_code=404, detail="Teacher not found")
