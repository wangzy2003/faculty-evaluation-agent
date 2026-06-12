from typing import Any

from fastapi.responses import JSONResponse

from app.core.config import settings


def api_success(data: Any = None, msg: str = "ok") -> dict[str, Any]:
    return {"code": settings.api_success_code, "msg": msg, "data": data}


def api_fail(msg: str, code: str = "1001", status_code: int = 200) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"code": code, "msg": msg, "data": None})
