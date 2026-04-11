from common.auth import require_user
from common.http import api_view, parse_json, success
from common.validators import parse_query_int
from common.rate_limit import enforce_rate_limit
from message.services import delete_message, edit_message, list_messages, pull_messages_since, search_messages, send_message


@api_view(["GET"])
def message_list(request):
    user = require_user(request)
    conversation_id = parse_query_int(request.GET.get("conversationId"), "conversationId")
    before_message_id = parse_query_int(request.GET.get("beforeMessageId"), "beforeMessageId", required=False)
    limit = parse_query_int(request.GET.get("limit"), "limit", required=False, min_value=1)
    return success(list_messages(user, conversation_id, before_message_id, limit))


@api_view(["POST"])
def message_send(request):
    enforce_rate_limit(request, "message_send", limit=30, window_seconds=60)
    user = require_user(request)
    return success(send_message(user, parse_json(request)))


@api_view(["POST"])
def message_edit(request):
    enforce_rate_limit(request, "message_edit", limit=30, window_seconds=60)
    user = require_user(request)
    return success(edit_message(user, parse_json(request)))


@api_view(["POST"])
def message_delete(request):
    enforce_rate_limit(request, "message_delete", limit=30, window_seconds=60)
    user = require_user(request)
    return success(delete_message(user, parse_json(request)))


@api_view(["GET"])
def message_pull(request):
    user = require_user(request)
    conversation_id = parse_query_int(request.GET.get("conversationId"), "conversationId", required=False)
    after_ms = parse_query_int(request.GET.get("after"), "after", required=False, min_value=0) or 0
    limit = parse_query_int(request.GET.get("limit"), "limit", required=False, min_value=1) or 200
    return success(pull_messages_since(user, conversation_id, after_ms, limit))


@api_view(["GET"])
def message_history(request):
    return message_pull(request)


@api_view(["GET"])
def message_search(request):
    user = require_user(request)
    enforce_rate_limit(request, "message_search", limit=40, window_seconds=60)
    conversation_id = parse_query_int(request.GET.get("conversationId"), "conversationId", required=False)
    limit = parse_query_int(request.GET.get("limit"), "limit", required=False, min_value=1)
    return success(search_messages(user, request.GET.get("q"), conversation_id, limit))
