import datetime
import hashlib
import hmac
import time
import json
import base64
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
from user.models import User
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from utils.test_utils import generate_jwt_token, check_code, post_json, switch_type
from functools import wraps

INFO_URL = '/user/info'
PRIVATE_URL = '/user/private'
EDIT_URL = '/user/edit'
RENAME_URL = '/user/rename'

TEST_USER_NAME = 'tosmic'
TEST_PASSWORD = '123456'
TEST_EMAIL = '123@example.com'
TEST_PHONE = '654321'

class UserInfoTests(TestCase):
    def setUp(self):
        test_user = User.objects.create(user_name=TEST_USER_NAME, password=make_password(TEST_PASSWORD), email=TEST_EMAIL, phone=TEST_PHONE)
        self.user = test_user
        self.test_user_id = test_user.user_id
        self.avatar = test_user.gravatar_url()
        self.new_user = User.objects.create(user_name = "aaa", password = make_password("123"))

    # wrong method
    def test_wrong_method(self):
        res = self.client.post(INFO_URL)
        check_code(self, res, 405, -3)

        res = self.client.post(PRIVATE_URL)
        check_code(self, res, 405, -3)

        res = self.client.get(EDIT_URL)
        check_code(self, res, 405, -3)

        res = self.client.get(RENAME_URL)
        check_code(self, res, 405, -3)

    # user info
    def test_user_info_success(self):
        res = post_json(self.client, url=INFO_URL, data={"user_id": self.test_user_id}, method='GET')
        check_code(self, res, 200, 0)
        self.assertJSONEqual(res.content, {
            'code': 0,
            'info': 'Succeed',
            "username": TEST_USER_NAME,
            "avatar": self.avatar})

    def test_user_info_404(self):
        res = post_json(self.client, url=INFO_URL, data={"user_id": 100}, method='GET')
        check_code(self, res, 404, -4)

    def test_user_info_id_int(self):
        res = post_json(self.client, url=INFO_URL, data={"user_id": 'abc'}, method='GET')
        self.assertNotEqual(res.json()['code'], 0)
        self.assertNotEqual(res.status_code, 200)

    # user private
    def test_user_private_success(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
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
        res = post_json(self.client, url, data, headers, method='GET')
        check_code(self, res, 200, 0)
        self.assertJSONEqual(res.content, {
            "code": 0,
            "info": "Succeed",
            "email": TEST_EMAIL,
            "phone": TEST_PHONE
        })

    def test_user_private_404(self):
        url = PRIVATE_URL
        data = {"user_id": 100}
        res = post_json(self.client, url, data, method='GET')
        check_code(self, res, 404, -4)

    def test_user_private_id_int(self):
        url = PRIVATE_URL
        data = {"user_id": 'abc'}
        res = post_json(self.client, url, data, method='GET')
        self.assertNotEqual(res.json()['code'], 0)
        self.assertNotEqual(res.status_code, 200)

    def test_user_private_invalid_jwt(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
        headers = {
            "HTTP_AUTHORIZATION": "Invalid JWT"
        }
        res = post_json(self.client, url, data, headers, method='GET')
        check_code(self, res, 401, 2)

    def test_user_private_expired_jwt(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
        payload = {
            "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
            "exp": int(time.time()) - EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data, headers, method='GET')
        check_code(self, res, 401, 2)

    def test_user_private_missing_jwt(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
        headers = {}
        res = post_json(self.client, url, data, headers, method='GET')
        check_code(self, res, 401, 2)

    def test_user_private_others(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": 100
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data, headers, method='GET')
        check_code(self, res, 401, 2)

    def test_user_private_req(self):
        url = PRIVATE_URL
        data = {"user_id": self.test_user_id}
        data = switch_type(data, ["user_id"], ["int"])
        res = post_json(self.client, url, data, method='GET')
        check_code(self, res, 400, -1)

    # user edit
    def test_user_edit_success(self):
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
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
        res = post_json(self.client, EDIT_URL, data=data, headers=headers)
        check_code(self, res, 200, 0)
        user = User.objects.get(user_id=self.test_user_id)
        self.assertTrue(check_password("New Password", user.password))
        self.assertEqual(user.email, "newemail@example.com")
        self.assertEqual(user.phone, TEST_PHONE+'1')

    def test_user_edit_404(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": 100,
            "password": TEST_PASSWORD,
            "modified": modified
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 404, -4)

    def test_user_edit_req(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }

        data = switch_type(data, ["user_id", "password", "modified"], ["int", "string", "dict"])
        res = post_json(self.client, url, data)
        check_code(self, res, 400, -2)

    def test_user_edit_modified_req(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        modified = switch_type(modified, ["password", "email", "phone"],
                                    ["string", "string", "string"])
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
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
        res = post_json(self.client, EDIT_URL, data=data, headers=headers)
        check_code(self, res, 400, -2)

    def test_user_edit_invalid_jwt(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
        headers = {
            "HTTP_AUTHORIZATION": "Invalid JWT"
        }
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_edit_expired_jwt(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
        payload = {
            "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
            "exp": int(time.time()) - EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_edit_missing_jwt(self):
        url = EDIT_URL
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
        headers = {}
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_edit_others(self):
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": TEST_PASSWORD,
            "modified": modified
        }
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": 100
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, EDIT_URL, data=data, headers=headers)
        check_code(self, res, 401, 2)

    def test_user_edit_wrong_password(self):
        modified = {
            "password": "New Password",
            "email": "newemail@example.com",
            "phone" : TEST_PHONE+'1'
        }
        data = {
            "user_id": self.test_user_id,
            "password": "Wrong",
            "modified": modified
        }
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
        res = post_json(self.client, EDIT_URL, data=data, headers=headers)
        check_code(self, res, 401, 2)

    # user rename
    def test_user_rename_success(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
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
        res = post_json(self.client, url, data=data, headers=headers)
        check_code(self, res, 200, 0)
        self.user = User.objects.get(user_id = self.test_user_id)
        self.assertEqual(self.user.user_name, "NewName")

    def test_user_rename_404(self):
        url = RENAME_URL
        data = {"user_id": 100, "newname": "NewName"}
        res = post_json(self.client, url, data=data)
        check_code(self, res, 404, -4)

    def test_user_rename_req(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
        data = switch_type(data, ["user_id", "newname"], ["int", "string"])
        res = post_json(self.client, url, data=data)
        check_code(self, res, 400, -2)

    def test_user_rename_expired_jwt(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
        payload = {
            "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
            "exp": int(time.time()) - EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.test_user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_rename_invalid_jwt(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
        headers = {
            "HTTP_AUTHORIZATION": "Invalid JWT"
        }
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_rename_missing_jwt(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
        headers = {}
        res = post_json(self.client, url, data, headers)
        check_code(self, res, 401, 2)

    def test_user_rename_others(self):
        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": "NewName"}
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": 100
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data=data, headers=headers)
        check_code(self, res, 401, 2)

    def test_user_rename_newname_exists(self):

        url = RENAME_URL
        data = {"user_id": self.user.user_id, "newname": self.new_user.user_name}
        payload = {
            "iat": int(time.time()),
            "exp": int(time.time()) + EXPIRE_IN_SECONDS,
            "data": {
                "user_id": self.user.user_id
            }
        }
        headers = {
            "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
        }
        res = post_json(self.client, url, data=data, headers=headers)
        check_code(self, res, 400, 2)
        self.assertFalse(self.new_user.user_name == self.user.user_name)