#!/usr/bin/env python3
"""WorkBuddy Agent 编排入口：解析 → 合规校验 → MySQL 入库，并输出 manifest.json。"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import time
from pathlib import Path


def _load_parse_module(script_path: str):
    path = Path(script_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"未找到 parse-task-book 脚本: {path}")

    spec = importlib.util.spec_from_file_location("workbuddy_parse_task_book", path)
    if spec is None or spec.loader is None:
        raise ImportError(f"无法加载 parse-task-book 脚本: {path}")

    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _write_manifest(manifest_path: Path, payload: dict) -> None:
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_progress(progress_path: Path | None, stage: str, message: str, percent: int) -> None:
    if progress_path is None:
        return
    payload = {
        "stage": stage,
        "message": message,
        "percent": percent,
        "updatedAt": int(time.time() * 1000),
    }
    progress_path.parent.mkdir(parents=True, exist_ok=True)
    progress_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def run_pipeline(
    file_path: str,
    parse_script: str,
    account: dict,
    db_config: dict,
    parse_output_json: Path,
    manifest_json: Path,
    progress_json: Path | None = None,
    skip_mysql_write: bool = False,
) -> dict:
    _write_progress(progress_json, "parsing", "正在解析文档…", 45)

    module = _load_parse_module(parse_script)

    if not hasattr(module, "parse_task_book"):
        raise RuntimeError("parse-task-book 脚本缺少 parse_task_book 函数")

    result = module.parse_task_book(file_path)
    parse_output_json.parent.mkdir(parents=True, exist_ok=True)
    parse_output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    _write_progress(progress_json, "validating", "正在合规校验…", 70)

    validate_fn = getattr(module, "validate_task_book_compliance_from_result", None)
    if validate_fn is None:
        raise RuntimeError("parse-task-book 脚本缺少 validate_task_book_compliance_from_result 函数")

    compliance_errors = validate_fn(result, account)
    if compliance_errors:
        format_fn = getattr(module, "format_compliance_errors", None)
        message = format_fn(compliance_errors) if format_fn else "\n".join(compliance_errors)
        manifest = {
            "status": "compliance_failed",
            "compliance_errors": compliance_errors,
            "message": message,
            "parse_json_path": str(parse_output_json),
            "db_written": False,
        }
        _write_manifest(manifest_json, manifest)
        _write_progress(progress_json, "failed", message, 0)
        return manifest

    basic_info = result.setdefault("basic_info", {})
    basic_info["employee_id"] = account.get("employee_id") or basic_info.get("employee_id", "")
    if not basic_info.get("teacher_name"):
        basic_info["teacher_name"] = account.get("teacher_name", "")
    if not basic_info.get("position") and account.get("position"):
        basic_info["position"] = account.get("position", "")

    if skip_mysql_write:
        _write_progress(progress_json, "validated", "解析校验完成，等待 Agent 结束…", 85)
        manifest = {
            "status": "validated",
            "parse_json_path": str(parse_output_json),
            "db_written": False,
            "employee_id": basic_info.get("employee_id", ""),
        }
        _write_manifest(manifest_json, manifest)
        return manifest

    _write_progress(progress_json, "saving", "正在写入数据库…", 90)

    if not hasattr(module, "write_to_mysql"):
        raise RuntimeError("parse-task-book 脚本缺少 write_to_mysql 函数")

    ok, row_id = module.write_to_mysql(result, db_config)
    if not ok:
        manifest = {
            "status": "error",
            "message": "目标任务书解析成功，但写入数据库失败",
            "parse_json_path": str(parse_output_json),
            "db_written": False,
        }
        _write_manifest(manifest_json, manifest)
        _write_progress(progress_json, "failed", manifest["message"], 0)
        return manifest

    manifest = {
        "status": "success",
        "parse_json_path": str(parse_output_json),
        "db_written": True,
        "employee_id": basic_info.get("employee_id", ""),
        "row_id": row_id,
    }
    _write_manifest(manifest_json, manifest)
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="目标任务书 WorkBuddy 上传编排：解析 + 合规 + 入库")
    parser.add_argument("--file", required=True, help="目标任务书绝对路径")
    parser.add_argument("--parse-task-book-script", required=True, help="parse_task_book.py 绝对路径")
    parser.add_argument("--account-json", required=True, help="登录账号 JSON 文件路径")
    parser.add_argument("--db-config-json", required=True, help="MySQL 连接 JSON 文件路径")
    parser.add_argument("--parse-output-json", required=True, help="解析结果 JSON 输出路径")
    parser.add_argument("--manifest-json", required=True, help="编排结果 manifest 输出路径")
    parser.add_argument("--progress-json", default="", help="进度 JSON 输出路径")
    parser.add_argument(
        "--skip-mysql-write",
        action="store_true",
        help="仅解析+合规校验，跳过 MySQL 入库（由调用方 backend 写入）",
    )
    args = parser.parse_args()

    manifest_path = Path(args.manifest_json).resolve()
    progress_path = Path(args.progress_json).resolve() if args.progress_json else None

    try:
        account = _read_json(Path(args.account_json))
        db_config = _read_json(Path(args.db_config_json))
        manifest = run_pipeline(
            file_path=str(Path(args.file).resolve()),
            parse_script=args.parse_task_book_script,
            account=account,
            db_config=db_config,
            parse_output_json=Path(args.parse_output_json).resolve(),
            manifest_json=manifest_path,
            progress_json=progress_path,
            skip_mysql_write=args.skip_mysql_write,
        )
        print(json.dumps(manifest, ensure_ascii=False))
        return 0 if manifest.get("status") in {"success", "compliance_failed"} else 1
    except Exception as exc:
        _write_manifest(
            manifest_path,
            {
                "status": "error",
                "message": str(exc),
                "db_written": False,
            },
        )
        _write_progress(progress_path, "failed", str(exc), 0)
        print(str(exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
