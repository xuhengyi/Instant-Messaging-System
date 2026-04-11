from collections import defaultdict
from datetime import datetime, timezone as dt_timezone

from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from common.audit import write_audit_log
from common.events import publish_user_event
from common.http import APIError
from common.validators import optional_bool, optional_string, require_int, require_int_list, require_string
from conversation.models import Conversation, ConversationJoinRequest, ConversationMembers
from user.models import User


def _get_membership(user: User, conversation_id: int) -> ConversationMembers:
    membership = ConversationMembers.objects.select_related("conversation", "member_user").filter(
        conversation_id=conversation_id,
        member_user=user,
    ).first()
    if membership is None:
        raise APIError(-4, "Conversation not found", 404)
    return membership


def _require_group_manager(user: User, conversation_id: int) -> ConversationMembers:
    membership = _get_membership(user, conversation_id)
    if membership.role not in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN}:
        raise APIError(3, "Forbidden", 403)
    return membership


def _build_conversation_state(conversation_ids: list[int], viewer: User) -> dict:
    from message.models import Message

    if not conversation_ids:
        return {
            "memberships_by_conversation": {},
            "viewer_memberships": {},
            "last_messages": {},
            "notices_by_conversation": {},
            "unread_counts": {},
        }

    memberships = list(
        ConversationMembers.objects.select_related("member_user", "conversation")
        .filter(conversation_id__in=conversation_ids)
        .order_by("joined_at", "membership_id")
    )
    memberships_by_conversation: dict[int, list[ConversationMembers]] = defaultdict(list)
    viewer_memberships: dict[int, ConversationMembers] = {}
    for membership in memberships:
        memberships_by_conversation[membership.conversation_id].append(membership)
        if membership.member_user_id == viewer.user_id:
            viewer_memberships[membership.conversation_id] = membership

    last_messages: dict[int, object] = {}
    for message in (
        Message.objects.select_related("sender", "reply_to")
        .filter(conversation_id__in=conversation_ids)
        .order_by("conversation_id", "-created_at", "-message_id")
    ):
        if message.conversation_id not in last_messages:
            last_messages[message.conversation_id] = message

    notices_by_conversation: dict[int, list[dict]] = defaultdict(list)
    for message in (
        Message.objects.filter(
            conversation_id__in=conversation_ids,
            message_type="system",
            metadata__action="notice",
        )
        .order_by("conversation_id", "-created_at", "-message_id")
    ):
        if len(notices_by_conversation[message.conversation_id]) >= 10:
            continue
        notices_by_conversation[message.conversation_id].append(
            {
                "text": message.body,
                "createdTime": int(message.created_at.timestamp() * 1000),
            }
        )

    unread_counts: dict[int, int] = defaultdict(int)
    member_read_index = {
        conversation_id: membership.last_read_at
        for conversation_id, membership in viewer_memberships.items()
    }
    unread_query = Message.objects.filter(conversation_id__in=conversation_ids).exclude(sender=viewer)
    read_cutoffs = [cutoff for cutoff in member_read_index.values() if cutoff is not None]
    if read_cutoffs:
        unread_query = unread_query.filter(created_at__gt=min(read_cutoffs))
    for message in unread_query.order_by("conversation_id", "created_at", "message_id"):
        cutoff = member_read_index.get(message.conversation_id)
        if cutoff is None or message.created_at > cutoff:
            unread_counts[message.conversation_id] += 1

    return {
        "memberships_by_conversation": memberships_by_conversation,
        "viewer_memberships": viewer_memberships,
        "last_messages": last_messages,
        "notices_by_conversation": notices_by_conversation,
        "unread_counts": unread_counts,
    }


