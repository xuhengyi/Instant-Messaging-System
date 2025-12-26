import time
import json
import base64
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
from user.models import User
from friend.models import Friend
from conversation.models import Conversation, ConversationMembers
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from utils.test_utils import check_code, post_json, switch_type, Check_JWT, check_conv

TEST_USER_NAME_1 = 'tosmic'
TEST_PASSWORD_1 = '123456'
TEST_USER_NAME_2 = 'tosmic2'
TEST_PASSWORD_2 = '123'
TEST_USER_NAME_3 = 'tosmic3'
TEST_PASSWORD_3 = '123'
CONV_NAME = 'conv_test'
CREATE_URL = '/conversation/create'

class CreateTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create(user_name = TEST_USER_NAME_1, password = make_password(TEST_PASSWORD_1))
        self.user2 = User.objects.create(user_name = TEST_USER_NAME_2, password = make_password(TEST_PASSWORD_2))
        self.user3 = User.objects.create(user_name = TEST_USER_NAME_3, password = make_password(TEST_PASSWORD_3))
        self.members = [self.user1.user_id, self.user2.user_id]
        self.conv_name = CONV_NAME
        f1 = Friend.objects.create(user_id=self.user1, friend_user_id=self.user2, accepted=True)
        f2 = Friend.objects.create(user_id=self.user2, friend_user_id=self.user1, accepted=True)
        f1.save()
        f2.save()

    # wrong method
    def test_wrong_method(self):
        res = post_json(self.client, url=CREATE_URL, method='GET')
        check_code(self, res, 405, -3)

    # create conversation
    @Check_JWT(flag=5)
    def test_create_success(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 200, 0)
        with check_conv(self, tf=1) as conv:
            self.assertJSONEqual(res.content, {
                'code': 0,
                "info": 'Succeed',
                'conversationId': conv.conversation_id
            })

    def test_create_jwt(self):
        # Warning: i out of [6,7,8,9] will cause undefined behavior
        for i in range(6, 10):
            @Check_JWT(flag=i)
            def check_jwt(self, req_data):
                data, headers = req_data['data'], req_data['headers']
                res = post_json(self.client, CREATE_URL, data, headers)
                check_code(self, res, 401, 2)

            check_jwt(self)

    @Check_JWT(flag=5)
    def test_create_valid_members_int(self, req_data):
        headers = req_data['headers']
        data = {
            "userId": self.user1.user_id,
            "conversationName": self.conv_name,
            "members": ['a', 'b']
        }
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 400, -2)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def test_create_valid_members_id(self, req_data):
        headers = req_data['headers']
        data = {
            "userId": self.user1.user_id,
            "conversationName": self.conv_name,
            "members": [-1, -2]
        }
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 400, -1)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def test_create_valid_members_404(self, req_data):
        headers = req_data['headers']
        data = {
            "userId": self.user1.user_id,
            "conversationName": self.conv_name,
            "members": [100, 200]
        }
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 404, -4)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def test_create_valid_members_friend(self, req_data):
        headers = req_data['headers']
        data = {
            "userId": self.user1.user_id,
            "conversationName": self.conv_name,
            "members": [self.user1.user_id, self.user3.user_id]
        }
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 403, 3)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def test_create_user_404(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['userId'] = 100
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 404, -4)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def test_create_user_id(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['userId'] = -1
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 400, -1)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def check_create_data_type(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data = switch_type(data, ['userId', 'conversationName', 'members'], ['int', 'string', 'list'])
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 400, -2)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def check_create_bad_param(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['conversationName'] = ''
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 400, -1)
        with check_conv(self, tf=0) as conv:
            pass

    @Check_JWT(flag=5)
    def check_create_deduplicate_members(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['members'] = [self.user1.user_id, self.user1.user_id, self.user2.user_id]
        res = post_json(self.client, CREATE_URL, data, headers)
        check_code(self, res, 200, 0)
        with check_conv(self, tf=1) as conv:
            self.assertJSONEqual(res.content, {
                'code': 0,
                "info": 'Succeed',
                'conversationId': conv.conversation_id
            })
