from django.contrib import admin
from .models import Conversation, ConversationJoinRequest, ConversationMembers

admin.site.register(Conversation)
admin.site.register(ConversationMembers)
admin.site.register(ConversationJoinRequest)
