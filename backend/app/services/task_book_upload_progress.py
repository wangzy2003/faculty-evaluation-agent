from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

PROGRESS_STAGES: dict[str, tuple[str, int]] = {
    "connecting": ("正在连接 WorkBuddy…", 10),
    "submitted": ("已提交 Agent 任务…", 20),
    "parsing": ("正在解析文档…", 45),
    "validating": ("正在合规校验…", 70),
    "validated": ("解析校验完成，等待 Agent 结束…", 85),
    "saving": ("正在写入数据库…", 90),
    "done": ("解析完成", 100),
}


def write_upload_progress(
    progress_path: Path | str,
    stage: str,
    message: str | None = None,
    percent: int | None = None,
) -> dict[str, Any]:
    path = Path(progress_path)
    if stage == "failed":
        payload = {
            "stage": "failed",
            "message": message or "目标任务书处理失败",
            "percent": 0,
            "updatedAt": int(time.time() * 1000),
        }
    else:
        default_message, default_percent = PROGRESS_STAGES.get(stage, (stage, 0))
        payload = {
            "stage": stage,
            "message": message or default_message,
            "percent": default_percent if percent is None else percent,
            "updatedAt": int(time.time() * 1000),
        }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def read_upload_progress(progress_path: Path | str) -> dict[str, Any] | None:
    path = Path(progress_path)
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
