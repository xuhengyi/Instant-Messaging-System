from django.contrib.auth.hashers import check_password

from common.auth import require_user
from common.audit import write_audit_log
from common.http import api_view, success
from common.rate_limit import enforce_rate_limit
from common.validators import require_string
from user.services import login_user, register_user, rename_user, search_directory, update_profile


@api_view(["GET"])
def startup(_request):
    return success({"service": "user"})


@api_view(["POST"])
def register(request):
    from common.http import parse_json

    enforce_rate_limit(request, "user_register", limit=10, window_seconds=300)
    return success(register_user(parse_json(request)))


@api_view(["POST"])
def login(request):
    from common.http import parse_json

    enforce_rate_limit(request, "user_login", limit=20, window_seconds=300)
    return success(login_user(parse_json(request)))


@api_view(["GET"])
def profile(request):
    user = require_user(request)
    return success({"user": user.serialize_profile()})


@api_view(["POST"])
def profile_update(request):
    from common.http import parse_json

    enforce_rate_limit(request, "user_profile_update", limit=20, window_seconds=300)
    user = require_user(request)
    return success({"user": update_profile(user, parse_json(request))})


@api_view(["GET"])
def directory(request):
    enforce_rate_limit(request, "user_directory", limit=40, window_seconds=60)
    user = require_user(request)
    return success({"users": search_directory(user, request.GET.get("q"))})


@api_view(["GET"])
def user_info(request):
    user_id = request.GET.get("user_id")
    if user_id:
        from common.validators import parse_query_int
        from user.models import User

        target = User.objects.filter(user_id=parse_query_int(user_id, "user_id"), is_active=True).first()
        if target is None:
            from common.http import APIError

            raise APIError(-4, "User not found", 404)
        return success({"username": target.user_name, "avatar": target.avatar_url})

    user = require_user(request)
    return success({"username": user.user_name, "avatar": user.avatar_url})


@api_view(["GET"])
def user_private(request):
    user = require_user(request)
    return success({"email": user.email, "phone": user.phone})


@api_view(["POST"])
def user_edit(request):
    from common.http import parse_json

    enforce_rate_limit(request, "user_edit", limit=20, window_seconds=300)
    user = require_user(request)
    payload = parse_json(request)
    modified = payload.get("modified", {})
    if not isinstance(modified, dict):
        from common.http import APIError

        raise APIError(-1, "Bad param [modified]", 400)

    profile_payload = {}
    if "email" in modified:
        profile_payload["email"] = modified["email"]
    if "phone" in modified:
        profile_payload["phone"] = modified["phone"]
    if "password" in modified:
        profile_payload["newPassword"] = modified["password"]
    if payload.get("password"):
        profile_payload["currentPassword"] = payload["password"]
    return success({"user": update_profile(user, profile_payload)})


@api_view(["POST"])
def user_rename(request):
    from common.http import parse_json

    enforce_rate_limit(request, "user_rename", limit=10, window_seconds=300)
    user = require_user(request)
    payload = parse_json(request)
    return success({"user": rename_user(user, payload.get("newname"))})


@api_view(["DELETE"])
def logout(request):
    require_user(request)
    return success()


@api_view(["DELETE"])
def user_delete(request):
    from common.http import parse_json, APIError

    user = require_user(request)
    payload = parse_json(request)
    current_password = require_string(payload.get("currentPassword"), "currentPassword", max_length=128)
    if not check_password(current_password, user.password):
        raise APIError(2, "Wrong password", 401)
    user.is_active = False
    user.save(update_fields=["is_active"])
    write_audit_log("user.delete", user.user_id, "user", user.user_id, {})
    return success()
