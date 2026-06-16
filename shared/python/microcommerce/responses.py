from __future__ import annotations

from typing import Any
from uuid import uuid4


def api_success(data: Any, meta: dict[str, Any] | None = None, correlation_id: str | None = None) -> dict[str, Any]:
    return {
        "success": True,
        "data": data,
        "meta": meta or {},
        "correlation_id": correlation_id or str(uuid4()),
    }


def api_error(
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    correlation_id: str | None = None,
) -> dict[str, Any]:
    return {
        "success": False,
        "error": {"code": code, "message": message, "details": details or {}},
        "correlation_id": correlation_id or str(uuid4()),
    }
