from common.auth import require_user
from common.http import api_view, parse_json, success
from common.validators import parse_query_bool, parse_query_int
from common.rate_limit import enforce_rate_limit
from conversation.services import (
    add_members,
    create_self_join_request,
    create_join_request,
    create_group_conversation,
    discover_conversations,
    get_conversation_detail,
    list_conversations,
    list_join_requests,
    mark_conversation_read,
    post_notice,
    remove_member,
    respond_join_request,
    set_admin_role,
    transfer_owner,
    update_group_conversation,
    update_preferences,
)


@api_view(["GET"])
def conversation_list(request):
    user = require_user(request)
    include_archived = parse_query_bool(request.GET.get("includeArchived"), "includeArchived")
    return success({"conversations": list_conversations(user, include_archived, request.GET.get("q"))})


@api_view(["GET"])
def conversation_discover(request):
    enforce_rate_limit(request, "conversation_discover", limit=40, window_seconds=60)
    user = require_user(request)
    return success({"conversations": discover_conversations(user, request.GET.get("q"))})


@api_view(["GET"])
def conversation_detail(request):
    user = require_user(request)
    conversation_id = parse_query_int(request.GET.get("conversationId"), "conversationId")
    return success({"conversation": get_conversation_detail(user, conversation_id)})


@api_view(["POST"])
def conversation_create(request):
    enforce_rate_limit(request, "conversation_create", limit=10, window_seconds=60)
    user = require_user(request)
    payload = parse_json(request)
    if "members" in payload and "memberIds" not in payload:
        payload["memberIds"] = payload["members"]
    return success({"conversation": create_group_conversation(user, payload)})


@api_view(["POST"])
def conversation_update(request):
    enforce_rate_limit(request, "conversation_update", limit=20, window_seconds=60)
    user = require_user(request)
    return success({"conversation": update_group_conversation(user, parse_json(request))})


@api_view(["POST"])
def conversation_add_member(request):
    enforce_rate_limit(request, "conversation_add_member", limit=20, window_seconds=60)
    user = require_user(request)
    return success({"conversation": add_members(user, parse_json(request))})


@api_view(["POST"])
def conversation_remove_member(request):
    enforce_rate_limit(request, "conversation_remove_member", limit=20, window_seconds=60)
    user = require_user(request)
    return success({"conversation": remove_member(user, parse_json(request))})


@api_view(["POST"])
def conversation_preferences(request):
    user = require_user(request)
    return success({"conversation": update_preferences(user, parse_json(request))})


@api_view(["POST"])
def conversation_mark_read(request):
    user = require_user(request)
    return success({"conversation": mark_conversation_read(user, parse_json(request))})


@api_view(["POST"])
def conversation_invite(request):
    enforce_rate_limit(request, "conversation_invite", limit=20, window_seconds=60)
    user = require_user(request)
    payload = parse_json(request)
    try:
        conversation = add_members(
            user,
            {
                "conversationId": payload.get("conversationId"),
                "memberIds": [payload.get("inviteUserId")],
            },
        )
        return success({"mode": "invite", "conversation": conversation})
    except Exception as exc:
        from common.http import APIError
        if not isinstance(exc, APIError) or exc.status != 403:
            raise
    return success(
        {
            "mode": "request",
            **create_join_request(
                user,
                {
                    "conversationId": payload.get("conversationId"),
                    "targetUserId": payload.get("inviteUserId"),
                    "note": payload.get("note"),
                },
            ),
        }
    )


@api_view(["POST"])
def conversation_quit(request):
    user = require_user(request)
    payload = parse_json(request)
    return success({
        "conversation": remove_member(
            user,
            {
                "conversationId": payload.get("conversationId"),
                "memberId": user.user_id,
            },
        )
    })


@api_view(["POST"])
def conversation_owner(request):
    enforce_rate_limit(request, "conversation_owner", limit=10, window_seconds=60)
    user = require_user(request)
    payload = parse_json(request)
    return success({"conversation": transfer_owner(user, payload)})


@api_view(["POST"])
def conversation_admin(request):
    enforce_rate_limit(request, "conversation_admin", limit=20, window_seconds=60)
    user = require_user(request)
    payload = parse_json(request)
    return success({"conversation": set_admin_role(user, payload)})


@api_view(["POST"])
def conversation_remove(request):
    user = require_user(request)
    payload = parse_json(request)
    return success({
        "conversation": remove_member(
            user,
            {
                "conversationId": payload.get("conversationId"),
                "memberId": payload.get("removeUserId"),
            },
        )
    })


@api_view(["POST"])
def conversation_notice(request):
    enforce_rate_limit(request, "conversation_notice", limit=20, window_seconds=60)
    user = require_user(request)
    return success({"conversation": post_notice(user, parse_json(request))})


@api_view(["POST"])
def conversation_request_create(request):
    enforce_rate_limit(request, "conversation_request_create", limit=20, window_seconds=60)
    user = require_user(request)
    return success(create_self_join_request(user, parse_json(request)))


@api_view(["GET"])
def conversation_requests(request):
    user = require_user(request)
    conversation_id = parse_query_int(request.GET.get("conversationId"), "conversationId")
    return success({"requests": list_join_requests(user, conversation_id)})


@api_view(["POST"])
def conversation_accept(request):
    enforce_rate_limit(request, "conversation_request_respond", limit=20, window_seconds=60)
    user = require_user(request)
    return success(respond_join_request(user, parse_json(request)))
