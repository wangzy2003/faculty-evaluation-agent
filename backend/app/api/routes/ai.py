from fastapi import APIRouter

from app.schemas.task_book import TaskBookParseRequest, TaskBookParseResponse
from app.services.task_book_parser import parse_task_book_text

router = APIRouter()


@router.post("/parse-task-book", response_model=TaskBookParseResponse)
def parse_task_book_with_ai(payload: TaskBookParseRequest) -> TaskBookParseResponse:
    return parse_task_book_text(payload.content)
