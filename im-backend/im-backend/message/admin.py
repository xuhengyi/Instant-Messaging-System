from django.contrib import admin
from .models import Message, MessageReceipt

admin.site.register(Message)
admin.site.register(MessageReceipt)
