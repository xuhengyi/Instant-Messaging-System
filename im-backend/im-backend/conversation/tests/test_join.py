from django.test import TestCase

from utils.test_utils import api_get, api_post, assert_success, auth_headers, create_user


class ConversationMembershipTests(TestCase):
    def test_add_member_and_preferences(self):
        owner = create_user("owner")
        member = create_user("member")
        newcomer = create_user("newcomer")

        create_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/create",
                {"conversationName": "Project Atlas", "memberIds": [member.user_id]},
                auth_headers(owner),
            ),
        )
        conversation_id = create_body["conversation"]["conversationId"]

        add_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/member/add",
                {"conversationId": conversation_id, "memberIds": [newcomer.user_id]},
                auth_headers(owner),
            ),
        )
        self.assertEqual(len(add_body["conversation"]["members"]), 3)

        preference_body = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/preferences",
                {"conversationId": conversation_id, "isPinned": True, "isMuted": True},
                auth_headers(newcomer),
            ),
        )
        self.assertTrue(preference_body["conversation"]["preferences"]["isPinned"])
        self.assertTrue(preference_body["conversation"]["preferences"]["isMuted"])

        assert_success(
            self,
            api_post(
                self.client,
                "/conversation/markread",
                {"conversationId": conversation_id, "readIndex": 1000},
                auth_headers(newcomer),
            ),
        )
        newer_read = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/markread",
                {"conversationId": conversation_id, "readIndex": 2000},
                auth_headers(newcomer),
            ),
        )
        older_read = assert_success(
            self,
            api_post(
                self.client,
                "/conversation/markread",
                {"conversationId": conversation_id, "readIndex": 1000},
                auth_headers(newcomer),
            ),
        )
        newer_member = next(member for member in newer_read["conversation"]["members"] if member["userId"] == newcomer.user_id)
        older_member = next(member for member in older_read["conversation"]["members"] if member["userId"] == newcomer.user_id)
        self.assertEqual(newer_member["readIndex"], older_member["readIndex"])