def _serialize_conversation(conversation: Conversation, viewer: User, state: dict | None = None) -> dict:
    state = state or _build_conversation_state([conversation.conversation_id], viewer)
    memberships = state["memberships_by_conversation"].get(conversation.conversation_id, [])
    viewer_membership = state["viewer_memberships"].get(conversation.conversation_id)
    if viewer_membership is None:
        raise APIError(3, "Forbidden", 403)

    last_message = state["last_messages"].get(conversation.conversation_id)
    unread_count = state["unread_counts"].get(conversation.conversation_id, 0)
    notices = state["notices_by_conversation"].get(conversation.conversation_id, [])

    return {
        "conversationId": conversation.conversation_id,
        "conversationName": conversation.conversation_name,
        "conversationType": "private" if conversation.conversation_type == Conversation.TYPE_DIRECT else "group",
        "description": conversation.description,
        "isDiscoverable": conversation.is_discoverable,
        "avatarUrl": conversation.avatar_url,
        "ownerId": conversation.owner_id,
        "owner": conversation.owner_id,
        "createdAt": conversation.created_at.isoformat(),
        "updatedAt": conversation.updated_at.isoformat(),
        "members": [membership.serialize_member() for membership in memberships],
        "memberCount": len(memberships),
        "preferences": {
            "isPinned": viewer_membership.is_pinned,
            "isMuted": viewer_membership.is_muted,
            "isArchived": viewer_membership.is_archived,
        },
        "unreadCount": unread_count,
        "unRead": unread_count,
        "lastMessage": last_message.serialize() if last_message else None,
        "notices": notices,
    }


def ensure_direct_conversation(user_a: User, user_b: User) -> Conversation:
    low_id, high_id = sorted([user_a.user_id, user_b.user_id])
    direct_key = f"{low_id}:{high_id}"
    existing = Conversation.objects.filter(direct_key=direct_key).first()
    if existing:
        return existing

    with transaction.atomic():
        conversation, _ = Conversation.objects.get_or_create(
            direct_key=direct_key,
            defaults={
                "conversation_name": "Direct thread",
                "conversation_type": Conversation.TYPE_DIRECT,
                "is_discoverable": False,
                "owner": user_a,
            },
        )
        ConversationMembers.objects.get_or_create(
            conversation=conversation,
            member_user=user_a,
            defaults={"role": ConversationMembers.ROLE_MEMBER},
        )
        ConversationMembers.objects.get_or_create(
            conversation=conversation,
            member_user=user_b,
            defaults={"role": ConversationMembers.ROLE_MEMBER},
        )
        return conversation


def list_conversations(user: User, include_archived: bool | None = None, query: str | None = None) -> list[dict]:
    memberships = ConversationMembers.objects.select_related("conversation").filter(member_user=user)
    if include_archived is False:
        memberships = memberships.filter(is_archived=False)
    if query:
        keyword = query.strip()
        if keyword:
            memberships = memberships.filter(
                Q(conversation__conversation_name__icontains=keyword)
                | Q(conversation__description__icontains=keyword)
                | Q(conversation__memberships__member_user__display_name__icontains=keyword)
                | Q(conversation__memberships__member_user__user_name__icontains=keyword)
            ).distinct()

    membership_list = list(memberships.order_by("-is_pinned", "-conversation__updated_at"))
    state = _build_conversation_state([membership.conversation_id for membership in membership_list], user)
    return [_serialize_conversation(membership.conversation, user, state) for membership in membership_list]


def get_conversation_detail(user: User, conversation_id: int) -> dict:
    membership = _get_membership(user, conversation_id)
    return _serialize_conversation(membership.conversation, user)


def create_group_conversation(user: User, payload: dict) -> dict:
    conversation_name = require_string(payload.get("conversationName"), "conversationName", max_length=120)
    member_ids = sorted(set(require_int_list(payload.get("memberIds"), "memberIds") + [user.user_id]))
    description = optional_string(payload.get("description"), "description", max_length=1000) or ""
    is_discoverable = optional_bool(payload.get("isDiscoverable"), "isDiscoverable")

    members = list(User.objects.filter(user_id__in=member_ids, is_active=True).order_by("user_id"))
    if len(members) != len(member_ids):
        raise APIError(-4, "User not found", 404)

    with transaction.atomic():
        conversation = Conversation.objects.create(
            conversation_name=conversation_name,
            description=description,
            conversation_type=Conversation.TYPE_GROUP,
            is_discoverable=True if is_discoverable is None else is_discoverable,
            owner=user,
        )
        memberships = []
        for member in members:
            role = ConversationMembers.ROLE_OWNER if member.user_id == user.user_id else ConversationMembers.ROLE_MEMBER
            memberships.append(ConversationMembers(conversation=conversation, member_user=member, role=role))
        ConversationMembers.objects.bulk_create(memberships)

        from message.services import create_system_message

        create_system_message(
            conversation,
            f"{user.display_name} created the group.",
            {"action": "conversation.created"},
        )

    publish_user_event(
        [member.user_id for member in members],
        "conversation.updated",
        {"conversationId": conversation.conversation_id},
    )
    write_audit_log("conversation.create", user.user_id, "conversation", conversation.conversation_id, {"memberIds": member_ids})
    return _serialize_conversation(conversation, user)


