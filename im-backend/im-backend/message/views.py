from utils.utils_jwt import check_jwt_lazy
from utils.utils_request import BAD_METHOD, request_failed
from django.http import HttpRequest
from .models import Message, UserMessage
from conversation.models import Conversation
from user.models import User
from channels.layers import get_channel_layer
from asgiref.sync import async_to_sync
from utils.utils_request import request_success
import json
from utils.utils_require import CheckRequire, require, require_get


@CheckRequire
def message_send(req: HttpRequest):
    if req.method != "POST":
        return BAD_METHOD
    
    body = json.loads(req.body.decode("utf-8"))
    conversation_id = require(body, "conversationId", "int", err_msg="Missing or error type of [conversation_id]", err_code=-1)
    user_id = require(body, "userId", "int", err_msg="Missing or error type of [userId]",  err_code=-1)
    message_body = require(body, "messageBody", "string", err_msg="Missing or error type of [messageBody]", err_code=-1)

    # check if conversation exists
    try:
        conversation = Conversation.objects.get(conversation_id=conversation_id)
    except Conversation.DoesNotExist:
        return request_failed(-4, "Conversation not found", 404)
    
    # check if user exists
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)
    
    # jwt
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result


    # check if user belongs to conversation
    if not conversation.members.contains(user):
        return request_failed(3, "Can't send message to irrevalent conversation", 403)

    # create message
    message = Message.objects.create(
        message_body = message_body,
        conversation = conversation,
        sender_id = user_id
    )
    message.save()
    
    # save message to receivers' message box
    for member in conversation.members.all():
        user_message = UserMessage.objects.create(
            user = member,
            conversation = conversation,
            message_id = message.message_id,
            update_time = message.create_time
        )
        user_message.save()

    # send message to receivers' consumer
    channel_layer = get_channel_layer()
    for member in conversation.members.all():
        async_to_sync(channel_layer.group_send)(str(member.user_id), {
            'type': 'message',
            'message': message.serialize()
            })

    return request_success()

@CheckRequire
def message_pull(req: HttpRequest):
    if req.method != "GET":
        return BAD_METHOD
    
    # query params check
    user_id = req.GET.get('userId')
    user_id = require_get(user_id, "int",  -1)

    after = req.GET.get('after')
    after = after if after else "0"
    after = require_get(after, "int", -1)
    after /= 1000 # turn to seconds

    limit = req.GET.get('limit')
    limit = limit if limit else "100"
    limit = require_get(limit, "int", -1)

    # check if user exists
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)
    
    # JWT
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result
    
    user_message_query = UserMessage.objects.filter(user=user).filter(update_time__gte=after).order_by("update_time").prefetch_related('message')

    # conversation param
    conversation_id = req.GET.get('conversationId')
    if conversation_id:
        # format
        conversation_id = require_get(conversation_id, "int", -1)

        # exists
        try:
            conversation = Conversation.objects.get(conversation_id=conversation_id)
        except Conversation.DoesNotExist:
            return request_failed(-4, "Conversation not found", 404)
        
        # belongs
        if not conversation.members.contains(user):
            return request_failed(3, "User doesn't belong to conversation", 403)
        user_message_query = user_message_query.filter(conversation=conversation)

    messages = [user_message.message.serialize() for user_message in user_message_query]

    has_next = False
    if len(messages) > limit:
        has_next = True
        messages = messages[:limit]

    return request_success({'hasNext': has_next, "messages": messages})


@CheckRequire
def message_history(req: HttpRequest):
    if req.method != "GET":
        return BAD_METHOD
    
    # query params check
    user_id = req.GET.get('userId')
    user_id = require_get(user_id, "int", -1)

    conversation_id = req.GET.get('conversationId')
    conversation_id = require_get(conversation_id, "int", -1)
    
    after = req.GET.get('after')
    after = after if after else "0"
    after = require_get(after, "int", -1)
    after /= 1000 # turn to seconds

    limit = req.GET.get('limit')
    limit = limit if limit else "100"
    limit = require_get(limit, "int", -1)
    
    messages_query = Message.objects.filter(create_time__gte=after).order_by('create_time').prefetch_related('conversation')

    # check if user exists
    try:
        user = User.objects.get(user_id=user_id)
    except User.DoesNotExist:
        return request_failed(-4, "User not found", 404)
    
    # JWT
    jwt_result = check_jwt_lazy(req, user_id)
    if jwt_result is not None:
        return jwt_result
    
    # conversation check
    try:
        conversation = Conversation.objects.get(conversation_id=conversation_id)
    except Conversation.DoesNotExist:
        return request_failed(-4, "Conversation not found", 404)
    
    if not conversation.members.contains(user):
        return request_failed(3, "User doesn't belong to conversation", 403)
    
    # sync with UserMessage
    for message in messages_query:
        if not UserMessage.objects.filter(message=message).exists():
            user_message = UserMessage.objects.create(
                user=user,
                conversation=conversation,
                message=message,
                update_time=message.create_time
            )
            user_message.save()
    
    messages = [message.serialize() for message in messages_query]

    has_next = False
    if len(messages) > limit:
        has_next = True
        messages = messages[:limit]

    return request_success({'hasNext': has_next, "messages": messages})