from django.test import TestCase

from utils.test_utils import api_get, api_post, assert_success, auth_headers, create_user


class MessageTests(TestCase):
    def setUp(self):
        self.alice = create_user("alice")
        self.bob = create_user("bob")
        request_body = assert_success(
            self,
            api_post(
                self.client,
                "/friend/request/send",
                {"targetUserId": self.bob.user_id},
                auth_headers(self.alice),
            ),
        )
        assert_success(
            self,
            api_post(
                self.client,
                "/friend/request/respond",
                {"requestId": request_body["request"]["requestId"], "action": "accept"},
                auth_headers(self.bob),
            ),
        )
        self.conversation_id = assert_success(
            self,
            api_get(self.client, "/conversation/list", headers=auth_headers(self.alice)),
        )["conversations"][0]["conversationId"]

    def test_send_edit_delete_and_list_messages(self):
        send_body = assert_success(
            self,
            api_post(
                self.client,
                "/message/send",
                {"conversationId": self.conversation_id, "messageBody": "hello team"},
                auth_headers(self.alice),
            ),
        )
        message_id = send_body["message"]["messageId"]

        edit_body = assert_success(
            self,
            api_post(
                self.client,
                "/message/edit",
                {"messageId": message_id, "messageBody": "hello team, updated"},
                auth_headers(self.alice),
            ),
        )
        self.assertTrue(edit_body["message"]["isEdited"])

        list_body = assert_success(
            self,
            api_get(
                self.client,
                "/message/list",
                {"conversationId": self.conversation_id},
                auth_headers(self.bob),
            ),
        )
        self.assertEqual(len(list_body["messages"]), 1)
        self.assertEqual(list_body["messages"][0]["messageBody"], "hello team, updated")

        delete_body = assert_success(
            self,
            api_post(
                self.client,
                "/message/delete",
                {"messageId": message_id},
                auth_headers(self.alice),
            ),
        )
        self.assertTrue(delete_body["message"]["isDeleted"])

    def test_send_is_idempotent_with_client_message_id_and_searchable(self):
        send_body = assert_success(
            self,
            api_post(
                self.client,
                "/message/send",
                {
                    "conversationId": self.conversation_id,
                    "messageBody": "incident bridge https://example.com",
                    "messageType": "link",
                    "clientMessageId": "client-msg-1",
                },
                auth_headers(self.alice),
            ),
        )
        repeated_body = assert_success(
            self,
            api_post(
                self.client,
                "/message/send",
                {
                    "conversationId": self.conversation_id,
                    "messageBody": "incident bridge https://example.com",
                    "messageType": "link",
                    "clientMessageId": "client-msg-1",
                },
                auth_headers(self.alice),
            ),
        )
        self.assertEqual(send_body["message"]["messageId"], repeated_body["message"]["messageId"])

        search_body = assert_success(
            self,
            api_get(
                self.client,
                "/message/search",
                {"conversationId": self.conversation_id, "q": "incident"},
                auth_headers(self.bob),
            ),
        )
        self.assertEqual(len(search_body["messages"]), 1)
        self.assertEqual(search_body["messages"][0]["messageType"], "link")