def update_group_conversation(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.conversation_type != Conversation.TYPE_GROUP:
        raise APIError(3, "Direct conversations cannot be edited here", 403)
    if membership.role not in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN}:
        raise APIError(3, "Forbidden", 403)

    if "conversationName" in payload:
        conversation.conversation_name = require_string(payload.get("conversationName"), "conversationName", max_length=120)
    if "description" in payload:
        conversation.description = optional_string(payload.get("description"), "description", max_length=1000) or ""
    if "avatarUrl" in payload:
        conversation.avatar_url = optional_string(payload.get("avatarUrl"), "avatarUrl", max_length=500) or ""
    if "isDiscoverable" in payload:
        conversation.is_discoverable = optional_bool(payload.get("isDiscoverable"), "isDiscoverable") or False
    conversation.save()

    from message.services import create_system_message

    create_system_message(
        conversation,
        f"{user.display_name} updated the group details.",
        {"action": "conversation.updated"},
    )
    member_ids = list(conversation.memberships.values_list("member_user_id", flat=True))
    publish_user_event(member_ids, "conversation.updated", {"conversationId": conversation.conversation_id})
    write_audit_log("conversation.update", user.user_id, "conversation", conversation.conversation_id, {"name": conversation.conversation_name})
    return _serialize_conversation(conversation, user)


def add_members(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    member_ids = sorted(set(require_int_list(payload.get("memberIds"), "memberIds")))
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.conversation_type != Conversation.TYPE_GROUP:
        raise APIError(3, "Direct conversations cannot add members", 403)
    if membership.role not in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN}:
        raise APIError(3, "Forbidden", 403)

    existing_ids = set(conversation.memberships.values_list("member_user_id", flat=True))
    new_ids = [member_id for member_id in member_ids if member_id not in existing_ids]
    if not new_ids:
        return _serialize_conversation(conversation, user)

    members = list(User.objects.filter(user_id__in=new_ids, is_active=True))
    if len(members) != len(new_ids):
        raise APIError(-4, "User not found", 404)

    ConversationMembers.objects.bulk_create(
        [
            ConversationMembers(conversation=conversation, member_user=member, role=ConversationMembers.ROLE_MEMBER)
            for member in members
        ]
    )

    from message.services import create_system_message

    member_names = ", ".join(member.display_name for member in members)
    create_system_message(conversation, f"{user.display_name} added {member_names}.", {"action": "member.added"})

    member_ids_all = list(conversation.memberships.values_list("member_user_id", flat=True))
    publish_user_event(member_ids_all, "conversation.member.added", {"conversationId": conversation.conversation_id, "memberIds": new_ids})
    publish_user_event(member_ids_all, "conversation.updated", {"conversationId": conversation.conversation_id})
    write_audit_log("conversation.member.add", user.user_id, "conversation", conversation.conversation_id, {"memberIds": new_ids})
    return _serialize_conversation(conversation, user)


def create_join_request(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    target_user_id = require_int(payload.get("targetUserId"), "targetUserId")
    note = optional_string(payload.get("note"), "note", max_length=255) or ""
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.conversation_type != Conversation.TYPE_GROUP:
        raise APIError(3, "Direct conversations do not support join requests", 403)
    if membership.role in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN}:
        raise APIError(3, "Managers should invite directly", 403)

    target_user = User.objects.filter(user_id=target_user_id, is_active=True).first()
    if target_user is None:
        raise APIError(-4, "User not found", 404)
    if ConversationMembers.objects.filter(conversation=conversation, member_user=target_user).exists():
        raise APIError(5, "User is already in the conversation", 409)

    existing = ConversationJoinRequest.objects.filter(
        conversation=conversation,
        requester_user=user,
        target_user=target_user,
        request_type=ConversationJoinRequest.TYPE_MEMBER_INVITE,
        status=ConversationJoinRequest.STATUS_PENDING,
    ).first()
    if existing:
        return {"request": existing.serialize()}

    join_request = ConversationJoinRequest.objects.create(
        conversation=conversation,
        requester_user=user,
        target_user=target_user,
        request_type=ConversationJoinRequest.TYPE_MEMBER_INVITE,
        note=note,
    )
    manager_ids = list(
        conversation.memberships.filter(role__in=[ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN])
        .values_list("member_user_id", flat=True)
    )
    publish_user_event(manager_ids, "conversation.request.created", {"conversationId": conversation.conversation_id, "requestId": join_request.request_id})
    write_audit_log(
        "conversation.join_request.create",
        user.user_id,
        "conversation",
        conversation.conversation_id,
        {"requestId": join_request.request_id, "targetUserId": target_user_id},
    )
    return {"request": join_request.serialize()}


