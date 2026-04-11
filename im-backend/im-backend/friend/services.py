from django.db import transaction
from django.utils import timezone

from common.audit import write_audit_log
from common.events import publish_user_event
from common.http import APIError
from common.validators import optional_bool, optional_string, require_int, require_string
from conversation.services import ensure_direct_conversation
from friend.models import Friend, FriendRequest
from user.models import User


def list_contacts(user: User) -> list[dict]:
    contacts = Friend.objects.select_related("friend_user", "conversation").filter(owner_user=user)
    return [contact.serialize() for contact in contacts]


def list_requests(user: User) -> dict:
    received = FriendRequest.objects.select_related("sender", "receiver").filter(
        receiver=user,
        status=FriendRequest.STATUS_PENDING,
    )
    sent = FriendRequest.objects.select_related("sender", "receiver").filter(
        sender=user,
        status=FriendRequest.STATUS_PENDING,
    )
    return {
        "received": [item.serialize() for item in received],
        "sent": [item.serialize() for item in sent],
    }


def send_request(user: User, payload: dict) -> dict:
    target_user_id = require_int(payload.get("targetUserId"), "targetUserId")
    request_message = optional_string(payload.get("message"), "message", max_length=255) or ""

    if target_user_id == user.user_id:
        raise APIError(3, "Cannot send a request to yourself", 403)

    target = User.objects.filter(user_id=target_user_id, is_active=True).first()
    if target is None:
        raise APIError(-4, "User not found", 404)

    if Friend.objects.filter(owner_user=user, friend_user=target).exists():
        raise APIError(5, "Users are already connected", 409)

    reverse_pending = FriendRequest.objects.filter(
        sender=target,
        receiver=user,
        status=FriendRequest.STATUS_PENDING,
    ).first()
    if reverse_pending:
        return respond_request(
            user,
            {
                "requestId": reverse_pending.request_id,
                "action": "accept",
            },
        )

    existing = FriendRequest.objects.filter(
        sender=user,
        receiver=target,
        status=FriendRequest.STATUS_PENDING,
    ).first()
    if existing:
        return {"request": existing.serialize()}

    request = FriendRequest.objects.create(
        sender=user,
        receiver=target,
        request_message=request_message,
    )
    publish_user_event([target.user_id], "contact.request", {"requestId": request.request_id})
    write_audit_log("friend.request.send", user.user_id, "user", target.user_id, {"requestId": request.request_id})
    return {"request": request.serialize()}


def respond_request(user: User, payload: dict) -> dict:
    request_id = require_int(payload.get("requestId"), "requestId")
    action = require_string(payload.get("action"), "action", max_length=16).lower()
    if action not in {"accept", "decline"}:
        raise APIError(-1, "Bad param [action]", 400)

    request = FriendRequest.objects.select_related("sender", "receiver").filter(request_id=request_id, receiver=user).first()
    if request is None:
        raise APIError(-4, "Request not found", 404)
    if request.status != FriendRequest.STATUS_PENDING:
        result: dict = {"request": request.serialize()}
        if request.status == FriendRequest.STATUS_ACCEPTED:
            conversation = ensure_direct_conversation(request.sender, request.receiver)
            result["conversationId"] = conversation.conversation_id
        return result

    request.status = FriendRequest.STATUS_ACCEPTED if action == "accept" else FriendRequest.STATUS_DECLINED
    request.responded_at = timezone.now()
    request.save(update_fields=["status", "responded_at"])

    result: dict = {"request": request.serialize()}
    if action == "accept":
        with transaction.atomic():
            conversation = ensure_direct_conversation(request.sender, request.receiver)
            owner_contact, _ = Friend.objects.get_or_create(
                owner_user=request.sender,
                friend_user=request.receiver,
                defaults={"conversation": conversation},
            )
            receiver_contact, _ = Friend.objects.get_or_create(
                owner_user=request.receiver,
                friend_user=request.sender,
                defaults={"conversation": conversation},
            )
            owner_contact.conversation = conversation
            receiver_contact.conversation = conversation
            owner_contact.save()
            receiver_contact.save()
        result["conversationId"] = conversation.conversation_id

    publish_user_event([request.sender.user_id, request.receiver.user_id], "contact.request.resolved", {"requestId": request.request_id, "status": request.status})
    publish_user_event([request.sender.user_id, request.receiver.user_id], "contact.request", {"requestId": request.request_id})
    if action == "accept":
        publish_user_event([request.sender.user_id, request.receiver.user_id], "conversation.updated", {"conversationId": conversation.conversation_id})
    write_audit_log("friend.request.respond", user.user_id, "friend_request", request.request_id, {"status": request.status})
    return result


def update_contact(user: User, payload: dict) -> dict:
    target_user_id = require_int(payload.get("targetUserId"), "targetUserId")
    contact = Friend.objects.select_related("friend_user").filter(owner_user=user, friend_user_id=target_user_id).first()
    if contact is None:
        raise APIError(-4, "Contact not found", 404)

    if "alias" in payload:
        contact.alias = optional_string(payload.get("alias"), "alias", max_length=80) or ""
    if "category" in payload:
        contact.category = optional_string(payload.get("category"), "category", max_length=64) or "Colleagues"
    if "isFavorite" in payload:
        contact.is_favorite = optional_bool(payload.get("isFavorite"), "isFavorite") or False

    contact.save()
    write_audit_log("friend.update", user.user_id, "contact", contact.contact_id, {"targetUserId": target_user_id})
    return contact.serialize()


def delete_contact(user: User, target_user_id: int) -> None:
    contact = Friend.objects.filter(owner_user=user, friend_user_id=target_user_id).first()
    if contact is None:
        raise APIError(-4, "Contact not found", 404)

    reciprocal = Friend.objects.filter(owner_user_id=target_user_id, friend_user=user).first()
    conversation_id = contact.conversation_id
    contact.delete()
    if reciprocal:
        reciprocal.delete()

    if conversation_id:
        publish_user_event([user.user_id, target_user_id], "conversation.updated", {"conversationId": conversation_id})
    write_audit_log("friend.delete", user.user_id, "user", target_user_id, {"conversationId": conversation_id})
