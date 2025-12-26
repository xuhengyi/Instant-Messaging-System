# Create your tests here.
from channels.testing import ChannelsLiveServerTestCase, WebsocketCommunicator
from backend.asgi import application
from asgiref.sync import sync_to_async
from django.contrib.auth.hashers import make_password

from conversation.models import Conversation
from message.models import Message
from user.models import User
from utils.test_utils import check_code
from utils.utils_jwt import generate_jwt_token
from utils.utils_request import request_success



class TestWebsocket(ChannelsLiveServerTestCase):
    async def test_receive_message(self):
        # !Note that here quering database or make http/ws request must be in await+async method

        async_post = sync_to_async(self.client.post)

        # Create test users:
        sender = await User.objects.acreate(user_name='sender', password=make_password('123'))
        receiver = await User.objects.acreate(user_name='receiver', password=make_password('123'))

        # Create a group chat:
        group_chat = await Conversation.objects.acreate(
            conversation_name='test',
            conversation_type='group',
            owner=sender
            )
        
        # asave() and aset() will raise error, probably not supported
        await sync_to_async(group_chat.members.set)([sender, receiver])
        await sync_to_async(group_chat.save)()

        # Generate jwt for users
        sender_jwt = generate_jwt_token(sender.user_id)
        receiver_jwt = generate_jwt_token(receiver.user_id)

        # Connect to ws
        communicator = WebsocketCommunicator(application, f"/ws/?user_jwt="+receiver_jwt)
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        # Send message
        message = {
            'userId': sender.user_id,
            'conversationId': group_chat.conversation_id,
            'messageBody': 'test'
        }
        res = await async_post("/message/send", data=message, content_type="application/json", HTTP_AUTHORIZATION=sender_jwt)
        check_code(self, res, 200, 0)

        message = await Message.objects.all().afirst()

        # Check receive 
        response = await communicator.receive_json_from()
        self.assertEqual(response, {'type': 'message', 'message': message.serialize()})
        await communicator.disconnect()

    async def test_invalid_jwt(self):
        # Connect to ws
        communicator = WebsocketCommunicator(application, f"/ws/?user_jwt=Invalid_jwt")
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

    async def test_user_not_exist(self):
        # Now there's no user in database, so user_id=1 DNE
        dne_user_jwt = generate_jwt_token(1)

        # Connect to ws
        communicator = WebsocketCommunicator(application, f"/ws/?user_jwt="+dne_user_jwt)
        connected, _ = await communicator.connect()
        self.assertFalse(connected)

        