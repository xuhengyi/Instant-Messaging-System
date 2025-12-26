from django.db import models
from utils import utils_time
from utils.utils_require import MAX_USERNAME_LENGTH
from user.models import User


# Create your models here.
class Conversation(models.Model):
    TYPE_CHOICES = [
        ('private', 'Private Chat'),
        ('group', 'Group Chat'),
    ]
    conversation_id = models.BigAutoField(primary_key=True)
    conversation_name = models.CharField(max_length=MAX_USERNAME_LENGTH)
    created_time = models.FloatField(default=utils_time.get_timestamp)
    update_time = models.FloatField(default=utils_time.get_timestamp)
    conversation_type = models.CharField(max_length=10, choices=TYPE_CHOICES, default='group')
    owner = models.ForeignKey(User, on_delete=models.CASCADE, related_name="owned_group") # group owner
    members = models.ManyToManyField(to=User, 
                                     through="ConversationMembers", 
                                     through_fields=("conversation", "member_user"))
    def serialize(self):
        return {
            "conversationId": self.conversation_id,
            "conversationName": self.conversation_name,
            "conversationType": self.conversation_type,
            "members": [
                {
                    "userId": user.user_id,
                    "username": user.user_name,
                    "avatar": user.gravatar_url()
                } for user in self.members.all()
            ]
        }

class ConversationMembers(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    member_user = models.ForeignKey(User, on_delete=models.CASCADE)
    join_time = models.FloatField(default=utils_time.get_timestamp)
    update_time = models.FloatField(default=utils_time.get_timestamp)
    is_admin = models.BooleanField(default=False) # group admin
    read_index = models.FloatField(default=0)