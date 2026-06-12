from __future__ import annotations

import json
import re
import threading
import time
import uuid
from pathlib import Path
from typing import Any
from uuid import uuid4

import httpx

from app.core.config import settings
from app.services.task_book_upload_progress import write_upload_progress
from app.services.workbuddy_task_book_service import WorkBuddyTaskBookError


def _sessions_dir() -> Path:
    return Path.home() / ".workbuddy" / "sessions"


_DISCOVERY_MAX_CANDIDATES = 5
_HEALTH_TIMEOUT_SECONDS = 1.5
_STALE_HEARTBEAT_MS = 5 * 60 * 1000


def discover_workbuddy_base_url() -> str | None:
    """从配置或本地 sessions 注册表发现 WorkBuddy HTTP API 地址。"""
    configured = (settings.workbuddy_api_base_url or "").strip().rstrip("/")
    if configured:
        if _health_ok(configured):
            return configured
        raise WorkBuddyTaskBookError(
            f"WorkBuddy API 不可达：{configured}，请确认 WorkBuddy 已启动并开启 HTTP 服务"
        )

    candidates: list[tuple[int, str]] = []
    seen_endpoints: set[str] = set()
    sessions_path = _sessions_dir()
    now_ms = int(time.time() * 1000)

    if sessions_path.is_dir():
        for file in sessions_path.glob("*.json"):
            try:
                payload = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            endpoint = str(payload.get("endpoint") or payload.get("url") or "").strip().rstrip("/")
            if not endpoint or endpoint in seen_endpoints:
                continue

            heartbeat = int(payload.get("lastHeartbeat") or payload.get("updatedAt") or 0)
            if heartbeat and now_ms - heartbeat > _STALE_HEARTBEAT_MS:
                continue

            seen_endpoints.add(endpoint)
            updated_at = int(payload.get("updatedAt") or payload.get("lastHeartbeat") or 0)
            candidates.append((updated_at, endpoint))

    for _, endpoint in sorted(candidates, reverse=True)[:_DISCOVERY_MAX_CANDIDATES]:
        if _health_ok(endpoint):
            return endpoint

    return None


def _health_ok(base_url: str) -> bool:
    try:
        with httpx.Client(timeout=_HEALTH_TIMEOUT_SECONDS) as client:
            response = client.get(f"{base_url}/api/v1/health")
            return response.status_code == 200
    except httpx.HTTPError:
        return False


def _pipeline_script_path() -> Path:
    return Path(__file__).resolve().parents[2] / "scripts" / "workbuddy_task_book_pipeline.py"


def _prepare_run_artifacts(account: dict, db_config: dict, progress_path: Path | None = None) -> dict[str, str]:
    run_dir = Path(settings.upload_dir) / "workbuddy-runs" / uuid4().hex
    run_dir.mkdir(parents=True, exist_ok=True)

    account_json = run_dir / "account.json"
    db_config_json = run_dir / "db.json"
    parse_json = run_dir / "parse.json"
    manifest_json = run_dir / "manifest.json"
    progress_json = Path(progress_path) if progress_path else run_dir / "progress.json"

    account_json.write_text(json.dumps(account, ensure_ascii=False, indent=2), encoding="utf-8")
    db_config_json.write_text(json.dumps(db_config, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "run_dir": str(run_dir),
        "account_json": str(account_json),
        "db_config_json": str(db_config_json),
        "parse_json": str(parse_json),
        "manifest_json": str(manifest_json),
        "progress_json": str(progress_json),
    }


def _build_upload_pipeline_prompt(file_path: str, account: dict, artifacts: dict[str, str]) -> str:
    script_path = Path(settings.workbuddy_parse_task_book_script).expanduser().resolve()
    pipeline_path = _pipeline_script_path().resolve()
    skill = settings.workbuddy_skill_name

    account_lines = "\n".join(
        f"- {key}：{value}" for key, value in account.items() if value
    )

    return (
        f"请使用 {skill} skill，完成目标任务书的**解析 + 合规校验**（MySQL 入库由 HR 后端自动完成）。\n\n"
        f"目标任务书绝对路径：{Path(file_path).resolve()}\n\n"
        f"当前登录教师账号：\n{account_lines}\n\n"
        "你必须使用本机已安装 parse-task-book 依赖的 Python，执行以下编排脚本"
        "（不可跳过、不可拆步、不可由 HR 后端代跑解析/校验）：\n"
        f'python "{pipeline_path}" '
        f'--file "{Path(file_path).resolve()}" '
        f'--parse-task-book-script "{script_path}" '
        f'--account-json "{artifacts["account_json"]}" '
        f'--db-config-json "{artifacts["db_config_json"]}" '
        f'--parse-output-json "{artifacts["parse_json"]}" '
        f'--manifest-json "{artifacts["manifest_json"]}" '
        f'--progress-json "{artifacts["progress_json"]}" '
        f'--skip-mysql-write\n\n'
        "脚本职责：\n"
        "1. 调用 parse-task-book 解析文档\n"
        "2. 调用 validate_task_book_compliance_from_result 做合规校验（含账号一致性）\n"
        "3. 合规通过后生成 parse.json 与 manifest.json（status=validated，入库由 HR 后端完成）\n"
        "4. 无论成功或合规失败，都必须生成 manifest.json\n\n"
        "要求：\n"
        "1. 合规失败时不得入库\n"
        "2. 入库主键必须使用登录账号职工号\n"
        "3. 完成后读取 manifest.json 并回复其中的 status 字段\n"
        "4. 若 status=compliance_failed，回复完整 message 内容"
    )


def _extract_json_from_text(text: str) -> dict | None:
    if not text:
        return None

    fenced = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text, re.IGNORECASE)
    if fenced:
        try:
            return json.loads(fenced.group(1))
        except json.JSONDecodeError:
            pass

    for match in re.finditer(r"\{[\s\S]*\}", text):
        try:
            payload = json.loads(match.group(0))
            if isinstance(payload, dict) and ("status" in payload or "basic_info" in payload):
                return payload
        except json.JSONDecodeError:
            continue
    return None


