from datetime import datetime, timezone as dt_timezone
import time
import re
from urllib.parse import urlparse

from django.db import IntegrityError, OperationalError, transaction
from django.utils import timezone

from common.audit import write_audit_log
from common.events import publish_user_event
from common.http import APIError
from common.validators import optional_int, optional_string, require_int, require_string
from conversation.models import Conversation, ConversationMembers
from message.models import Message, MessageReceipt
from user.models import User


def _get_membership(user: User, conversation_id: int) -> ConversationMembers:
    membership = ConversationMembers.objects.select_related("conversation").filter(
        member_user=user,
        conversation_id=conversation_id,
    ).first()
    if membership is None:
        raise APIError(-4, "Conversation not found", 404)
    return membership


def _coerce_message_metadata(payload: dict) -> tuple[str, dict, str]:
    message_type = optional_string(payload.get("messageType"), "messageType", max_length=16) or Message.TYPE_TEXT
    if message_type not in {Message.TYPE_TEXT, Message.TYPE_IMAGE, Message.TYPE_FILE, Message.TYPE_LINK, Message.TYPE_SYSTEM}:
        raise APIError(-1, "Bad param [messageType]", 400)

    raw_metadata = payload.get("metadata") or {}
    if not isinstance(raw_metadata, dict):
        raise APIError(-1, "Bad param [metadata]", 400)

    body = optional_string(payload.get("messageBody"), "messageBody", max_length=4000) or ""
    if message_type == Message.TYPE_TEXT and not body:
        raise APIError(-1, "Bad param [messageBody]", 400)
    if message_type == Message.TYPE_LINK and not body:
        raise APIError(-1, "Bad param [messageBody]", 400)
    if message_type in {Message.TYPE_IMAGE, Message.TYPE_FILE} and not raw_metadata.get("dataUrl"):
        raise APIError(-1, "Bad param [metadata]", 400)

    if message_type == Message.TYPE_LINK:
        matched_url = re.search(r"https?://\S+", body)
        preview_url = matched_url.group(0) if matched_url else body
        parsed = urlparse(preview_url)
        raw_metadata = {
            **raw_metadata,
            "preview": {
                "url": preview_url,
                "host": parsed.netloc or preview_url,
                "title": raw_metadata.get("title") or parsed.netloc or preview_url,
            },
        }
    return message_type, raw_metadata, body


def create_system_message(conversation: Conversation, body: str, metadata: dict | None = None) -> Message:
    message = Message.objects.create(
        conversation=conversation,
        sender=None,
        message_type=Message.TYPE_SYSTEM,
        body=body,
        metadata=metadata or {},
    )
    member_ids = list(conversation.memberships.values_list("member_user_id", flat=True))
    MessageReceipt.objects.bulk_create(
        [MessageReceipt(message=message, user_id=user_id, read_at=message.created_at) for user_id in member_ids]
    )
    conversation.save(update_fields=["updated_at"])
    publish_user_event(member_ids, "message.created", {"conversationId": conversation.conversation_id, "message": message.serialize()})
    return message


def list_messages(user: User, conversation_id: int, before_message_id: int | None, limit: int | None) -> dict:
    _get_membership(user, conversation_id)
    queryset = Message.objects.select_related("sender", "reply_to").filter(conversation_id=conversation_id).order_by("-message_id")
    if before_message_id:
        queryset = queryset.filter(message_id__lt=before_message_id)
    page_size = min(limit or 30, 100)
    messages = list(queryset[: page_size + 1])
    has_next = len(messages) > page_size
    messages = messages[:page_size]
    messages.reverse()
    next_cursor = messages[0].message_id if has_next and messages else None
    return {
        "messages": [message.serialize() for message in messages],
        "nextCursor": next_cursor,
    }


