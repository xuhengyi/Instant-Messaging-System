from common.auth import require_user
from common.http import api_view, parse_json, success
from common.validators import parse_query_int
from common.rate_limit import enforce_rate_limit
from friend.models import Friend
from user.models import User
from friend.services import delete_contact, list_contacts, list_requests, respond_request, send_request, update_contact


@api_view(["GET"])
def startup(_request):
    return success({"service": "friend"})


@api_view(["GET"])
def friend_list(request):
    user = require_user(request)
    return success({"contacts": list_contacts(user)})


@api_view(["GET"])
def requests(request):
    user = require_user(request)
    request_payload = list_requests(user)
    return success({
        **request_payload,
        "requests": [
            {
                "user_id": item["sender"]["userId"],
                "username": item["sender"]["username"],
                "avatar": item["sender"]["avatar"],
            }
            for item in request_payload["received"]
        ],
    })


@api_view(["POST"])
def request_send(request):
    enforce_rate_limit(request, "friend_request_send", limit=20, window_seconds=60)
    user = require_user(request)
    return success(send_request(user, parse_json(request)))


@api_view(["POST"])
def request_respond(request):
    enforce_rate_limit(request, "friend_request_respond", limit=20, window_seconds=60)
    user = require_user(request)
    return success(respond_request(user, parse_json(request)))


@api_view(["POST"])
def contact_update(request):
    enforce_rate_limit(request, "friend_contact_update", limit=20, window_seconds=60)
    user = require_user(request)
    return success({"contact": update_contact(user, parse_json(request))})


@api_view(["GET"])
def search_user(request):
    enforce_rate_limit(request, "friend_search", limit=40, window_seconds=60)
    query = request.GET.get("username", "").strip()
    queryset = User.objects.filter(is_active=True)
    if query:
        queryset = queryset.filter(user_name__icontains=query)
    return success({
        "users": [candidate.serialize_summary() for candidate in queryset.order_by("user_name")[:20]],
    })


@api_view(["POST"])
def friend_operate(request):
    user = require_user(request)
    op_type = request.GET.get("op_type")
    payload = parse_json(request)
    target_user_id = payload.get("target_user_id")
    if not isinstance(target_user_id, int):
        from common.http import APIError

        raise APIError(-1, "Bad param [target_user_id]", 400)

    if op_type == "add":
        return success(send_request(user, {"targetUserId": target_user_id}))
    if op_type == "accept":
        pending_request = (
            require_user(request)
            .received_friend_requests.filter(sender_id=target_user_id, status="pending")
            .first()
        )
        if pending_request is None:
            from common.http import APIError

            raise APIError(-4, "Request not found", 404)
        return success(respond_request(user, {"requestId": pending_request.request_id, "action": "accept"}))
    if op_type == "delete":
        delete_contact(user, target_user_id)
        return success()

    from common.http import APIError

    raise APIError(-1, "Bad param [op_type]", 400)


@api_view(["POST"])
def group(request):
    user = require_user(request)
    payload = parse_json(request)
    target_user_id = payload.get("target_user_id")
    if not isinstance(target_user_id, int):
        from common.http import APIError

        raise APIError(-1, "Bad param [target_user_id]", 400)
    update_contact(user, {"targetUserId": target_user_id, "category": payload.get("group")})
    return success()


@api_view(["GET"])
def legacy_friend_list(request):
    user = require_user(request)
    contacts = list_contacts(user)
    return success({
        "friends": [
            {
                "user_id": contact["userId"],
                "username": contact["username"],
                "avatar": contact["avatar"],
                "group": contact["category"],
            }
            for contact in contacts
        ],
        "contacts": contacts,
    })
