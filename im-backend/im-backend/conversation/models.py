from django.db import models
from django.utils import timezone


class Conversation(models.Model):
    TYPE_DIRECT = "direct"
    TYPE_GROUP = "group"
    TYPE_CHOICES = [
        (TYPE_DIRECT, "Direct Chat"),
        (TYPE_GROUP, "Group Chat"),
    ]

    conversation_id = models.BigAutoField(primary_key=True)
    conversation_name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    conversation_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_GROUP)
    is_discoverable = models.BooleanField(default=True)
    owner = models.ForeignKey("user.User", on_delete=models.SET_NULL, related_name="owned_conversations", null=True, blank=True)
    direct_key = models.CharField(max_length=64, unique=True, null=True, blank=True)
    avatar_url = models.URLField(blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    members = models.ManyToManyField(
        "user.User",
        through="ConversationMembers",
        through_fields=("conversation", "member_user"),
        related_name="conversations",
    )

    class Meta:
        ordering = ("-updated_at", "-conversation_id")
        indexes = [
            models.Index(fields=["conversation_type", "updated_at"]),
            models.Index(fields=["owner", "updated_at"]),
        ]

    def __str__(self) -> str:
        return f"{self.conversation_type}:{self.conversation_name}"


class ConversationMembers(models.Model):
    ROLE_OWNER = "owner"
    ROLE_ADMIN = "admin"
    ROLE_MEMBER = "member"
    ROLE_CHOICES = [
        (ROLE_OWNER, "Owner"),
        (ROLE_ADMIN, "Admin"),
        (ROLE_MEMBER, "Member"),
    ]

    membership_id = models.BigAutoField(primary_key=True)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="memberships")
    member_user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="conversation_memberships")
    role = models.CharField(max_length=16, choices=ROLE_CHOICES, default=ROLE_MEMBER)
    joined_at = models.DateTimeField(default=timezone.now)
    last_read_at = models.DateTimeField(null=True, blank=True)
    is_pinned = models.BooleanField(default=False)
    is_muted = models.BooleanField(default=False)
    is_archived = models.BooleanField(default=False)

    class Meta:
        ordering = ("joined_at", "membership_id")
        unique_together = ("conversation", "member_user")
        indexes = [
            models.Index(fields=["member_user", "conversation"]),
            models.Index(fields=["member_user", "is_archived", "is_pinned"]),
            models.Index(fields=["conversation", "role"]),
        ]

    def serialize_member(self) -> dict:
        return {
            **self.member_user.serialize_summary(),
            "role": self.role,
            "isAdmin": self.role == self.ROLE_ADMIN,
            "readIndex": int(self.last_read_at.timestamp() * 1000) if self.last_read_at else 0,
            "joinedAt": self.joined_at.isoformat(),
            "lastReadAt": self.last_read_at.isoformat() if self.last_read_at else None,
        }


class ConversationJoinRequest(models.Model):
    TYPE_MEMBER_INVITE = "member_invite"
    TYPE_SELF_JOIN = "self_join"
    TYPE_CHOICES = [
        (TYPE_MEMBER_INVITE, "Member Invite Request"),
        (TYPE_SELF_JOIN, "Self Join Request"),
    ]

    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_DECLINED = "declined"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_DECLINED, "Declined"),
    ]

    request_id = models.BigAutoField(primary_key=True)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="join_requests")
    requester_user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="requested_group_joins")
    target_user = models.ForeignKey(
        "user.User",
        on_delete=models.CASCADE,
        related_name="targeted_group_join_requests",
        null=True,
        blank=True,
    )
    request_type = models.CharField(max_length=32, choices=TYPE_CHOICES, default=TYPE_MEMBER_INVITE)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    note = models.CharField(max_length=255, blank=True)
    reviewed_by = models.ForeignKey(
        "user.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="reviewed_group_join_requests",
    )
    created_at = models.DateTimeField(default=timezone.now)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-request_id")
        indexes = [
            models.Index(fields=["conversation", "status"]),
            models.Index(fields=["requester_user", "status"]),
            models.Index(fields=["target_user", "status"]),
        ]

    def serialize(self) -> dict:
        if self.request_type == self.TYPE_MEMBER_INVITE and self.target_user:
            summary = f"{self.requester_user.display_name} 申请邀请 {self.target_user.display_name} 入群"
        else:
            summary = f"{self.requester_user.display_name} 申请加入群聊"

        return {
            "requestId": self.request_id,
            "conversationId": self.conversation_id,
            "requestType": self.request_type,
            "status": self.status,
            "note": self.note,
            "summary": summary,
            "requester": self.requester_user.serialize_summary(),
            "targetUser": self.target_user.serialize_summary() if self.target_user else None,
            "reviewedBy": self.reviewed_by.serialize_summary() if self.reviewed_by else None,
            "createdAt": self.created_at.isoformat(),
            "requestTime": int(self.created_at.timestamp() * 1000),
            "respondedAt": self.responded_at.isoformat() if self.responded_at else None,
        }