def send_message(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    reply_to_id = optional_int(payload.get("replyToId"), "replyToId")
    client_message_id = optional_string(payload.get("clientMessageId"), "clientMessageId", max_length=64) or ""
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    message_type, metadata, body = _coerce_message_metadata(payload)

    reply_to = None
    if reply_to_id is not None:
        reply_to = Message.objects.filter(message_id=reply_to_id, conversation=conversation).first()
        if reply_to is None:
            raise APIError(-4, "Reply target not found", 404)

    last_operational_error = None
    for attempt in range(5):
        try:
            with transaction.atomic():
                if client_message_id:
                    existing = Message.objects.select_related("sender", "reply_to").filter(
                        sender=user,
                        client_message_id=client_message_id,
                    ).first()
                    if existing is not None:
                        return {"conversationId": existing.conversation_id, "message": existing.serialize()}

                try:
                    message = Message.objects.create(
                        conversation=conversation,
                        sender=user,
                        message_type=message_type,
                        client_message_id=client_message_id,
                        body=body,
                        reply_to=reply_to,
                        metadata=metadata,
                    )
                except IntegrityError:
                    existing = Message.objects.select_related("sender", "reply_to").filter(
                        sender=user,
                        client_message_id=client_message_id,
                    ).first()
                    if existing is None:
                        raise
                    return {"conversationId": existing.conversation_id, "message": existing.serialize()}

                member_ids = list(conversation.memberships.values_list("member_user_id", flat=True))
                receipts = []
                for member_id in member_ids:
                    receipts.append(
                        MessageReceipt(
                            message=message,
                            user_id=member_id,
                            read_at=message.created_at if member_id == user.user_id else None,
                        )
                    )
                MessageReceipt.objects.bulk_create(receipts)

                if membership.last_read_at is None or message.created_at > membership.last_read_at:
                    membership.last_read_at = message.created_at
                    membership.save(update_fields=["last_read_at"])
                conversation.save(update_fields=["updated_at"])
            break
        except OperationalError as exc:
            if "database is locked" not in str(exc).lower():
                raise
            last_operational_error = exc
            time.sleep(0.08 * (attempt + 1))
    else:
        raise APIError(10, "Write path busy, please retry", 503) from last_operational_error

    payload_data = {"conversationId": conversation.conversation_id, "message": message.serialize()}
    publish_user_event(member_ids, "message.created", payload_data)
    if message_type in {Message.TYPE_IMAGE, Message.TYPE_FILE}:
        write_audit_log("message.attachment.send", user.user_id, "conversation", conversation.conversation_id, {"messageId": message.message_id})
    return payload_data


def edit_message(user: User, payload: dict) -> dict:
    message_id = require_int(payload.get("messageId"), "messageId")
    body = require_string(payload.get("messageBody"), "messageBody", max_length=4000)
    message = Message.objects.select_related("conversation").filter(message_id=message_id).first()
    if message is None:
        raise APIError(-4, "Message not found", 404)
    if message.sender_id != user.user_id:
        raise APIError(3, "Forbidden", 403)
    if message.deleted_at is not None:
        raise APIError(5, "Cannot edit a deleted message", 409)

    message.body = body
    message.edited_at = timezone.now()
    message.save(update_fields=["body", "edited_at", "updated_at"])

    member_ids = list(message.conversation.memberships.values_list("member_user_id", flat=True))
    payload_data = {"conversationId": message.conversation_id, "message": message.serialize()}
    publish_user_event(member_ids, "message.updated", payload_data)
    write_audit_log("message.edit", user.user_id, "message", message.message_id, {"conversationId": message.conversation_id})
    return payload_data


def delete_message(user: User, payload: dict) -> dict:
    message_id = require_int(payload.get("messageId"), "messageId")
    message = Message.objects.select_related("conversation").filter(message_id=message_id).first()
    if message is None:
        raise APIError(-4, "Message not found", 404)
    if message.sender_id != user.user_id:
        raise APIError(3, "Forbidden", 403)
    if message.deleted_at is None:
        message.deleted_at = timezone.now()
        message.save(update_fields=["deleted_at", "updated_at"])

    member_ids = list(message.conversation.memberships.values_list("member_user_id", flat=True))
    payload_data = {"conversationId": message.conversation_id, "message": message.serialize()}
    publish_user_event(member_ids, "message.deleted", payload_data)
    write_audit_log("message.delete", user.user_id, "message", message.message_id, {"conversationId": message.conversation_id})
    return payload_data


def search_messages(user: User, query: str, conversation_id: int | None, limit: int | None) -> dict:
    keyword = require_string(query, "q", max_length=120)
    queryset = Message.objects.select_related("sender", "reply_to").filter(body__icontains=keyword)
    if conversation_id is not None:
        _get_membership(user, conversation_id)
        queryset = queryset.filter(conversation_id=conversation_id)
    else:
        queryset = queryset.filter(conversation__memberships__member_user=user)
    page_size = min(limit or 20, 50)
    messages = []
    for message in queryset.order_by("-created_at", "-message_id")[:page_size]:
        serialized = message.serialize()
        serialized["highlight"] = keyword
        messages.append(serialized)
    return {"messages": messages}


def pull_messages_since(user: User, conversation_id: int | None, after_ms: int, limit: int) -> dict:
    queryset = Message.objects.select_related("sender", "reply_to")
    if conversation_id:
        _get_membership(user, conversation_id)
        queryset = queryset.filter(conversation_id=conversation_id)
    else:
        queryset = queryset.filter(conversation__memberships__member_user=user)

    if after_ms:
        queryset = queryset.filter(updated_at__gte=datetime.fromtimestamp(after_ms / 1000, tz=dt_timezone.utc))

    messages = [message.serialize() for message in queryset.order_by("updated_at", "message_id")[:limit]]
    return {"messages": messages, "hasNext": False}
