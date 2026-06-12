import json
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, File, Header, UploadFile
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import extract_bearer_token, get_mysql_db
from app.core.security import decode_token
from app.services.auth_service import AuthenticatedUser, get_user_from_token, user_info_from_token_payload
from app.services.task_book_upload_job_service import (
    create_upload_job,
    get_job_meta,
    iter_job_progress_events,
    start_upload_job,
)
from app.services.teacher_goal_service import (
    ALLOWED_TASK_BOOK_SUFFIXES,
    get_teacher_goals_for_user,
    get_teacher_profile,
)
from app.utils.file_storage import save_upload_file
from app.utils.response import api_fail, api_success

router = APIRouter()
security = HTTPBearer(auto_error=False)


def _get_auth_user(
    db: Session,
    credentials: HTTPAuthorizationCredentials | None,
    authorization: str | None,
) -> tuple[AuthenticatedUser | None, dict | None]:
    token = extract_bearer_token(credentials, authorization)
    if not token:
        return None, api_fail("未登录", code="401")

    try:
        payload = decode_token(token)
        if payload.get("type") != "access":
            return None, api_fail("无效的访问令牌", code="401")

        user = get_user_from_token(db, payload) or user_info_from_token_payload(payload)
        if user.user_type != "user":
            return None, api_fail("仅教师账号可访问目标任务书", code="403")
        return user, None
    except (InvalidTokenError, ValueError) as exc:
        return None, api_fail(str(exc), code="401")


@router.get("/me")
def get_my_teacher_goals(
    db: Session = Depends(get_mysql_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
):
    user, error = _get_auth_user(db, credentials, authorization)
    if error:
        return error

    try:
        goals = get_teacher_goals_for_user(
            db,
            user.user_id,
            teacher_name=user.display_name,
        )
        return api_success(goals.model_dump())
    except SQLAlchemyError as exc:
        return api_fail(f"读取 teacher_goals 失败: {exc}", code="5001")


@router.post("/upload")
async def upload_my_task_book(
    file: UploadFile = File(...),
    db: Session = Depends(get_mysql_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
):
    user, error = _get_auth_user(db, credentials, authorization)
    if error:
        return error

    existing = get_teacher_goals_for_user(db, user.user_id, user.display_name)
    if existing.hasUploaded:
        return api_fail("已上传目标任务书，不可重复上传", code="1003")

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_TASK_BOOK_SUFFIXES:
        return api_fail("仅支持 .doc、.docx、.pdf 格式的目标任务书", code="1005")

    profile = get_teacher_profile(db, user.user_id)
    if profile is None:
        return api_fail("未找到当前教师账号信息，无法核对目标任务书", code="1006")

    try:
        saved_file = await save_upload_file(file, category="task-books")
        saved_path = str(saved_file["path"])
        job_id = create_upload_job(saved_path, profile)
        start_upload_job(job_id, profile)
        return api_success({"jobId": job_id})
    except SQLAlchemyError as exc:
        return api_fail(f"上传失败: {exc}", code="5001")
    except Exception as exc:
        return api_fail(f"目标任务书上传失败: {exc}", code="5001")


@router.get("/upload/jobs/{job_id}/stream")
async def stream_upload_job_progress(
    job_id: str,
    db: Session = Depends(get_mysql_db),
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(security)] = None,
    authorization: Annotated[str | None, Header(alias="Authorization")] = None,
):
    user, error = _get_auth_user(db, credentials, authorization)
    if error:
        return error

    meta = get_job_meta(job_id)
    if meta is None:
        return api_fail("上传任务不存在或已过期", code="1007")

    if str(meta.get("employeeId") or "") != str(user.user_id):
        return api_fail("无权访问该上传任务", code="403")

    async def event_stream():
        async for payload in iter_job_progress_events(job_id):
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
