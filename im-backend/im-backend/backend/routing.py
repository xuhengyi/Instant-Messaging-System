from django.urls import path

from message import consumers

websocket_urlpatterns = [
    path("ws/events", consumers.ChatConsumer.as_asgi()),
    path("ws/", consumers.ChatConsumer.as_asgi()),
]
