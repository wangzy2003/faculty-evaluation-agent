from __future__ import annotations

import asyncio
import json
import threading
import time
from pathlib import Path
from uuid import uuid4

from app.core.config import settings
from app.services.task_book_upload_progress import read_upload_progress, write_upload_progress
from app.services.teacher_goal_service import TeacherAccountProfile, mysql_db_config, upload_and_parse_task_book
from app.services.workbuddy_task_book_service import WorkBuddyTaskBookError


def _jobs_root() -> Path:
    root = Path(settings.upload_dir) / "teacher-goals-jobs"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _job_dir(job_id: str) -> Path:
    return _jobs_root() / job_id


def create_upload_job(file_path: str, account: TeacherAccountProfile) -> str:
    job_id = uuid4().hex
    job_path = _job_dir(job_id)
    job_path.mkdir(parents=True, exist_ok=True)

    meta = {
        "jobId": job_id,
        "employeeId": account.employee_id,
        "filePath": str(Path(file_path).resolve()),
        "createdAt": int(time.time() * 1000),
    }
    (job_path / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    write_upload_progress(job_path / "progress.json", "connecting")
    return job_id


def get_job_meta(job_id: str) -> dict | None:
    meta_path = _job_dir(job_id) / "meta.json"
    if not meta_path.is_file():
        return None
    try:
        return json.loads(meta_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def get_job_progress_path(job_id: str) -> Path:
    return _job_dir(job_id) / "progress.json"


def get_job_result_path(job_id: str) -> Path:
    return _job_dir(job_id) / "result.json"


def _cleanup_job_file(meta: dict, uploaded: bool) -> None:
    if uploaded:
        return
    file_path = Path(str(meta.get("filePath") or ""))
    if file_path.is_file():
        try:
            file_path.unlink(missing_ok=True)
        except OSError:
            pass


def _run_upload_job(job_id: str, account: TeacherAccountProfile) -> None:
    meta = get_job_meta(job_id)
    if meta is None:
        return

    progress_path = get_job_progress_path(job_id)
    result_path = get_job_result_path(job_id)
    file_path = str(meta.get("filePath") or "")
    uploaded = False

    try:
        goals = upload_and_parse_task_book(file_path, account, progress_path=progress_path)
        uploaded = True
        result_path.write_text(
            json.dumps(goals.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        write_upload_progress(progress_path, "done")
    except WorkBuddyTaskBookError as exc:
        write_upload_progress(progress_path, "failed", message=str(exc))
    except Exception as exc:
        write_upload_progress(progress_path, "failed", message=f"目标任务书解析失败: {exc}")
    finally:
        _cleanup_job_file(meta, uploaded)


def start_upload_job(job_id: str, account: TeacherAccountProfile) -> None:
    thread = threading.Thread(
        target=_run_upload_job,
        args=(job_id, account),
        daemon=True,
        name=f"task-book-upload-{job_id[:8]}",
    )
    thread.start()


async def iter_job_progress_events(job_id: str, poll_interval: float = 0.8):
    progress_path = get_job_progress_path(job_id)
    result_path = get_job_result_path(job_id)
    last_payload: dict | None = None
    last_updated_at: int | None = None

    while True:
        payload = read_upload_progress(progress_path)
        if payload:
            updated_at = payload.get("updatedAt")
            if payload != last_payload or updated_at != last_updated_at:
                last_payload = dict(payload)
                last_updated_at = updated_at
                stage = str(payload.get("stage") or "")
                if stage == "done" and result_path.is_file():
                    try:
                        last_payload["result"] = json.loads(result_path.read_text(encoding="utf-8"))
                    except (OSError, json.JSONDecodeError):
                        pass
                yield last_payload
                if stage in {"done", "failed"}:
                    break
        await asyncio.sleep(poll_interval)
