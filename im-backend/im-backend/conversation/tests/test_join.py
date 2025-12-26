import time
import json
import base64
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
from user.models import User
from friend.models import Friend
from conversation.models import Conversation, ConversationMembers
from utils.test_utils import check_code, post_json, switch_type, Check_JWT, check_conv

TEST_USER_NAME_1 = 'tosmic'
TEST_PASSWORD_1 = '123456'
TEST_USER_NAME_2 = 'tosmic2'
TEST_PASSWORD_2 = '123'
TEST_USER_NAME_3 = 'tosmic3'
TEST_PASSWORD_3 = '123'
CONV_NAME = 'conv_test'
CONV_NAME2 = 'conv_test2'
JOIN_URL = '/conversation/join'
LIST_URL = '/conversation/list'

class JoinTests(TestCase):
    def setUp(self):
        self.user1 = User.objects.create(user_name = TEST_USER_NAME_1, password = make_password(TEST_PASSWORD_1))
        self.user2 = User.objects.create(user_name = TEST_USER_NAME_2, password = make_password(TEST_PASSWORD_2))
        self.user3 = User.objects.create(user_name = TEST_USER_NAME_3, password = make_password(TEST_PASSWORD_3))
        self.members = [self.user1.user_id, self.user2.user_id]
        self.conv_name = CONV_NAME
        self.conv = Conversation.objects.create(
            conversation_name=CONV_NAME,
            conversation_type='group',
            owner=self.user1
        )
        self.conv.members.set(self.members)
        self.conv.save()
        self.conv2 = Conversation.objects.create(
            conversation_name=CONV_NAME2,
            conversation_type='group',
            owner=self.user1
        )
        self.conv2.members.set(self.members)
        self.conv2.save()

    # wrong method
    def test_wrong_method(self):
        res = post_json(self.client, url=JOIN_URL, method='GET')
        check_code(self, res, 405, -3)

        res = post_json(self.client, url=LIST_URL, method='POST')
        check_code(self, res, 405, -3)

    # join conv
    @Check_JWT(flag=10)
    def test_join_success(self, req_data):
        data = req_data['data']
        headers = req_data['headers']
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 200, 0)
        self.members.append(self.user3.user_id)
        with check_conv(self, tf=1) as conv:
            pass

    def test_join_jwt(self):
        for i in range(11, 15):
            @Check_JWT(flag=i)
            def check_jwt(self, req_data):
                data, headers = req_data['data'], req_data['headers']
                res = post_json(self.client, JOIN_URL, data, headers)
                check_code(self, res, 401, 2)

            check_jwt(self)

    @Check_JWT(flag=10)
    def test_join_user_404(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['userId'] = 100
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 404, -4)
        with check_conv(self, tf=1) as conv:
            pass

    @Check_JWT(flag=10)
    def test_join_conv_404(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['conversationId'] = 100
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 404, -4)
        with check_conv(self, tf=1) as conv:
            pass

    @Check_JWT(flag=10)
    def test_join_private(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        self.conv.conversation_type = 'private'
        self.conv.save()
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 400, -2)
        self.conv.conversation_type = 'group'
        self.conv.save()
        with check_conv(self, tf=1) as conv:
            pass

    @Check_JWT(flag=10)
    def test_join_exist(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        self.members.append(self.user3.user_id)
        self.conv.members.set(self.members)
        self.conv.save()
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 400, -2)
        with check_conv(self, tf=1) as conv:
            pass

    @Check_JWT(flag=10)
    def test_join_id(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data['userId'] = 0
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 400, -1)
        with check_conv(self, tf=1) as conv:
            pass

    @Check_JWT(flag=10)
    def test_join_type(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data = switch_type(data, ['userId', 'conversationId'], ['int', 'int'])
        res = post_json(self.client, JOIN_URL, data, headers)
        check_code(self, res, 400, -2)
        with check_conv(self, tf=1) as conv:
            pass

    # list
    @Check_JWT(flag=15)
    def test_list_success(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        res = post_json(self.client, LIST_URL, data=data, headers=headers, method='GET')
        check_code(self, res, 200, 0)
        conversations = [conversation_members_record.conversation.serialize() for conversation_members_record in ConversationMembers.objects.filter(member_user=self.user1).all()]
        self.assertJSONEqual(res.content, {
            "code": 0,
            'info': 'Succeed',
            'conversations': conversations
        })

    def test_list_jwt(self):
        for i in range(16, 20):
            @Check_JWT(flag=i)
            def check_jwt(self, req_data):
                data, headers = req_data['data'], req_data['headers']
                res = post_json(self.client, LIST_URL, data=data, headers=headers, method='GET')
                check_code(self, res, 401, 2)

            check_jwt(self)

    @Check_JWT(flag=15)
    def test_list_user_id_int(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data = switch_type(data, ['userId'], ['int'])
        res = post_json(self.client, LIST_URL, data=data, headers=headers, method='GET')
        check_code(self, res, 400, -1)

    @Check_JWT(flag=15)
    def test_list_user_id_int(self, req_data):
        data, headers = req_data['data'], req_data['headers']
        data = switch_type(data, ['userId'], ['int'])
        res = post_json(self.client, LIST_URL, data=data, headers=headers, method='GET')
        check_code(self, res, 400, -1)