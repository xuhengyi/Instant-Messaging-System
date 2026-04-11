from django.test import TestCase

from utils.test_utils import api_get, api_post, assert_success, auth_headers, create_user


class ConversationTests(TestCase):
    def test_create_update_and_list_group_conversation(self):
        owner = create_user("owner", display_name="Owner")
        member = create_user("member", display_name="Member")

        create_response = api_post(
            self.client,
            "/conversation/create",
            {
                "conversationName": "Launch War Room",
                "description": "Critical incident coordination",
                "memberIds": [member.user_id],
            },
            auth_headers(owner),
        )
        create_body = assert_success(self, create_response)
        conversation_id = create_body["conversation"]["conversationId"]
        self.assertEqual(create_body["conversation"]["conversationType"], "group")

        update_response = api_post(
            self.client,
            "/conversation/update",
            {
                "conversationId": conversation_id,
                "conversationName": "Launch Command Center",
                "description": "Updated scope",
            },
            auth_headers(owner),
        )
        update_body = assert_success(self, update_response)
        self.assertEqual(update_body["conversation"]["conversationName"], "Launch Command Center")

        list_body = assert_success(self, api_get(self.client, "/conversation/list", headers=auth_headers(member)))
        self.assertEqual(list_body["conversations"][0]["conversationId"], conversation_id)

    def test_invite_vs_request_flow(self):
        owner = create_user("owner", display_name="Owner")
        member = create_user("member", display_name="Member")
        outsider = create_user("outsider", display_name="Outsider")

        create_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/create",
                {
                    "conversationName": "Team Space",
                    "memberIds": [member.user_id],
                },
                auth_headers(owner),
            ),
        )
        conversation_id = create_body["conversation"]["conversationId"]

        request_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/invite",
                {"conversationId": conversation_id, "inviteUserId": outsider.user_id},
                auth_headers(member),
            ),
        )
        self.assertEqual(request_body["mode"], "request")
        request_id = request_body["request"]["requestId"]

        pending_body = assert_success(
            self,
            api_get(
                self.client,
                "/conversation/requests",
                {"conversationId": conversation_id},
                auth_headers(owner),
            ),
        )
        self.assertEqual(len(pending_body["requests"]), 1)

        accept_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/accept",
                {"conversationId": conversation_id, "requestId": request_id, "action": "accept"},
                auth_headers(owner),
            ),
        )
        member_ids = [item["userId"] for item in accept_body["conversation"]["members"]]
        self.assertIn(outsider.user_id, member_ids)

    def test_discover_and_self_join_request_flow(self):
        owner = create_user("owner2", display_name="Owner Two")
        applicant = create_user("applicant", display_name="Applicant")

        create_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/create",
                {
                    "conversationName": "Open Group",
                    "description": "A visible team space",
                    "memberIds": [],
                    "isDiscoverable": True,
                },
                auth_headers(owner),
            ),
        )
        conversation_id = create_body["conversation"]["conversationId"]

        discover_body = assert_success(
            self,
            api_get(self.client, "/conversation/discover", headers=auth_headers(applicant)),
        )
        self.assertEqual(discover_body["conversations"][0]["conversationId"], conversation_id)

        request_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/request/create",
                {"conversationId": conversation_id, "note": "I'd like to join"},
                auth_headers(applicant),
            ),
        )

        pending_body = assert_success(
            self,
            api_get(
                self.client,
                "/conversation/requests",
                {"conversationId": conversation_id},
                auth_headers(owner),
            ),
        )
        self.assertEqual(pending_body["requests"][0]["requestId"], request_body["request"]["requestId"])

        accepted = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/accept",
                {"conversationId": conversation_id, "requestId": request_body["request"]["requestId"], "action": "accept"},
                auth_headers(owner),
            ),
        )
        member_ids = [item["userId"] for item in accepted["conversation"]["members"]]
        self.assertIn(applicant.user_id, member_ids)
