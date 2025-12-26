import datetime
import hashlib
import hmac
import time
import json
import base64
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
from conversation.models import Conversation
from user.models import User
from friend.models import Friend
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from utils.test_utils import exchange_request_and_target, generate_jwt_token, check_code, post_json, switch_type, Check_JWT, user_id_to_jwt_header

TEST_USER_NAME_1 = 'tosmic'
TEST_PASSWORD_1 = '123456'
TEST_USER_NAME_2 = 'tosmic2'
TEST_PASSWORD_2 = '123'

SEARCH_URL = '/friend/search'
FRIEND_URL = '/friend/operate'
LIST_URL = '/friend/list'
REQUESTS_URL = '/friend/requests'
GROUP_URL = '/friend/group'

class FriendTests(TestCase):
    def setUp(self):
        test_user_1 = User.objects.create(user_name = TEST_USER_NAME_1, password = make_password(TEST_PASSWORD_1))
        test_user_2 = User.objects.create(user_name = TEST_USER_NAME_2, password = make_password(TEST_PASSWORD_2))
        self.user1, self.user2 = test_user_1, test_user_2
        self.avatar1 = self.user1.gravatar_url()
        self.avatar2 = self.user2.gravatar_url()
        self.users: list[User] = []

    # generate user list for search test
    def user_gen(self, users: list):
        for i in range(0, len(users)):
            user = User.objects.create(user_name = users[i], password = '111')
            self.users.append(user)

    # generate multiple friends to self.user1
    def friend_gen(self):
        for user in self.users:
            Friend.objects.create(user_id=user, friend_user_id=self.user1, accepted=True)
            Friend.objects.create(user_id=self.user1, friend_user_id=user, accepted=True)

    def req_gen(self):
        for user in self.users:
            Friend.objects.create(user_id=user, friend_user_id=self.user1, accepted=False)

    # wrong method
    def test_wrong_method(self):
        res = post_json(self.client, url=SEARCH_URL)
        check_code(self, res, 405, -3)

        res = post_json(self.client, url=FRIEND_URL, method='GET')
        check_code(self, res, 405, -3)

        res = post_json(self.client, url=LIST_URL, method='POST')
        check_code(self, res, 405, -3)

        res = post_json(self.client, url=REQUESTS_URL, method='POST')
        check_code(self, res, 405, -3)

        res = post_json(self.client, url=GROUP_URL, method='GET')

    # search
    def test_search_users_exist(self):
        self.user_gen(["reg", "regggg"])
        url = SEARCH_URL
        data = {"username": "re"}
        res = post_json(self.client, url, data, method="GET")
        check_code(self, res, 200, 0)
        self.assertJSONEqual(res.content, {
            'code': 0,
            'info': 'Succeed',
            'users': [user.serialize() for user in self.users]})

    def test_search_users_not_exist(self):
        url = SEARCH_URL
        data = {"username": "aaa"}
        res = post_json(self.client, url, data, method="GET")
        check_code(self, res, 200, 0)
        self.assertJSONEqual(res.content, {
            'code': 0,
            'info': 'Succeed',
            'users': []})

    def test_search_users_req(self):
        url = SEARCH_URL
        # invalid GET url parsing
        data = {}
        res = post_json(self.client, url, data, method='GET')
        check_code(self, res, 400, -1)

    def test_search_users_req2(self):
        url = SEARCH_URL
        # blanck input username
        data = {"username": ''}
        res = post_json(self.client, url, data, method='GET')
        check_code(self, res, 400, -1)

    # friend operations
    """
    decorator Check_JWT: automatically generate request data(jwt) for FRIEND OP:
    {
        "data": {...}
        "headers": {...}
    }
    wrapped fn MUST take req_data as second arg placeholder and access request data implicitly
    @param flag = 0/1/2/3/4 denotes valid/invalid/expired/missing/unauthorized jwt
    """
    @Check_JWT(flag = 0)
    def test_add_friend_success(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'add'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 200, 0)
        self.assertTrue(
            Friend.objects.filter(user_id=self.user1, friend_user_id=self.user2, accepted=False).exists())

    @Check_JWT(flag = 0)
    def test_accept_friend_success(self, req_data):
        url = FRIEND_URL
        data, headers = req_data["data"], req_data["headers"]
        query = {"op_type": 'add'}
        post_json(self.client, url, data, headers, query, method='GET-POST')
        query = {"op_type": 'accept'}
        data_reverse = exchange_request_and_target(data)
        res = post_json(self.client, url, data_reverse, user_id_to_jwt_header(data_reverse["request_user_id"]), query, method='GET-POST')
        check_code(self, res, 200, 0)
        self.assertTrue(
            Friend.objects.filter(user_id=self.user1, friend_user_id=self.user2, accepted=True).exists())
        self.assertTrue(
            Friend.objects.filter(user_id=self.user2, friend_user_id=self.user1, accepted=True).exists())

    @Check_JWT(flag = 0)
    def test_del_friend_success(self, req_data):
        url = FRIEND_URL
        friend_to = Friend.objects.create(user_id=self.user1, friend_user_id=self.user2, accepted=True)
        friend_from = Friend.objects.create(user_id=self.user2, friend_user_id=self.user1, accepted=True)

        conversation = Conversation.objects.create(
                conversation_name = "Private",
                conversation_type = "private",
                owner = self.user1
            )
        conversation.members.set([self.user1, self.user2])
        conversation.save()
        friend_to.conversation = conversation
        friend_from.conversation = conversation
        friend_to.save()
        friend_from.save()

        query = {"op_type": 'delete'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 200, 0)
        self.assertFalse(
            Friend.objects.filter(user_id=self.user1, friend_user_id=self.user2).exists())
        self.assertFalse(
            Friend.objects.filter(user_id=self.user2, friend_user_id=self.user1).exists())

    @Check_JWT(flag = 0)
    def test_add_time_update(self, req_data):
        url = FRIEND_URL
        query = {'op_type': 'add'}
        data, headers = req_data["data"], req_data["headers"]
        post_json(self.client, url, data, headers, query, method='GET-POST')
        add = Friend.objects.filter(user_id=self.user1, friend_user_id=self.user2).first()
        t1 = add.update_time
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 200, 0)
        add = Friend.objects.filter(user_id=self.user1, friend_user_id=self.user2).first()
        t2 = add.update_time
        self.assertTrue(t2 > t1)

    @Check_JWT(flag = 0)
    def test_add_already_friends(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'add'}
        data, headers = req_data["data"], req_data["headers"]
        post_json(self.client, url, data, headers, query, method='GET-POST')
        query = {"op_type": 'accept'}
        data_reverse = exchange_request_and_target(data)
        post_json(self.client, url, data_reverse, user_id_to_jwt_header(data_reverse["request_user_id"]), query, method='GET-POST')
        query = {"op_type": 'add'}
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)

    @Check_JWT(flag = 0)
    def test_accept_no_req(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'accept'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)

    @Check_JWT(flag = 0)
    def test_accept_no_req2(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'add'}
        data, headers = req_data["data"], req_data["headers"]
        post_json(self.client, url, data, headers, query, method='GET-POST')
        query = {"op_type": 'accept'}
        post_json(self.client, url, data, headers, query, method='GET-POST')
        query = {"op_type": 'accept'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)

    @Check_JWT(flag = 0)
    def test_del_not_friend(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'delete'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)
        query = {'op_type': 'add'}
        post_json(self.client, url, data, headers, query, method='GET-POST')
        query = {"op_type": 'delete'}
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)

    def test_friend_op_jwt(self):
        # Warning: i out of [1,2,3,4] will cause undefined behavior
        for i in range(1, 5):
            for op in ['add', 'accept', 'delete']:
                @Check_JWT(flag=i)
                def check_jwt(self, req_data):
                    url = FRIEND_URL
                    query = {"op_type": op}
                    data, headers = req_data["data"], req_data["headers"]
                    res = post_json(self.client, url, data, headers, query, method='GET-POST')
                    check_code(self, res, 401, 2)

                check_jwt(self)

    @Check_JWT(flag = 0)
    def test_friend_op_id_int(self, req_data):
        for op in ['add', 'accept', 'delete']:
            url = FRIEND_URL
            query = {'op_type': op}
            data, headers = req_data['data'], req_data['headers']
            data = switch_type(data, ['request_user_id', 'target_user_id'], ['int', 'int'])
            res = post_json(self.client, url, data, headers, query, method='GET-POST')
            check_code(self, res, 400, -2)

    def test_friend_op_req_exist(self):
        for op in ['add', 'accept', 'delete']:
            url = FRIEND_URL
            query = {'op_type': op}
            data = {
                "request_user_id": 100,
                "target_user_id": self.user2.user_id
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
            res = post_json(self.client, url, data, headers, query, method='GET-POST')
            check_code(self, res, 400, -1)

    @Check_JWT(flag = 0)
    def test_friend_op_tar_exist(self, req_data):
        for op in ['add', 'accept', 'delete']:
            url = FRIEND_URL
            query = {'op_type': op}
            headers = req_data['headers']
            data = {
                "request_user_id": self.user1.user_id,
                "target_user_id": 100
            }
            res = post_json(self.client, url, data, headers, query, method='GET-POST')
            check_code(self, res, 404, -4)

    @Check_JWT(flag = 0)
    def test_friend_op_bad_optype(self, req_data):
        url = FRIEND_URL
        query = {"op_type": 'sleep'}
        data, headers = req_data["data"], req_data["headers"]
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 400, -1)

    def test_friend_op_reqself(self):
        url = FRIEND_URL
        query = {"op_type": 'add'}
        data = {
                "request_user_id": self.user1.user_id,
                "target_user_id": self.user1.user_id
            }
        payload = {
                "iat": int(time.time()),
                "exp": int(time.time()) + EXPIRE_IN_SECONDS,
                "data": {
                    "user_id": self.user1.user_id
                }
            }
        headers = {
                "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
            }
        res = post_json(self.client, url, data, headers, query, method='GET-POST')
        check_code(self, res, 403, -3)

    # list
    @Check_JWT(flag = 0)
    def test_list_success(self, req_data):
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        headers = req_data['headers']
        query = {"user_id": self.user1.user_id}
        res = post_json(self.client, url=LIST_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 200, 0)
        body = json.loads(res.content.decode(encoding='utf-8'))
        friends = body['friends']
        check = [f.friend_serialize() for f in Friend.objects.filter(user_id=self.user1, accepted=True)]
        self.assertEqual(friends, check)

    def test_list_jwt(self):
    # Warning: i out of [1,2,3,4] will cause undefined behavior
        for i in range(1, 5):
            @Check_JWT(flag=i)
            def check_jwt(self, req_data):
                url = LIST_URL
                query = {"user_id": self.user1.user_id}
                headers = req_data["headers"]
                res = post_json(self.client, url, query, headers, method='GET')
                check_code(self, res, 401, 2)

            check_jwt(self)

    @Check_JWT(flag = 0)
    def test_list_query(self, req_data):
        headers = req_data['headers']
        query = {}
        res = post_json(self.client, url=LIST_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 400, -1)

    def test_list_user_404(self):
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
        query = {'user_id': 100}
        res = post_json(self.client, url=LIST_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 404, -4)

    # requests
    @Check_JWT(flag = 0)
    def test_requests_success(self, req_data):
        self.user_gen(['u1', 'u2' ,'u3'])
        self.req_gen()
        headers = req_data['headers']
        query = {"user_id": self.user1.user_id}
        res = post_json(self.client, url=REQUESTS_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 200, 0)
        body = json.loads(res.content.decode(encoding='utf-8'))
        requests = body['requests']
        check = [f.serialize() for f in Friend.objects.filter(friend_user_id=self.user1, accepted=False)]
        self.assertEqual(requests, check)

    def test_requests_jwt(self):
    # Warning: i out of [1,2,3,4] will cause undefined behavior
        for i in range(1, 5):
            @Check_JWT(flag=i)
            def check_jwt(self, req_data):
                url = REQUESTS_URL
                query = {"user_id": self.user1.user_id}
                headers = req_data["headers"]
                res = post_json(self.client, url, query, headers, method='GET')
                check_code(self, res, 401, 2)

            check_jwt(self)

    @Check_JWT(flag = 0)
    def test_requests_query(self, req_data):
        headers = req_data['headers']
        query = {}
        res = post_json(self.client, url=REQUESTS_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 400, -1)

    def test_requests_user_404(self):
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
        query = {'user_id': 100}
        res = post_json(self.client, url=REQUESTS_URL, data=query, headers=headers, method='GET')
        check_code(self, res, 404, -4)

    # group
    def test_group_success(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = True).first()
        data = {
            "request_user_id": self.user1.user_id,
            "target_user_id": test.user_id.user_id,
            "group": 'group'
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 200, 0)
        test = Friend.objects.filter(friend_user_id = self.users[0], user_id = self.user1, accepted = True).first()
        self.assertEqual(test.tag, 'group')

    def test_group_id_int(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = True).first()
        data = {
            "request_user_id": 'aaa',
            "target_user_id": test.user_id.user_id,
            "group": 'group'
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 400, -2)
        test = Friend.objects.filter(friend_user_id = self.users[0], user_id = self.user1, accepted = True).first()
        self.assertEqual(test.tag, 'default')

    def test_group_bad_id(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = True).first()
        data = {
            "request_user_id": -1,
            "target_user_id": test.user_id.user_id,
            "group": 'group'
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 400, -1)
        test = Friend.objects.filter(friend_user_id = self.users[0], user_id = self.user1, accepted = True).first()
        self.assertEqual(test.tag, 'default')

    def test_group_missing_body(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = True).first()
        data = {}
        res = post_json(self.client, url, data)
        check_code(self, res, 400, -2)
        test = Friend.objects.filter(friend_user_id = self.users[0], user_id = self.user1, accepted = True).first()
        self.assertEqual(test.tag, 'default')

    def test_group_404(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.friend_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = True).first()
        data = {
            "request_user_id": 100,
            "target_user_id": test.user_id.user_id,
            "group": 'group'
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 404, -4)
        test = Friend.objects.filter(friend_user_id = self.users[0], user_id = self.user1, accepted = True).first()
        self.assertEqual(test.tag, 'default')

    def test_group_no_friend(self):
        url = GROUP_URL
        self.user_gen(['u1', 'u2' ,'u3'])
        self.req_gen()
        test = Friend.objects.filter(user_id = self.users[0], friend_user_id = self.user1, accepted = False).first()
        data = {
            "request_user_id": self.user1.user_id,
            "target_user_id": test.user_id.user_id,
            "group": 'group'
        }
        res = post_json(self.client, url, data)
        check_code(self, res, 403, -3)