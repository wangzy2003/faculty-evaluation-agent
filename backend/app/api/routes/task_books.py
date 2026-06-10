from fastapi import APIRouter, File, UploadFile

from app.services.task_book_parser import parse_task_book
from app.utils.file_storage import save_upload_file

router = APIRouter()


@router.post("/upload")
async def upload_task_book(file: UploadFile = File(...)) -> dict:
    saved_file = await save_upload_file(file, category="task-books")
    parsed_result = parse_task_book(saved_file["path"])
    return {
        "file": saved_file,
        "parsed_result": parsed_result,
    }
