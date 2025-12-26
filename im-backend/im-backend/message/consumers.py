import json

from channels.generic.websocket import AsyncWebsocketConsumer

from user.models import User
from utils.utils_jwt import check_jwt_token
from asgiref.sync import sync_to_async



class ChatConsumer(AsyncWebsocketConsumer):
    async def connect(self) -> None:
        self.user_jwt: str = '='.join(self.scope['query_string'].decode('utf-8').split('=')[1:])
        payload = await sync_to_async(check_jwt_token)(self.user_jwt)

        if payload is None:
            # Invalid JWT
            self.user_id = None
            await self.close()
        else:
            # JWT is valid
            self.user_id: int = int(payload['user_id'])

            # Check user existence
            if not await User.objects.filter(user_id=self.user_id).aexists():
                await self.close()
            else:
                # Accept case
                # add a group named "[user_id]"
                await self.channel_layer.group_add(str(self.user_id), self.channel_name)
                await self.accept()
    
    async def disconnect(self, close_code: int) -> None:
        # remove group
        if self.user_id is not None:
            await self.channel_layer.group_discard(str(self.user_id), self.channel_name)

    async def message(self, event) -> None:
        await self.send(text_data=json.dumps(event))

