import time

from django.core.cache import cache

from common.auth import decode_token, read_bearer_token
from common.http import APIError


def _identifier_from_request(request) -> str:
    token_payload = decode_token(read_bearer_token(request.headers.get("Authorization")))
    if token_payload and token_payload.get("user_id"):
        return f"user:{token_payload['user_id']}"
    ip_address = request.META.get("HTTP_X_FORWARDED_FOR") or request.META.get("REMOTE_ADDR") or "anonymous"
    return f"ip:{ip_address.split(',')[0].strip()}"


def enforce_rate_limit(request, scope: str, limit: int, window_seconds: int) -> None:
    identifier = _identifier_from_request(request)
    cache_key = f"rate_limit:{scope}:{identifier}"
    now = int(time.time())
    attempts: list[int] = cache.get(cache_key, [])
    attempts = [attempt for attempt in attempts if attempt > now - window_seconds]
    if len(attempts) >= limit:
        raise APIError(9, "Too many requests", 429)
    attempts.append(now)
    cache.set(cache_key, attempts, timeout=window_seconds)