def discover_conversations(user: User, query: str | None = None) -> list[dict]:
    keyword = (query or "").strip()
    joined_ids = set(
        ConversationMembers.objects.filter(member_user=user).values_list("conversation_id", flat=True)
    )
    queryset = Conversation.objects.filter(
        conversation_type=Conversation.TYPE_GROUP,
        is_discoverable=True,
    ).exclude(conversation_id__in=joined_ids)
    if keyword:
        queryset = queryset.filter(
            Q(conversation_name__icontains=keyword) | Q(description__icontains=keyword)
        )
    pending_self_requests = set(
        ConversationJoinRequest.objects.filter(
            requester_user=user,
            request_type=ConversationJoinRequest.TYPE_SELF_JOIN,
            status=ConversationJoinRequest.STATUS_PENDING,
        ).values_list("conversation_id", flat=True)
    )
    results = []
    for conversation in queryset.order_by("-updated_at")[:30]:
        member_count = conversation.memberships.count()
        results.append(
            {
                "conversationId": conversation.conversation_id,
                "conversationName": conversation.conversation_name,
                "description": conversation.description,
                "memberCount": member_count,
                "ownerId": conversation.owner_id,
                "hasPendingRequest": conversation.conversation_id in pending_self_requests,
            }
        )
    return results


