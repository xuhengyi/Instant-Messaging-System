from django.contrib.auth.hashers import check_password, make_password
from django.db.models import Q

from common.audit import write_audit_log
from common.auth import issue_token
from common.http import APIError
from common.validators import optional_string, require_string
from user.models import User


def register_user(payload: dict) -> dict:
    username = require_string(payload.get("username"), "username", max_length=40)
    password = require_string(payload.get("password"), "password", max_length=128)
    display_name = optional_string(payload.get("displayName"), "displayName", max_length=80)

    if User.objects.filter(user_name=username).exists():
        raise APIError(5, "Username already exists", 409)

    user = User.objects.create(
        user_name=username,
        display_name=display_name or username,
        password=make_password(password),
        email=optional_string(payload.get("email"), "email", max_length=254) or "",
    )
    return {
        "token": issue_token(user.user_id),
        "user_id": user.user_id,
        "user": user.serialize_profile(),
    }


def login_user(payload: dict) -> dict:
    username = require_string(payload.get("username"), "username", max_length=40)
    password = require_string(payload.get("password"), "password", max_length=128)

    user = User.objects.filter(user_name=username, is_active=True).first()
    if user is None or not check_password(password, user.password):
        raise APIError(2, "Wrong username or password", 401)

    user.touch_last_active()
    return {
        "token": issue_token(user.user_id),
        "user_id": user.user_id,
        "user": user.serialize_profile(),
    }


def update_profile(user: User, payload: dict) -> dict:
    editable_fields = {
        "displayName": ("display_name", 80),
        "email": ("email", 254),
        "phone": ("phone", 32),
        "title": ("title", 80),
        "department": ("department", 80),
        "bio": ("bio", 1000),
        "statusMessage": ("status_message", 120),
        "avatarUrl": ("avatar_url", 500),
    }

    for payload_key, (field_name, max_length) in editable_fields.items():
        if payload_key in payload:
            setattr(
                user,
                field_name,
                optional_string(payload.get(payload_key), payload_key, max_length=max_length) or "",
            )

    if "newPassword" in payload:
        current_password = require_string(payload.get("currentPassword"), "currentPassword", max_length=128)
        if not check_password(current_password, user.password):
            raise APIError(2, "Wrong password", 401)
        new_password = require_string(payload.get("newPassword"), "newPassword", max_length=128)
        user.password = make_password(new_password)

    user.save()
    write_audit_log("user.profile.update", user.user_id, "user", user.user_id, {"fields": sorted(payload.keys())})
    return user.serialize_profile()


def search_directory(user: User, query: str | None) -> list[dict]:
    queryset = User.objects.filter(is_active=True).exclude(user_id=user.user_id)
    if query:
        keyword = query.strip()
        if keyword:
            queryset = queryset.filter(Q(user_name__icontains=keyword) | Q(display_name__icontains=keyword))
    return [candidate.serialize_summary() for candidate in queryset.order_by("display_name")[:20]]


def rename_user(user: User, new_name: str) -> dict:
    username = require_string(new_name, "newname", max_length=40)
    if User.objects.filter(user_name=username).exclude(user_id=user.user_id).exists():
        raise APIError(5, "Username already exists", 409)
    user.user_name = username
    user.save(update_fields=["user_name"])
    write_audit_log("user.rename", user.user_id, "user", user.user_id, {"newName": username})
    return user.serialize_profile()
