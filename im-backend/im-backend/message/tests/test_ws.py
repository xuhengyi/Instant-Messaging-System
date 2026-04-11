import json

from asgiref.sync import sync_to_async
from channels.testing import ChannelsLiveServerTestCase, WebsocketCommunicator

from backend.asgi import application
from utils.test_utils import api_post, auth_headers, create_user


class WebsocketTests(ChannelsLiveServerTestCase):
    async def test_websocket_receives_message_event(self):
        alice = await sync_to_async(create_user)("alice")
        bob = await sync_to_async(create_user)("bob")

        request_response = await sync_to_async(api_post)(
            self.client,
            "/friend/request/send",
            {"targetUserId": bob.user_id},
            auth_headers(alice),
        )
        request_id = request_response.json()["request"]["requestId"]
        await sync_to_async(api_post)(
            self.client,
            "/friend/request/respond",
            {"requestId": request_id, "action": "accept"},
            auth_headers(bob),
        )

        conversation_response = await sync_to_async(self.client.get)(
            "/conversation/list",
            **auth_headers(bob),
        )
        conversation_id = conversation_response.json()["conversations"][0]["conversationId"]

        communicator = WebsocketCommunicator(application, f"/ws/?token={auth_headers(bob)['HTTP_AUTHORIZATION']}")
        connected, _ = await communicator.connect()
        self.assertTrue(connected)

        ready_event = await communicator.receive_json_from()
        self.assertEqual(ready_event["type"], "session.ready")

        send_response = await sync_to_async(api_post)(
            self.client,
            "/message/send",
            {"conversationId": conversation_id, "messageBody": "real-time ping"},
            auth_headers(alice),
        )
        self.assertEqual(send_response.status_code, 200)

        message_event = await communicator.receive_json_from()
        self.assertEqual(message_event["type"], "message.created")
        self.assertEqual(message_event["message"]["messageBody"], "real-time ping")
        await communicator.disconnect()
