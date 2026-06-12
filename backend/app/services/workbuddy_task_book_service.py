from __future__ import annotations

import importlib.util
from functools import lru_cache
from pathlib import Path

from app.core.config import settings
from app.services.task_book_upload_progress import write_upload_progress


class WorkBuddyTaskBookError(Exception):
    pass


@lru_cache
def _load_parse_module():
    script_path = Path(settings.workbuddy_parse_task_book_script).expanduser().resolve()
    if not script_path.is_file():
        raise WorkBuddyTaskBookError(
            f"未找到 WorkBuddy parse-task-book 脚本: {script_path}，"
            "请配置 WORKBUDDY_PARSE_TASK_BOOK_SCRIPT"
        )

    spec = importlib.util.spec_from_file_location("workbuddy_parse_task_book", script_path)
    if spec is None or spec.loader is None:
        raise WorkBuddyTaskBookError(f"无法加载 parse-task-book 脚本: {script_path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _parse_task_book_local(file_path: str) -> dict:
    module = _load_parse_module()
    if not hasattr(module, "parse_task_book"):
        raise WorkBuddyTaskBookError("parse-task-book 脚本缺少 parse_task_book 函数")
    try:
        return module.parse_task_book(file_path)
    except WorkBuddyTaskBookError:
        raise
    except Exception as exc:
        raise WorkBuddyTaskBookError(str(exc)) from exc


def _account_payload(account) -> dict:
    return {
        "employee_id": account.employee_id,
        "teacher_name": account.teacher_name,
        "position": account.position,
    }


def process_task_book_local(file_path: str, account, db_config: dict, progress_path: Path | None = None) -> None:
    """本地模式：解析 → 合规校验 → 入库。"""
    if progress_path:
        write_upload_progress(progress_path, "parsing")

    result = _parse_task_book_local(file_path)

    if progress_path:
        write_upload_progress(progress_path, "validating")

    compliance_errors = validate_task_book_compliance(result, _account_payload(account))
    if compliance_errors:
        raise WorkBuddyTaskBookError(format_compliance_errors(compliance_errors))

    basic_info = result.setdefault("basic_info", {})
    basic_info["employee_id"] = account.employee_id
    if not basic_info.get("teacher_name"):
        basic_info["teacher_name"] = account.teacher_name
    if not basic_info.get("position") and account.position:
        basic_info["position"] = account.position

    if progress_path:
        write_upload_progress(progress_path, "saving")

    ok, _ = save_task_book_to_mysql(result, db_config)
    if not ok:
        raise WorkBuddyTaskBookError("目标任务书解析成功，但写入数据库失败")


def process_task_book_online(
    file_path: str,
    account,
    db_config: dict,
    progress_path: Path | None = None,
) -> None:
    """在线模式：由 WorkBuddy Agent 执行解析 + 合规校验 + 入库。"""
    from app.services.workbuddy_online_client import process_task_book_via_workbuddy_ai

    process_task_book_via_workbuddy_ai(
        file_path,
        _account_payload(account),
        db_config,
        progress_path=progress_path,
    )


def process_task_book_upload(
    file_path: str,
    account,
    db_config: dict,
    progress_path: Path | None = None,
) -> None:
    mode = (settings.workbuddy_parse_mode or "online").strip().lower()

    if mode == "local":
        process_task_book_local(file_path, account, db_config, progress_path)
        return

    if mode == "online":
        try:
            process_task_book_online(file_path, account, db_config, progress_path)
            return
        except WorkBuddyTaskBookError:
            if settings.workbuddy_parse_fallback_local:
                process_task_book_local(file_path, account, db_config, progress_path)
                return
            raise

    raise WorkBuddyTaskBookError(
        f"不支持的 WORKBUDDY_PARSE_MODE: {settings.workbuddy_parse_mode}，可选 online / local"
    )


def save_task_book_to_mysql(result: dict, db_config: dict | None = None) -> tuple[bool, int | None]:
    module = _load_parse_module()
    if not hasattr(module, "write_to_mysql"):
        raise WorkBuddyTaskBookError("parse-task-book 脚本缺少 write_to_mysql 函数")
    return module.write_to_mysql(result, db_config)


def validate_task_book_compliance(result: dict, account: dict | None = None) -> list[str]:
    module = _load_parse_module()
    if not hasattr(module, "validate_task_book_compliance_from_result"):
        raise WorkBuddyTaskBookError("parse-task-book 脚本缺少合规校验函数")
    return module.validate_task_book_compliance_from_result(result, account)


def format_compliance_errors(errors: list[str]) -> str:
    module = _load_parse_module()
    if hasattr(module, "format_compliance_errors"):
        return module.format_compliance_errors(errors)
    return "目标任务书未通过合规校验，暂未入库：\n" + "\n".join(errors)
