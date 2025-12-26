from django.db import models
from conversation.models import Conversation
from utils import utils_time
from utils.utils_request import return_field
from utils.utils_require import MAX_CHAR_LENGTH, MAX_PASSWD_LENGTH, MAX_PHONE_LENGTH, MAX_USERNAME_LENGTH
from django_cryptography.fields import encrypt
from user.models import User
import hashlib
import random, string
# Create your models here.

class Friend(models.Model):
    # from user_id to friend_user_id
    user_id = models.ForeignKey(User, on_delete = models.CASCADE, related_name='req_sent+')
    friend_user_id = models.ForeignKey(User, on_delete = models.CASCADE, related_name ='req_recv+')
    update_time = models.FloatField(default=utils_time.get_timestamp)
    accepted = models.BooleanField()
    tag = models.CharField(max_length=MAX_CHAR_LENGTH, default='')
    conversation = models.ForeignKey(Conversation, on_delete = models.CASCADE, related_name = "friends", null=True)

    class Meta:
        indexes = [models.Index(fields=["user_id"])]
        unique_together = ('user_id', 'friend_user_id')

    def add_tag(self, tag = 'default'):
        if self.accepted:
            self.tag = tag
        # FIXME: enclose `else`

    def serialize(self):
        # @return info for request sender
        sender = self.user_id
        return {
            "user_id": sender.user_id,
            "username": sender.user_name,
            "avatar": sender.gravatar_url(),
        }

    def friend_serialize(self):
        friend = self.friend_user_id
        return {
            "user_id": friend.user_id,
            "username": friend.user_name,
            "avatar": friend.gravatar_url(),
            "group": self.tag
        }

    def save(self ,*args, **kargs):
        if self.accepted and self.tag == '':
            self.tag = 'default'
        super().save(*args, **kargs)

    def __str__(self) -> str:
        return self.user_id