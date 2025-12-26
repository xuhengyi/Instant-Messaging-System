import datetime
import hashlib
import hmac
import time
import json
import base64
from django.test import TestCase
from django.contrib.auth.hashers import make_password
from django.http import HttpResponse
from user.models import User
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from utils.test_utils import generate_jwt_token, check_code, post_json, switch_type

LOGIN_URL = '/user/login'
REGISTER_URL = '/user/register'
DELETE_URL = '/user/user_delete'
LOGOUT_URL = '/user/logout'

TEST_USER_NAME = 'tosmic'
TEST_PASSWORD = '123456'
TEST_EMAIL = '123@example.com'
TEST_PHONE = 654321

# Create your tests here.
class UserLoginTests(TestCase):
    def setUp(self):
        test_user = User.objects.create(user_name=TEST_USER_NAME, password=make_password(TEST_PASSWORD), email=TEST_EMAIL, phone=TEST_PHONE)
        self.user = test_user
        self.test_user_id = test_user.user_id
        self.avatar = test_user.gravatar_url()

    # tests
    # wrong method
    def test_wrong_method(self):
        res = self.client.get(LOGIN_URL)
        check_code(self, res, 405, -3)

        res = self.client.get(REGISTER_URL)
        check_code(self, res, 405, -3)

        res = self.client.get(DELETE_URL)
        check_code(self, res, 405, -3)

        res = self.client.post(LOGOUT_URL)
        check_code(self, res, 405, -3)

    # login
    def test_login_existing_user_correct_password(self):
        data = {"username": TEST_USER_NAME, "password": TEST_PASSWORD}
        res = post_json(self.client, LOGIN_URL, data)
        check_code(self, res, 200, 0)
        self.assertTrue(res.json()['token'].count('.') == 2)

    def test_login_existing_user_wrong_password(self):
        data = {"username": TEST_USER_NAME, "password": "wrong-password"}
        res = post_json(self.client, LOGIN_URL, data)
        check_code(self, res, 401, 2)

    def test_login_404(self):
        data = {"username": "aaa", "password": TEST_PASSWORD}
        res = post_json(self.client, LOGIN_URL, data)
        check_code(self, res, 404, -4)

    # register
    def test_register_new_user(self):
        data = {"username": "NewUser", "password": "123456"}
        res = post_json(self.client, REGISTER_URL, data)
        check_code(self, res, 200, 0)
        self.assertTrue(User.objects.filter(user_name="NewUser").exists())

    def test_register_exist_user(self):
        data = {"username": TEST_USER_NAME, "password": "wrong-password"}
        res = post_json(self.client, REGISTER_URL, data)
        check_code(self, res, 400, -1)

    # delete
    # !!! All HttpRequest header should follow this: {"HTTP_AUTHORIZATION": str} in unit test !!!
    # !!! django's request.header.get(str) will automatically convert the param into "HTTP_PARAM", so the param should be "Authorization" in backend !!!
    def test_delete_success(self):
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, DELETE_URL, data, headers, method='DELETE')
        check_code(self, res, 200, 0)
        self.assertFalse(User.objects.filter(user_name = TEST_USER_NAME).exists())
        # reset
        test_user = User.objects.create(user_name=TEST_USER_NAME, password=make_password(TEST_PASSWORD))
        self.test_user_id = test_user.user_id

    def test_delete_invalid_jwt(self):
        headers = {"HTTP_AUTHORIZATION": "Invalid JWT"}
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, DELETE_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_delete_expired_jwt(self):
        payload = {
            "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
            "exp": int(time.time()) - EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        data = {"user_id": self.test_user_id}
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, DELETE_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_delete_missing_jwt(self):
        headers = {}
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, DELETE_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_delete_others(self):
        data = {"user_id": self.test_user_id}
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": -1
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, DELETE_URL, data, headers, method='DELETE')
        check_code(self, res, 403, 3)
        self.assertTrue(User.objects.filter(user_name = TEST_USER_NAME).exists())

    # logout
    def test_logout_success(self):
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, LOGOUT_URL, data, headers, method='DELETE')
        check_code(self, res, 200, 0)

    def test_logout_invalid_jwt(self):
        headers = {"HTTP_AUTHORIZATION": "Invalid JWT"}
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, LOGOUT_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_logout_expired_jwt(self):
        payload = {
            "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
            "exp": int(time.time()) - EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        data = {"user_id": self.test_user_id}
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, LOGOUT_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_logout_missing_jwt(self):
        headers = {}
        data = {"user_id": self.test_user_id}
        res = post_json(self.client, LOGOUT_URL, data, headers, method='DELETE')
        check_code(self, res, 401, 2)

    def test_logout_others(self):
        data = {"user_id": self.test_user_id}
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": -1
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, LOGOUT_URL, data, headers, method='DELETE')
        check_code(self, res, 403, 3)