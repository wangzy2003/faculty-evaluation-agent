from fastapi import APIRouter, File, UploadFile

from app.services.achievement_importer import import_achievements
from app.utils.file_storage import save_upload_file

router = APIRouter()


@router.post("/upload")
async def upload_achievements(file: UploadFile = File(...)) -> dict:
    saved_file = await save_upload_file(file, category="achievements")
    imported_result = import_achievements(saved_file["path"])
    return {
        "file": saved_file,
        "imported_result": imported_result,
    }
