from django.db import models
from django.utils import timezone


class FriendRequest(models.Model):
    STATUS_PENDING = "pending"
    STATUS_ACCEPTED = "accepted"
    STATUS_DECLINED = "declined"
    STATUS_CANCELLED = "cancelled"
    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_ACCEPTED, "Accepted"),
        (STATUS_DECLINED, "Declined"),
        (STATUS_CANCELLED, "Cancelled"),
    ]

    request_id = models.BigAutoField(primary_key=True)
    sender = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="sent_friend_requests")
    receiver = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="received_friend_requests")
    request_message = models.CharField(max_length=255, blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default=STATUS_PENDING)
    created_at = models.DateTimeField(default=timezone.now)
    responded_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("-created_at", "-request_id")
        indexes = [
            models.Index(fields=["sender", "status"]),
            models.Index(fields=["receiver", "status"]),
        ]

    def serialize(self) -> dict:
        return {
            "requestId": self.request_id,
            "sender": self.sender.serialize_summary(),
            "receiver": self.receiver.serialize_summary(),
            "message": self.request_message,
            "status": self.status,
            "createdAt": self.created_at.isoformat(),
            "respondedAt": self.responded_at.isoformat() if self.responded_at else None,
        }


class Friend(models.Model):
    contact_id = models.BigAutoField(primary_key=True)
    owner_user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="contacts")
    friend_user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="contact_of")
    conversation = models.ForeignKey(
        "conversation.Conversation",
        on_delete=models.SET_NULL,
        related_name="linked_contacts",
        null=True,
        blank=True,
    )
    alias = models.CharField(max_length=80, blank=True)
    category = models.CharField(max_length=64, default="Colleagues")
    is_favorite = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("friend_user__display_name", "friend_user__user_name")
        unique_together = ("owner_user", "friend_user")
        indexes = [
            models.Index(fields=["owner_user", "friend_user"]),
            models.Index(fields=["owner_user", "category"]),
        ]

    def serialize(self) -> dict:
        friend = self.friend_user.serialize_summary()
        return {
            "contactId": self.contact_id,
            "conversationId": self.conversation_id,
            "alias": self.alias,
            "category": self.category,
            "isFavorite": self.is_favorite,
            "displayName": self.alias or self.friend_user.display_name,
            **friend,
        }
