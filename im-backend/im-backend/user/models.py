from datetime import timedelta

from django.db import models
from django.utils import timezone


class User(models.Model):
    user_id = models.BigAutoField(primary_key=True)
    user_name = models.CharField(max_length=40, unique=True)
    display_name = models.CharField(max_length=80, blank=True)
    password = models.CharField(max_length=255)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=32, blank=True)
    title = models.CharField(max_length=80, blank=True)
    department = models.CharField(max_length=80, blank=True)
    bio = models.TextField(blank=True)
    status_message = models.CharField(max_length=120, blank=True)
    avatar_url = models.URLField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)
    last_active_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("user_name",)
        indexes = [
            models.Index(fields=["user_name"]),
            models.Index(fields=["display_name"]),
        ]

    def save(self, *args, **kwargs):
        if not self.display_name:
            self.display_name = self.user_name
        super().save(*args, **kwargs)

    @property
    def presence(self) -> str:
        if self.last_active_at >= timezone.now() - timedelta(minutes=5):
            return "online"
        return "recent"

    def touch_last_active(self):
        self.last_active_at = timezone.now()
        self.save(update_fields=["last_active_at"])

    def serialize_summary(self) -> dict:
        return {
            "userId": self.user_id,
            "user_id": self.user_id,
            "username": self.user_name,
            "displayName": self.display_name,
            "avatarUrl": self.avatar_url,
            "avatar": self.avatar_url,
            "title": self.title,
            "department": self.department,
            "statusMessage": self.status_message,
            "presence": self.presence,
        }

    def serialize_profile(self) -> dict:
        return {
            **self.serialize_summary(),
            "email": self.email,
            "phone": self.phone,
            "bio": self.bio,
            "isActive": self.is_active,
            "createdAt": self.created_at.isoformat(),
            "lastActiveAt": self.last_active_at.isoformat(),
        }

    def __str__(self) -> str:
        return self.user_name
