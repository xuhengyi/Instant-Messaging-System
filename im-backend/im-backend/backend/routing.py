# backend/routing.py
from django.urls import path

from message import consumers

websocket_urlpatterns = [
    path("ws/", consumers.ChatConsumer.as_asgi()),
]