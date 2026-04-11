from django.test import TestCase

from utils.test_utils import api_get, assert_error, assert_success, auth_headers, create_user


class DirectoryTests(TestCase):
    def test_directory_search_excludes_current_user(self):
        alice = create_user("alice", display_name="Alice")
        create_user("bob", display_name="Bob Li")
        create_user("carol", display_name="Carol Li")

        response = api_get(
            self.client,
            "/user/directory",
            {"q": "li"},
            auth_headers(alice),
        )
        body = assert_success(self, response)
        usernames = [user["username"] for user in body["users"]]
        self.assertEqual(usernames, ["bob", "carol"])

    def test_directory_search_is_rate_limited(self):
        alice = create_user("alice", display_name="Alice")
        create_user("bob", display_name="Bob Li")
        for _ in range(40):
            assert_success(
                self,
                api_get(
                    self.client,
                    "/friend/search",
                    {"username": "b"},
                    auth_headers(alice),
                ),
            )
        blocked = api_get(
            self.client,
            "/friend/search",
            {"username": "b"},
            auth_headers(alice),
        )
        assert_error(self, blocked, 429, 9)