def create_self_join_request(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    note = optional_string(payload.get("note"), "note", max_length=255) or ""
    conversation = Conversation.objects.filter(
        conversation_id=conversation_id,
        conversation_type=Conversation.TYPE_GROUP,
        is_discoverable=True,
    ).first()
    if conversation is None:
        raise APIError(-4, "Conversation not found", 404)
    if ConversationMembers.objects.filter(conversation=conversation, member_user=user).exists():
        raise APIError(5, "You are already in the conversation", 409)
    existing = ConversationJoinRequest.objects.filter(
        conversation=conversation,
        requester_user=user,
        request_type=ConversationJoinRequest.TYPE_SELF_JOIN,
        status=ConversationJoinRequest.STATUS_PENDING,
    ).first()
    if existing:
        return {"request": existing.serialize()}

    join_request = ConversationJoinRequest.objects.create(
        conversation=conversation,
        requester_user=user,
        request_type=ConversationJoinRequest.TYPE_SELF_JOIN,
        note=note,
    )
    manager_ids = list(
        conversation.memberships.filter(role__in=[ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN])
        .values_list("member_user_id", flat=True)
    )
    publish_user_event(manager_ids, "conversation.request.created", {"conversationId": conversation.conversation_id, "requestId": join_request.request_id})
    write_audit_log(
        "conversation.self_join_request.create",
        user.user_id,
        "conversation",
        conversation.conversation_id,
        {"requestId": join_request.request_id},
    )
    return {"request": join_request.serialize()}


def list_join_requests(user: User, conversation_id: int) -> list[dict]:
    membership = _require_group_manager(user, conversation_id)
    requests = ConversationJoinRequest.objects.select_related("requester_user", "target_user", "reviewed_by").filter(
        conversation=membership.conversation,
        status=ConversationJoinRequest.STATUS_PENDING,
    )
    return [item.serialize() for item in requests]


def respond_join_request(user: User, payload: dict) -> dict:
    request_id = require_int(payload.get("requestId"), "requestId")
    action = (optional_string(payload.get("action"), "action", max_length=16) or "accept").lower()
    if action not in {"accept", "decline"}:
        raise APIError(-1, "Bad param [action]", 400)

    join_request = ConversationJoinRequest.objects.select_related("conversation", "requester_user", "target_user").filter(
        request_id=request_id
    ).first()
    if join_request is None:
        raise APIError(-4, "Request not found", 404)

    membership = _require_group_manager(user, join_request.conversation_id)
    conversation = membership.conversation
    if join_request.status != ConversationJoinRequest.STATUS_PENDING:
        return {"request": join_request.serialize(), "conversation": _serialize_conversation(conversation, user)}

    join_request.status = (
        ConversationJoinRequest.STATUS_ACCEPTED if action == "accept" else ConversationJoinRequest.STATUS_DECLINED
    )
    join_request.reviewed_by = user
    join_request.responded_at = timezone.now()
    join_request.save(update_fields=["status", "reviewed_by", "responded_at"])

    target_member = join_request.target_user if join_request.request_type == ConversationJoinRequest.TYPE_MEMBER_INVITE else join_request.requester_user
    if action == "accept" and target_member:
        if not ConversationMembers.objects.filter(conversation=conversation, member_user=target_member).exists():
            ConversationMembers.objects.create(
                conversation=conversation,
                member_user=target_member,
                role=ConversationMembers.ROLE_MEMBER,
            )
        from message.services import create_system_message

        if join_request.request_type == ConversationJoinRequest.TYPE_MEMBER_INVITE and join_request.target_user:
            body = f"{user.display_name} 批准了 {join_request.requester_user.display_name} 的入群申请，{join_request.target_user.display_name} 已加入群聊。"
        else:
            body = f"{user.display_name} 批准了 {join_request.requester_user.display_name} 的入群申请。"
        create_system_message(
            conversation,
            body,
            {"action": "member.request.accepted"},
        )
        member_ids_all = list(conversation.memberships.values_list("member_user_id", flat=True))
        publish_user_event(
            member_ids_all,
            "conversation.member.added",
            {"conversationId": conversation.conversation_id, "memberIds": [target_member.user_id]},
        )
        publish_user_event(member_ids_all, "conversation.updated", {"conversationId": conversation.conversation_id})
    elif action == "decline":
        from message.services import create_system_message

        create_system_message(
            conversation,
            f"{user.display_name} 拒绝了 {join_request.requester_user.display_name} 的入群申请。",
            {"action": "member.request.declined"},
        )

    publish_user_event(
        [join_request.requester_user_id, *( [join_request.target_user_id] if join_request.target_user_id else [] )],
        "conversation.request.resolved",
        {"conversationId": conversation.conversation_id, "requestId": join_request.request_id, "status": join_request.status},
    )
    write_audit_log(
        "conversation.join_request.respond",
        user.user_id,
        "conversation",
        conversation.conversation_id,
        {"requestId": join_request.request_id, "status": join_request.status},
    )
    return {"request": join_request.serialize(), "conversation": _serialize_conversation(conversation, user)}


def remove_member(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    member_id = require_int(payload.get("memberId"), "memberId")
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.conversation_type != Conversation.TYPE_GROUP:
        raise APIError(3, "Direct conversations cannot remove members", 403)
    target_membership = ConversationMembers.objects.select_related("member_user").filter(
        conversation=conversation,
        member_user_id=member_id,
    ).first()
    if target_membership is None:
        raise APIError(-4, "Member not found", 404)
    if membership.role not in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN} and user.user_id != member_id:
        raise APIError(3, "Forbidden", 403)
    if target_membership.role == ConversationMembers.ROLE_OWNER:
        raise APIError(3, "Cannot remove the owner", 403)

    removed_user = target_membership.member_user
    target_membership.delete()

    from message.services import create_system_message

    create_system_message(conversation, f"{removed_user.display_name} left the group.", {"action": "member.removed"})
    remaining_member_ids = list(conversation.memberships.values_list("member_user_id", flat=True))
    publish_user_event(
        remaining_member_ids + [member_id],
        "conversation.member.removed",
        {"conversationId": conversation.conversation_id, "memberId": member_id},
    )
    publish_user_event(
        remaining_member_ids + [member_id],
        "conversation.updated",
        {"conversationId": conversation.conversation_id},
    )
    write_audit_log("conversation.member.remove", user.user_id, "conversation", conversation.conversation_id, {"memberId": member_id})
    return _serialize_conversation(conversation, user) if remaining_member_ids else {
        "conversationId": conversation.conversation_id
    }


def update_preferences(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    membership = _get_membership(user, conversation_id)

    if "isPinned" in payload:
        membership.is_pinned = optional_bool(payload.get("isPinned"), "isPinned") or False
    if "isMuted" in payload:
        membership.is_muted = optional_bool(payload.get("isMuted"), "isMuted") or False
    if "isArchived" in payload:
        membership.is_archived = optional_bool(payload.get("isArchived"), "isArchived") or False
    membership.save()
    publish_user_event([user.user_id], "conversation.updated", {"conversationId": membership.conversation_id})
    return _serialize_conversation(membership.conversation, user)


def mark_conversation_read(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    membership = _get_membership(user, conversation_id)
    requested_read_index = payload.get("readIndex")
    requested_read_at = None
    if isinstance(requested_read_index, int) and requested_read_index > 0:
        requested_read_at = datetime.fromtimestamp(requested_read_index / 1000, tz=dt_timezone.utc)
    candidate_read_at = min(requested_read_at or timezone.now(), timezone.now())
    if membership.last_read_at and candidate_read_at <= membership.last_read_at:
        candidate_read_at = membership.last_read_at
    membership.last_read_at = candidate_read_at
    membership.save(update_fields=["last_read_at"])

    conversation = membership.conversation
    from message.models import MessageReceipt

    MessageReceipt.objects.filter(
        message__conversation=conversation,
        message__created_at__lte=membership.last_read_at,
        user=user,
    ).filter(
        Q(read_at__isnull=True) | Q(read_at__lt=membership.last_read_at)
    ).update(
        read_at=membership.last_read_at
    )

    publish_user_event(
        list(conversation.memberships.values_list("member_user_id", flat=True)),
        "conversation.read",
        {
            "conversationId": conversation.conversation_id,
            "userId": user.user_id,
            "readAt": membership.last_read_at.isoformat(),
        },
    )
    return _serialize_conversation(conversation, user)


def transfer_owner(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    new_owner_id = require_int(payload.get("newOwnerId"), "newOwnerId")
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.owner_id != user.user_id:
        raise APIError(3, "Forbidden", 403)
    new_owner_membership = ConversationMembers.objects.filter(conversation=conversation, member_user_id=new_owner_id).first()
    if new_owner_membership is None:
        raise APIError(-4, "Member not found", 404)

    conversation.owner_id = new_owner_id
    conversation.save(update_fields=["owner"])
    membership.role = ConversationMembers.ROLE_ADMIN
    membership.save(update_fields=["role"])
    new_owner_membership.role = ConversationMembers.ROLE_OWNER
    new_owner_membership.save(update_fields=["role"])

    from message.services import create_system_message

    create_system_message(conversation, f"{user.display_name} transferred ownership.", {"action": "owner.changed"})
    publish_user_event(
        list(conversation.memberships.values_list("member_user_id", flat=True)),
        "conversation.updated",
        {"conversationId": conversation.conversation_id},
    )
    write_audit_log("conversation.owner.transfer", user.user_id, "conversation", conversation.conversation_id, {"newOwnerId": new_owner_id})
    return _serialize_conversation(conversation, user)


def set_admin_role(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    operate_user_id = require_int(payload.get("operateUserId"), "operateUserId")
    op_type = require_string(payload.get("opType"), "opType", max_length=16)
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if conversation.owner_id != user.user_id:
        raise APIError(3, "Forbidden", 403)
    target_membership = ConversationMembers.objects.filter(conversation=conversation, member_user_id=operate_user_id).first()
    if target_membership is None:
        raise APIError(-4, "Member not found", 404)
    if target_membership.role == ConversationMembers.ROLE_OWNER:
        raise APIError(3, "Cannot change owner admin role", 403)

    target_membership.role = ConversationMembers.ROLE_ADMIN if op_type == "set" else ConversationMembers.ROLE_MEMBER
    target_membership.save(update_fields=["role"])
    publish_user_event(
        list(conversation.memberships.values_list("member_user_id", flat=True)),
        "conversation.updated",
        {"conversationId": conversation.conversation_id},
    )
    write_audit_log("conversation.admin.update", user.user_id, "conversation", conversation.conversation_id, {"memberId": operate_user_id, "opType": op_type})
    return _serialize_conversation(conversation, user)


def post_notice(user: User, payload: dict) -> dict:
    conversation_id = require_int(payload.get("conversationId"), "conversationId")
    text = require_string(payload.get("text"), "text", max_length=500)
    membership = _get_membership(user, conversation_id)
    conversation = membership.conversation
    if membership.role not in {ConversationMembers.ROLE_OWNER, ConversationMembers.ROLE_ADMIN}:
        raise APIError(3, "Forbidden", 403)

    from message.services import create_system_message

    create_system_message(conversation, text, {"action": "notice"})
    publish_user_event(
        list(conversation.memberships.values_list("member_user_id", flat=True)),
        "conversation.updated",
        {"conversationId": conversation.conversation_id},
    )
    write_audit_log("conversation.notice.post", user.user_id, "conversation", conversation.conversation_id, {"text": text})
    return _serialize_conversation(conversation, user)
