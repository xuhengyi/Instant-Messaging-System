import json
from pathlib import Path
from typing import Any

from django.conf import settings
from django.utils import timezone


def write_audit_log(action: str, actor_user_id: int | None, target_type: str, target_id: Any, extra: dict | None = None) -> None:
    payload = {
        "timestamp": timezone.now().isoformat(),
        "action": action,
        "actorUserId": actor_user_id,
        "targetType": target_type,
        "targetId": target_id,
        "extra": extra or {},
    }
    audit_path = Path(getattr(settings, "AUDIT_LOG_PATH", settings.BASE_DIR / "audit.log"))
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=True) + "\n")
