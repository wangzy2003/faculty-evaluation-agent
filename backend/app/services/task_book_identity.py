from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class TeacherAccountProfile:
    employee_id: str
    teacher_name: str
    position: str = ""


import re


def _normalize_token(value: str) -> str:
    return re.sub(r"\s+", "", (value or "").strip()).casefold()


def _normalize_position(value: str) -> str:
    text = re.sub(r"[（(].*?[）)]", "", value or "")
    text = re.sub(r"\s+", "", text.strip())
    for token in ("岗位", "职务", "职称", "名称"):
        text = text.replace(token, "")
    return text.casefold()


def _positions_match(doc_position: str, account_position: str) -> bool:
    doc_norm = _normalize_position(doc_position)
    acc_norm = _normalize_position(account_position)
    if not doc_norm or not acc_norm:
        return False
    return doc_norm == acc_norm


def validate_task_book_identity(
    doc_info: dict,
    account: TeacherAccountProfile,
) -> list[str]:
    """核对文档提取的基本信息与当前登录账号是否一致。"""
    mismatches: list[str] = []

    doc_employee_id = str(doc_info.get("employee_id") or "").strip()
    doc_teacher_name = str(doc_info.get("teacher_name") or "").strip()
    doc_position = str(doc_info.get("position") or "").strip()

    if not doc_employee_id:
        return ["未能从目标任务书中识别职工号，请确认文件完整、清晰且格式正确"]
    if not doc_teacher_name:
        return ["未能从目标任务书中识别教师姓名，请确认文件完整、清晰且格式正确"]
    if not doc_position:
        return ["未能从目标任务书中识别岗位信息，请确认文件完整、清晰且格式正确"]

    account_employee_id = str(account.employee_id).strip()
    account_teacher_name = str(account.teacher_name).strip()
    account_position = str(account.position).strip()

    if _normalize_token(doc_employee_id) != _normalize_token(account_employee_id):
        mismatches.append(f"职工号不一致（文档：{doc_employee_id}，当前账号：{account_employee_id}）")

    if _normalize_token(doc_teacher_name) != _normalize_token(account_teacher_name):
        mismatches.append(f"姓名不一致（文档：{doc_teacher_name}，当前账号：{account_teacher_name}）")

    if account_position and not _positions_match(doc_position, account_position):
        mismatches.append(f"岗位不一致（文档：{doc_position}，当前账号：{account_position}）")

    return mismatches


def format_identity_mismatch_message(mismatches: list[str]) -> str:
    lines = ["目标任务书基本信息与当前登录账号不符，暂未入库，请核对后重新上传：", *mismatches]
    return "\n".join(lines)
