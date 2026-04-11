import json
from urllib.parse import parse_qs

from asgiref.sync import sync_to_async
from channels.generic.websocket import AsyncWebsocketConsumer

from common.auth import decode_token, read_bearer_token
from common.events import user_group_name
from common.metrics import increment
from user.models import User


class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self) -> None:
        params = parse_qs(self.scope["query_string"].decode("utf-8"))
        raw_token = params.get("token", params.get("user_jwt", [None]))[0]
        payload = await sync_to_async(decode_token)(read_bearer_token(raw_token))
        if payload is None:
            self.user_id = None
            increment("websocket", "auth", "failure")
            await self.close()
            return

        self.user_id = int(payload["user_id"])
        exists = await User.objects.filter(user_id=self.user_id, is_active=True).aexists()
        if not exists:
            increment("websocket", "auth", "failure")
            await self.close()
            return

        await self.channel_layer.group_add(user_group_name(self.user_id), self.channel_name)
        await self.accept()
        increment("websocket", "connect")
        await self.send(text_data=json.dumps({"type": "session.ready", "userId": self.user_id}))

    async def disconnect(self, close_code: int) -> None:
        if getattr(self, "user_id", None) is not None:
            await self.channel_layer.group_discard(user_group_name(self.user_id), self.channel_name)
            increment("websocket", "disconnect")

    async def push_event(self, event) -> None:
        await self.send(text_data=json.dumps(event["payload"]))
