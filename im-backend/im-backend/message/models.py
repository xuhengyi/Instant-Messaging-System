from django.db import models
from django.db.models import Q
from django.utils import timezone


class Message(models.Model):
    TYPE_TEXT = "text"
    TYPE_IMAGE = "image"
    TYPE_FILE = "file"
    TYPE_LINK = "link"
    TYPE_SYSTEM = "system"
    TYPE_CHOICES = [
        (TYPE_TEXT, "Text"),
        (TYPE_IMAGE, "Image"),
        (TYPE_FILE, "File"),
        (TYPE_LINK, "Link"),
        (TYPE_SYSTEM, "System"),
    ]

    message_id = models.BigAutoField(primary_key=True)
    conversation = models.ForeignKey("conversation.Conversation", on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey("user.User", on_delete=models.SET_NULL, null=True, blank=True, related_name="sent_messages")
    message_type = models.CharField(max_length=16, choices=TYPE_CHOICES, default=TYPE_TEXT)
    client_message_id = models.CharField(max_length=64, blank=True)
    body = models.TextField()
    reply_to = models.ForeignKey("self", on_delete=models.SET_NULL, null=True, blank=True, related_name="replies")
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    edited_at = models.DateTimeField(null=True, blank=True)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ("created_at", "message_id")
        constraints = [
            models.UniqueConstraint(
                fields=["sender", "client_message_id"],
                condition=~Q(client_message_id=""),
                name="unique_client_message_per_sender",
            )
        ]
        indexes = [
            models.Index(fields=["conversation", "created_at", "message_id"]),
            models.Index(fields=["conversation", "message_type", "created_at"]),
        ]

    def serialize(self) -> dict:
        return {
            "messageId": self.message_id,
            "conversationId": self.conversation_id,
            "senderId": self.sender_id,
            "sender": self.sender.serialize_summary() if self.sender else None,
            "messageType": self.message_type,
            "clientMessageId": self.client_message_id,
            "messageBody": "[message deleted]" if self.deleted_at else self.body,
            "replyToId": self.reply_to_id,
            "metadata": self.metadata,
            "isEdited": self.edited_at is not None,
            "isDeleted": self.deleted_at is not None,
            "createdAt": self.created_at.isoformat(),
            "createTime": int(self.created_at.timestamp() * 1000),
            "updatedAt": self.updated_at.isoformat(),
            "updatedTime": int(self.updated_at.timestamp() * 1000),
            "editedAt": self.edited_at.isoformat() if self.edited_at else None,
            "deletedAt": self.deleted_at.isoformat() if self.deleted_at else None,
            "replies": self.reply_to_id,
        }


class MessageReceipt(models.Model):
    receipt_id = models.BigAutoField(primary_key=True)
    message = models.ForeignKey(Message, on_delete=models.CASCADE, related_name="message_receipts")
    user = models.ForeignKey("user.User", on_delete=models.CASCADE, related_name="message_receipts")
    delivered_at = models.DateTimeField(default=timezone.now)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        unique_together = ("message", "user")
        indexes = [
            models.Index(fields=["user", "read_at"]),
            models.Index(fields=["message", "user"]),
        ]