def _collect_sse_payloads(response: httpx.Response) -> list[Any]:
    payloads: list[Any] = []
    for raw_line in response.iter_lines():
        if not raw_line:
            continue
        line = raw_line.decode("utf-8", errors="ignore") if isinstance(raw_line, bytes) else raw_line
        if not line.startswith("data:"):
            continue
        data_text = line[5:].strip()
        if not data_text or data_text == "[DONE]":
            continue
        try:
            payloads.append(json.loads(data_text))
        except json.JSONDecodeError:
            payloads.append(data_text)
    return payloads


def _payload_to_text(payloads: list[Any]) -> str:
    chunks: list[str] = []
    for item in payloads:
        if isinstance(item, str):
            chunks.append(item)
            continue
        if not isinstance(item, dict):
            continue
        for key in ("text", "content", "message", "delta", "output", "result"):
            value = item.get(key)
            if isinstance(value, str):
                chunks.append(value)
        data = item.get("data")
        if isinstance(data, dict):
            for key in ("text", "content", "message"):
                value = data.get(key)
                if isinstance(value, str):
                    chunks.append(value)
    return "".join(chunks)


def _wait_run(base_url: str, run_id: str, timeout_seconds: int) -> tuple[str, list[Any]]:
    deadline = time.time() + timeout_seconds
    status = "accepted"
    stream_payloads: list[Any] = []
    stream_errors: list[Exception] = []

    def consume_stream() -> None:
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                with client.stream("GET", f"{base_url}/api/v1/runs/{run_id}/stream") as stream_response:
                    stream_response.raise_for_status()
                    stream_payloads.extend(_collect_sse_payloads(stream_response))
        except Exception as exc:
            stream_errors.append(exc)

    stream_thread = threading.Thread(target=consume_stream, daemon=True)
    stream_thread.start()

    with httpx.Client(timeout=30.0) as client:
        while time.time() < deadline:
            status_response = client.get(f"{base_url}/api/v1/runs/{run_id}")
            if status_response.status_code == 200:
                body = status_response.json()
                data = body.get("data") if isinstance(body, dict) else body
                if isinstance(data, dict):
                    status = str(data.get("status") or status)
                    if status in {"completed", "failed", "cancelled", "error"}:
                        break
            time.sleep(1.5)

    stream_thread.join(timeout=min(30, max(5, timeout_seconds // 10)))

    if stream_errors and not stream_payloads:
        raise WorkBuddyTaskBookError(f"WorkBuddy AI 流式响应失败：{stream_errors[0]}")

    if status in {"failed", "cancelled", "error"}:
        raise WorkBuddyTaskBookError(f"WorkBuddy AI 处理失败，运行状态：{status}")

    return _payload_to_text(stream_payloads), stream_payloads


def _read_manifest(manifest_path: Path, response_text: str) -> dict:
    if manifest_path.is_file():
        try:
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise WorkBuddyTaskBookError(f"WorkBuddy manifest 无法解析：{exc}") from exc

    extracted = _extract_json_from_text(response_text)
    if extracted and extracted.get("status"):
        manifest_path.write_text(json.dumps(extracted, ensure_ascii=False, indent=2), encoding="utf-8")
        return extracted

    raise WorkBuddyTaskBookError(
        "WorkBuddy Agent 已完成运行，但未生成 manifest.json。"
        "请确认 Agent 已执行 workbuddy_task_book_pipeline.py 编排脚本。"
    )


def _raise_from_manifest(manifest: dict) -> None:
    status = str(manifest.get("status") or "")
    if status in {"success", "validated"}:
        return
    if status == "compliance_failed":
        message = str(manifest.get("message") or "")
        if not message:
            errors = manifest.get("compliance_errors") or []
            message = "目标任务书未通过合规校验，暂未入库：\n" + "\n".join(str(e) for e in errors)
        raise WorkBuddyTaskBookError(message)
    raise WorkBuddyTaskBookError(str(manifest.get("message") or "WorkBuddy 目标任务书处理失败"))


def _build_run_request_body(prompt: str) -> dict:
    """WorkBuddy 4.x 要求 generic message 格式（id + type + text）。"""
    return {
        "id": str(uuid.uuid4()),
        "type": "text",
        "text": prompt,
        "sender": {"id": "hr-backend", "name": "HR Backend"},
    }


def _parse_workbuddy_http_error(response: httpx.Response) -> str:
    try:
        body = response.json()
        if isinstance(body, dict):
            error = body.get("error")
            if isinstance(error, dict):
                code = error.get("code") or ""
                message = error.get("message") or ""
                if message:
                    return f"WorkBuddy API 错误 ({code}): {message}" if code else f"WorkBuddy API 错误: {message}"
    except (json.JSONDecodeError, ValueError):
        pass
    return f"WorkBuddy API 请求失败: HTTP {response.status_code}"


def _invoke_workbuddy_run(prompt: str, timeout: int, progress_path: Path | None = None) -> str:
    if progress_path:
        write_upload_progress(progress_path, "connecting")

    base_url = discover_workbuddy_base_url()
    if not base_url:
        raise WorkBuddyTaskBookError(
            "未检测到可用的 WorkBuddy 在线服务。请先打开 WorkBuddy 桌面应用，"
            "或配置 WORKBUDDY_API_BASE_URL"
        )

    with httpx.Client(timeout=30.0) as client:
        create_response = client.post(
            f"{base_url}/api/v1/runs",
            json=_build_run_request_body(prompt),
            headers={
                "X-Codebuddy-Run-Timeout": str(timeout * 1000),
            },
        )
        if create_response.status_code >= 400:
            raise WorkBuddyTaskBookError(_parse_workbuddy_http_error(create_response))
        body = create_response.json()
        data = body.get("data") if isinstance(body, dict) else body
        run_id = data.get("runId") if isinstance(data, dict) else None
        if not run_id:
            raise WorkBuddyTaskBookError("WorkBuddy 未返回 runId，无法跟踪 AI 任务")

    if progress_path:
        write_upload_progress(progress_path, "submitted")

    response_text, _ = _wait_run(base_url, run_id, timeout)
    return response_text


def process_task_book_via_workbuddy_ai(
    file_path: str,
    account: dict,
    db_config: dict,
    progress_path: Path | None = None,
) -> dict:
    """通过 WorkBuddy Agent 完成：解析 → 合规校验；MySQL 入库由 HR 后端完成。"""
    from app.services.workbuddy_task_book_service import save_task_book_to_mysql

    pipeline_path = _pipeline_script_path()
    if not pipeline_path.is_file():
        raise WorkBuddyTaskBookError(f"未找到 WorkBuddy 编排脚本: {pipeline_path}")

    progress = Path(progress_path) if progress_path else None
    artifacts = _prepare_run_artifacts(account, db_config, progress)
    prompt = _build_upload_pipeline_prompt(file_path, account, artifacts)
    timeout = settings.workbuddy_parse_timeout_seconds

    response_text = _invoke_workbuddy_run(prompt, timeout, progress)
    manifest = _read_manifest(Path(artifacts["manifest_json"]), response_text)
    _raise_from_manifest(manifest)

    if not manifest.get("db_written"):
        parse_json_path = Path(str(manifest.get("parse_json_path") or artifacts["parse_json"]))
        if not parse_json_path.is_file():
            raise WorkBuddyTaskBookError("合规校验已通过，但未找到解析结果文件，无法入库")

        if progress:
            write_upload_progress(progress, "saving")

        result = json.loads(parse_json_path.read_text(encoding="utf-8"))
        ok, row_id = save_task_book_to_mysql(result, db_config)
        if not ok:
            raise WorkBuddyTaskBookError("目标任务书解析成功，但写入数据库失败")

        manifest["db_written"] = True
        manifest["status"] = "success"
        manifest["row_id"] = row_id
        Path(artifacts["manifest_json"]).write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    manifest.setdefault("_meta", {})
    if isinstance(manifest["_meta"], dict):
        manifest["_meta"]["parse_engine"] = "workbuddy_ai_pipeline"
    return manifest
