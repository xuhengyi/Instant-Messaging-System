from django.db import models

from conversation.models import Conversation
from user.models import User
from utils import utils_time
# Create your models here.

class Message(models.Model):
    message_id = models.BigAutoField(primary_key=True)
    message_body = models.TextField()
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    create_time = models.FloatField(default = utils_time.get_timestamp)
    sender_id = models.BigIntegerField()
    def serialize(self):
        return {
            "messageId": self.message_id,
            "messageBody": self.message_body,
            "conversationId": self.conversation_id,
            "createTime": int(self.create_time * 1000),
            "senderId": self.sender_id
        }

class UserMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE)
    message = models.ForeignKey(Message, on_delete=models.CASCADE)
    update_time = models.FloatField(default = utils_time.get_timestamp)