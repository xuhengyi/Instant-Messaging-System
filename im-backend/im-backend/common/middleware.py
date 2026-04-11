import json
import logging
import time
import uuid

from common.auth import decode_token, read_bearer_token
from common.metrics import increment, observe


logger = logging.getLogger("enterprise_im.requests")


class RequestContextMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        request.started_at = time.perf_counter()
        return self.get_response(request)


class StructuredLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        duration_ms = (time.perf_counter() - getattr(request, "started_at", time.perf_counter())) * 1000
        token_payload = decode_token(read_bearer_token(request.headers.get("Authorization")))
        user_id = token_payload.get("user_id") if token_payload else None

        metric_path = request.path.strip("/").replace("/", ".") or "root"
        increment("http", "requests", metric_path, str(response.status_code))
        observe(duration_ms, "http", "latency", metric_path)

        if metric_path == "user.login":
            increment("auth", "login", "success" if response.status_code == 200 else "failure")
        if metric_path == "conversation.list":
            observe(duration_ms, "conversation", "list", "latency")
        if metric_path == "message.send":
            observe(duration_ms, "message", "send", "latency")
            increment("message", "send", "success" if response.status_code == 200 else "failure")
        if response.status_code >= 400:
            increment("http", "errors", metric_path)

        logger.info(
            json.dumps(
                {
                    "requestId": request.request_id,
                    "method": request.method,
                    "path": request.path,
                    "status": response.status_code,
                    "durationMs": round(duration_ms, 2),
                    "userId": user_id,
                },
                ensure_ascii=True,
            )
        )
        response["X-Request-ID"] = request.request_id
        return response
