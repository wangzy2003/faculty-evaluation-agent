from pathlib import Path
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import settings


async def save_upload_file(file: UploadFile, category: str) -> dict[str, str | int | None]:
    upload_root = Path(settings.upload_dir) / category
    upload_root.mkdir(parents=True, exist_ok=True)

    suffix = Path(file.filename or "").suffix
    stored_name = f"{uuid4().hex}{suffix}"
    file_path = upload_root / stored_name

    content = await file.read()
    file_path.write_bytes(content)

    return {
        "original_filename": file.filename,
        "stored_filename": stored_name,
        "path": str(file_path),
        "content_type": file.content_type,
        "size": len(content),
    }
