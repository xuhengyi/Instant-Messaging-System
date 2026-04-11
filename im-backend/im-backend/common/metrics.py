import threading
from collections import Counter, defaultdict, deque
from statistics import quantiles
from typing import Iterable


_LOCK = threading.Lock()
_COUNTERS: Counter[str] = Counter()
_LATENCIES: dict[str, deque[float]] = defaultdict(lambda: deque(maxlen=500))


def _normalize_metric_name(parts: Iterable[str]) -> str:
    return ".".join(str(part).replace("/", "_").strip("_") for part in parts if part)


def increment(*parts: str, value: int = 1) -> None:
    key = _normalize_metric_name(parts)
    with _LOCK:
        _COUNTERS[key] += value


def observe(latency_ms: float, *parts: str) -> None:
    key = _normalize_metric_name(parts)
    with _LOCK:
        _LATENCIES[key].append(float(latency_ms))


def _p95(values: list[float]) -> float | None:
    if not values:
        return None
    if len(values) == 1:
        return round(values[0], 2)
    return round(quantiles(values, n=100, method="inclusive")[94], 2)


def snapshot_metrics() -> dict:
    with _LOCK:
        counters = dict(sorted(_COUNTERS.items()))
        latencies = {
            key: {
                "count": len(values),
                "p95Ms": _p95(list(values)),
                "latestMs": round(values[-1], 2) if values else None,
            }
            for key, values in sorted(_LATENCIES.items())
        }
    return {
        "counters": counters,
        "latencies": latencies,
    }
