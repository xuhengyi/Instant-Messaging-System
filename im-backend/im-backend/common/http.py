import json
import logging
from functools import wraps
from typing import Any, Callable, Iterable, Optional

from django.http import HttpRequest, JsonResponse

logger = logging.getLogger("enterprise_im.requests")


class APIError(Exception):
    def __init__(self, code: int, message: str, status: int = 400, extra: Optional[dict[str, Any]] = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.extra = extra or {}


def success(data: Optional[dict[str, Any]] = None, info: str = "Succeed", status: int = 200) -> JsonResponse:
    payload = {"code": 0, "info": info}
    if data:
        payload.update(data)
    return JsonResponse(payload, status=status)


def error(code: int, message: str, status: int = 400, extra: Optional[dict[str, Any]] = None) -> JsonResponse:
    payload = {"code": code, "info": message}
    if extra:
        payload.update(extra)
    return JsonResponse(payload, status=status)


def parse_json(request: HttpRequest) -> dict[str, Any]:
    if not request.body:
        return {}
    try:
        parsed = json.loads(request.body.decode("utf-8"))
    except json.JSONDecodeError as exc:
        raise APIError(-2, "Malformed JSON body", 400) from exc
    if not isinstance(parsed, dict):
        raise APIError(-2, "JSON body must be an object", 400)
    return parsed


def api_view(methods: Iterable[str]) -> Callable:
    allowed = tuple(methods)

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        def wrapped(request: HttpRequest, *args: Any, **kwargs: Any) -> JsonResponse:
            if request.method not in allowed:
                return error(-3, "Bad method", 405)
            try:
                return fn(request, *args, **kwargs)
            except APIError as exc:
                return error(exc.code, exc.message, exc.status, exc.extra)
            except Exception:
                logger.exception("Unhandled API error for %s %s", request.method, request.path)
                return error(-500, "Internal server error", 500)

        return wrapped

    return decorator
