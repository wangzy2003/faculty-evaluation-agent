"""Tests for task book identity validation."""

from app.services.task_book_identity import (
    TeacherAccountProfile,
    format_identity_mismatch_message,
    validate_task_book_identity,
)


def test_validate_identity_success():
    doc = {
        "employee_id": "1246371949134",
        "teacher_name": "张三",
        "position": "副教授",
    }
    account = TeacherAccountProfile(
        employee_id="1246371949134",
        teacher_name="张三",
        position="副教授",
    )
    assert validate_task_book_identity(doc, account) == []


def test_validate_identity_mismatch():
    doc = {
        "employee_id": "999",
        "teacher_name": "李四",
        "position": "讲师",
    }
    account = TeacherAccountProfile(
        employee_id="1246371949134",
        teacher_name="张三",
        position="副教授",
    )
    mismatches = validate_task_book_identity(doc, account)
    assert len(mismatches) == 3
    message = format_identity_mismatch_message(mismatches)
    assert "暂未入库" in message
    assert "职工号不一致" in message
