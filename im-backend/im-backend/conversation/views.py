from utils.utils_jwt import check_jwt_lazy
from utils.utils_request import BAD_METHOD, request_failed
from django.http import HttpRequest
from message.models import Message
from conversation.models import Conversation, ConversationMembers
from user.models import User
from friend.models import Friend
from utils.utils_request import request_success
import json
from utils.utils_require import MAX_USERNAME_LENGTH, CheckRequire, require, require_get

# Create your views here.

# this is only for group chat
@CheckRequire
def conversation_create(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Format
    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "userId", "int", err_msg="Missing or error type of [userId]")
    conversation_name = require(body, "conversationName", "string", err_msg="Missing or error type of [conversationName]")
    members = require(body, "members", "list", err_msg="Missing or error type of [members]")

    # conversation_name
    if not 0 < len(conversation_name) <= MAX_USERNAME_LENGTH:
        return request_failed(-1, "Bad param [conversationName]", 400)

    # user_id
    if user_id < 1:
        return request_failed(-1, 'Bad param [userId]', 400)
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)

    # JWT
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result

    # validity of members
    member_ids = list(set([require({"PH": member}, "PH", "int", err_msg="Error type of memberIds") for member in members]) | set([user_id]))
    for mid in member_ids:
        if mid < 1:
            return request_failed(-1, 'Bad param [members]', 400)
        else:
            member = User.objects.filter(user_id = mid).first()
            if member is None:
                return request_failed(-4, 'Member not found', 404)
            if mid != user_id and Friend.objects.filter(user_id=user, friend_user_id=member).first() is None:
                return request_failed(3, "Can't invite strangers", 403)

    # create conversation
    conversation = Conversation.objects.create(
        conversation_name=conversation_name,
        conversation_type='group',
        owner=user
    )
    conversation.members.set(members)
    conversation.save()

    return request_success({'conversationId': conversation.conversation_id})


# join conversation
@CheckRequire
def conversation_join(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD

    # Format
    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "userId", "int", err_msg="Missing or error type of [userId]")
    conversation_id = require(body, "conversationId", "int", err_msg="Missing or error type of [conversationId]")

    # user_id
    if user_id < 1:
        return request_failed(-1, 'Bad param [userId]', 400)
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)


    # conversation_id
    try:
        conversation= Conversation.objects.prefetch_related("members").get(conversation_id=conversation_id)
    except Conversation.DoesNotExist:
        return request_failed(-4, "Conversation not found", 404)

    # JWT
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result

    # private chat
    if conversation.conversation_type == 'private':
        return request_failed(-2, "Can't join a private chat", 400)

    # alreay in chat
    if conversation.members.contains(user):
        return request_failed(-2, "Already in conversation", 400)

    conversation.members.add(user)

    return request_success()

@CheckRequire
def conversation_list(req:HttpRequest):
    if req.method != "GET":
        return BAD_METHOD

    user_id = req.GET.get("userId")
    user_id = require_get(user_id, 'int', -1)

    # user_id
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)

    # JWT
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result

    conversations = [conversation_members_record.conversation.serialize() for conversation_members_record in ConversationMembers.objects.filter(member_user=user).all()]

    return request_success({"conversations": conversations})