import base64
import hashlib
import hmac
import json
import time
from typing import Any

from django.conf import settings

from common.http import APIError


ALT_CHARS = b"-_"


def _b64url_encode(raw: bytes) -> str:
    return base64.b64encode(raw, altchars=ALT_CHARS).decode("utf-8").rstrip("=")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.b64decode((raw + padding).encode("utf-8"), altchars=ALT_CHARS)


def issue_token(user_id: int) -> str:
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps(
            {
                "iat": int(time.time()),
                "exp": int(time.time()) + settings.TOKEN_TTL_SECONDS,
                "data": {"user_id": user_id},
            },
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signature_raw = f"{header}.{payload}".encode("utf-8")
    signature = hmac.new(settings.SECRET_KEY.encode("utf-8"), signature_raw, digestmod=hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64url_encode(signature)}"


def decode_token(token: str | None) -> dict[str, Any] | None:
    if not token:
        return None
    try:
        header, payload, signature = token.split(".")
        signature_raw = f"{header}.{payload}".encode("utf-8")
        expected = hmac.new(settings.SECRET_KEY.encode("utf-8"), signature_raw, digestmod=hashlib.sha256).digest()
        if not hmac.compare_digest(_b64url_encode(expected), signature):
            return None
        payload_data = json.loads(_b64url_decode(payload).decode("utf-8"))
    except Exception:
        return None
    if payload_data.get("exp", 0) < int(time.time()):
        return None
    return payload_data.get("data")


def read_bearer_token(token: str | None) -> str | None:
    if not token:
        return None
    if token.lower().startswith("bearer "):
        return token.split(" ", 1)[1].strip()
    return token.strip()


def require_user(request) -> Any:
    from user.models import User

    payload = decode_token(read_bearer_token(request.headers.get("Authorization")))
    if payload is None:
        raise APIError(2, "Invalid or expired JWT", 401)
    user = User.objects.filter(user_id=payload.get("user_id"), is_active=True).first()
    if user is None:
        raise APIError(2, "Invalid or expired JWT", 401)
    request.current_user = user
    return user


def require_same_user(request, user_id: int):
    current_user = require_user(request)
    if current_user.user_id != user_id:
        raise APIError(3, "Forbidden", 403)
    return current_user
