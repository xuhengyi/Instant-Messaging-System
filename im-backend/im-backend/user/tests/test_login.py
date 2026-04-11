from django.test import TestCase

from utils.test_utils import api_delete, api_post, assert_error, assert_success, create_user


class AuthTests(TestCase):
    def test_register_login_and_profile_update(self):
        register_response = api_post(
            self.client,
            "/user/register",
            {"username": "alice", "password": "secret123", "displayName": "Alice Chen"},
        )
        register_body = assert_success(self, register_response)
        self.assertEqual(register_body["user"]["displayName"], "Alice Chen")

        login_response = api_post(
            self.client,
            "/user/login",
            {"username": "alice", "password": "secret123"},
        )
        login_body = assert_success(self, login_response)
        token = login_body["token"]
        self.assertTrue(token)

        update_response = api_post(
            self.client,
            "/user/profile/update",
            {
                "title": "Engineering Manager",
                "department": "Collaboration",
                "statusMessage": "Reviewing Q2 rollout",
                "currentPassword": "secret123",
                "newPassword": "new-secret123",
            },
            {"HTTP_AUTHORIZATION": token},
        )
        update_body = assert_success(self, update_response)
        self.assertEqual(update_body["user"]["title"], "Engineering Manager")
        self.assertEqual(update_body["user"]["department"], "Collaboration")

        relogin_response = api_post(
            self.client,
            "/user/login",
            {"username": "alice", "password": "new-secret123"},
        )
        assert_success(self, relogin_response)

        delete_fail = api_delete(
            self.client,
            "/user/user_delete",
            {"currentPassword": "bad-pass"},
            {"HTTP_AUTHORIZATION": token},
        )
        assert_error(self, delete_fail, 401, 2)

        delete_ok = api_delete(
            self.client,
            "/user/user_delete",
            {"currentPassword": "new-secret123"},
            {"HTTP_AUTHORIZATION": token},
        )
        assert_success(self, delete_ok)

    def test_login_rejects_wrong_password(self):
        create_user("alice")
        response = api_post(self.client, "/user/login", {"username": "alice", "password": "wrong"})
        assert_error(self, response, 401, 2)
