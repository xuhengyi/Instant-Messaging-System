from datetime import datetime
from typing import Any

from django.utils.dateparse import parse_datetime

from common.http import APIError


def require_string(
    value: Any,
    field: str,
    *,
    min_length: int = 1,
    max_length: int | None = None,
    allow_blank: bool = False,
) -> str:
    if not isinstance(value, str):
        raise APIError(-1, f"Bad param [{field}]", 400)
    cleaned = value.strip()
    if not allow_blank and len(cleaned) < min_length:
        raise APIError(-1, f"Bad param [{field}]", 400)
    if max_length is not None and len(cleaned) > max_length:
        raise APIError(-1, f"Bad param [{field}]", 400)
    return cleaned


def optional_string(value: Any, field: str, *, max_length: int | None = None) -> str | None:
    if value is None:
        return None
    return require_string(value, field, min_length=0, max_length=max_length, allow_blank=True)


def require_int(value: Any, field: str, *, min_value: int | None = 1) -> int:
    if not isinstance(value, int):
        raise APIError(-1, f"Bad param [{field}]", 400)
    if min_value is not None and value < min_value:
        raise APIError(-1, f"Bad param [{field}]", 400)
    return value


def optional_int(value: Any, field: str, *, min_value: int | None = 1) -> int | None:
    if value is None:
        return None
    return require_int(value, field, min_value=min_value)


def require_bool(value: Any, field: str) -> bool:
    if not isinstance(value, bool):
        raise APIError(-1, f"Bad param [{field}]", 400)
    return value


def optional_bool(value: Any, field: str) -> bool | None:
    if value is None:
        return None
    return require_bool(value, field)


def require_int_list(value: Any, field: str) -> list[int]:
    if not isinstance(value, list):
        raise APIError(-1, f"Bad param [{field}]", 400)
    return [require_int(item, field) for item in value]


def parse_query_int(value: str | None, field: str, *, required: bool = True, min_value: int | None = 1) -> int | None:
    if value is None or value == "":
        if required:
            raise APIError(-1, f"Bad param [{field}]", 400)
        return None
    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise APIError(-1, f"Bad param [{field}]", 400) from exc
    if min_value is not None and parsed < min_value:
        raise APIError(-1, f"Bad param [{field}]", 400)
    return parsed


def parse_query_bool(value: str | None, field: str) -> bool | None:
    if value is None or value == "":
        return None
    lowered = value.lower()
    if lowered in {"1", "true", "yes"}:
        return True
    if lowered in {"0", "false", "no"}:
        return False
    raise APIError(-1, f"Bad param [{field}]", 400)


def parse_timestamp(value: str | None, field: str) -> datetime | None:
    if value is None or value == "":
        return None
    parsed = parse_datetime(value)
    if parsed is None:
        raise APIError(-1, f"Bad param [{field}]", 400)
    return parsed
