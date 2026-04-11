from django.test import TestCase

from utils.test_utils import api_get, api_post, assert_success, auth_headers, create_user


class ContactFlowTests(TestCase):
    def test_send_accept_and_list_contacts(self):
        alice = create_user("alice", display_name="Alice")
        bob = create_user("bob", display_name="Bob")

        request_response = api_post(
            self.client,
            "/friend/request/send",
            {"targetUserId": bob.user_id, "message": "Let us sync on launch."},
            auth_headers(alice),
        )
        request_body = assert_success(self, request_response)
        request_id = request_body["request"]["requestId"]

        inbox_response = api_get(self.client, "/friend/requests", headers=auth_headers(bob))
        inbox_body = assert_success(self, inbox_response)
        self.assertEqual(len(inbox_body["received"]), 1)

        accept_response = api_post(
            self.client,
            "/friend/request/respond",
            {"requestId": request_id, "action": "accept"},
            auth_headers(bob),
        )
        accept_body = assert_success(self, accept_response)
        self.assertIn("conversationId", accept_body)

        alice_contacts = assert_success(self, api_get(self.client, "/friend/list", headers=auth_headers(alice)))
        bob_contacts = assert_success(self, api_get(self.client, "/friend/list", headers=auth_headers(bob)))
        self.assertEqual(len(alice_contacts["contacts"]), 1)
        self.assertEqual(len(bob_contacts["contacts"]), 1)

        repeat_accept = api_post(
            self.client,
            "/friend/request/respond",
            {"requestId": request_id, "action": "accept"},
            auth_headers(bob),
        )
        repeat_body = assert_success(self, repeat_accept)
        self.assertEqual(repeat_body["conversationId"], accept_body["conversationId"])
