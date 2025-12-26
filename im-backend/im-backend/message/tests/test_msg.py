import time
import json
import base64
from tracemalloc import start
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
import conversation
import message
from user.models import User
from friend.models import Friend
from message.models import Message, UserMessage
from conversation.models import Conversation, ConversationMembers
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode
from utils.test_utils import check_code, generate_jwt_token, post_json, switch_type, Check_JWT, check_conv, user_id_to_jwt_header
from utils.utils_jwt import generate_jwt_token as generate_correct_jwt

# users
MAIN_USERNAME = 'Fish'
PARTNER_USERNAME_PREFIX = 'Gold'
OUTSIDER = 'Goldfish'

PARTNER_NUM = 2 # don't set too many

# shared password
PASSWORD = '10kg'

# Other
CONVERSATION_NAME = 'test_chat'
MESSAGE = 'A test message.'

# URLS
SEND = '/message/send'
PULL = '/message/pull'
HISTORY = '/message/history'

# Correct JWT HEADERS, a MACRO takes user_id as input, output headers for request

class MessageTests(TestCase):
    def setUp(self):
        # create a group chat for testing
        self.main_user = User.objects.create(
            user_name=MAIN_USERNAME, 
            password=make_password(PASSWORD)
        )
        self.partners = create_users_lazy(number=PARTNER_NUM, username_prefix=PARTNER_USERNAME_PREFIX, password=PASSWORD)

        self.conversation = create_group_chat_lazy(owner=self.main_user, other_members=self.partners)

        # user that's not in the group chat
        self.outsider = User.objects.create(user_name=OUTSIDER, password=make_password(PASSWORD))

    # Utils
    def wrap_message_send_data(self, user_id, conversation_id, message_body, replies=None) -> dict:
        return {
            'userId': user_id,
            'conversationId': conversation_id,
            'messageBody': message_body,
            'replies': replies
        }
    
    # message_send
    def test_message_send_success(self):
        data = self.wrap_message_send_data(self.main_user.user_id, self.conversation.conversation_id, MESSAGE)
        res = post_json(self.client, SEND, data, user_id_to_jwt_header(self.main_user.user_id))
        check_code(self, res, 200, 0)

        # check if message is saved
        message = Message.objects.filter(message_body=MESSAGE)
        self.assertTrue(message.exists())
        message = message.first()

        # check if is in partners' user message box
        for partner in self.partners:
            user_message = UserMessage.objects.filter(user=partner, message=message)
            self.assertTrue(user_message.exists())
    
    def test_message_send_invalid_jwt(self):
        test_cases = generate_jwt_test_cases(self.main_user.user_id)
        data = self.wrap_message_send_data(self.main_user.user_id, self.conversation.conversation_id, MESSAGE)
        for test_case in test_cases:
            res = post_json(self.client, SEND, data, test_case['headers'])
            check_code(self, res, test_case['status_code'], test_case['code'])

    def test_message_send_invalid_params(self):
        # userId
        test_cases = generate_userid_test_cases()
        data = self.wrap_message_send_data(self.main_user.user_id, self.conversation.conversation_id, MESSAGE)
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['userId'] = test_case['userId']
            res = post_json(self.client, SEND, temp_data, user_id_to_jwt_header(self.main_user.user_id))
            check_code(self, res, test_case['status_code'], test_case['code'])

        # conversationId
        test_cases = generate_conversationid_test_cases()
        data = self.wrap_message_send_data(self.main_user.user_id, self.conversation.conversation_id, MESSAGE)
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['conversationId'] = test_case['conversationId']
            res = post_json(self.client, SEND, temp_data, user_id_to_jwt_header(self.main_user.user_id))
            check_code(self, res, test_case['status_code'], test_case['code'])

    def test_message_send_irrevalant(self):
        data = self.wrap_message_send_data(self.outsider.user_id, self.conversation.conversation_id, MESSAGE)
        res = post_json(self.client, SEND, data, user_id_to_jwt_header(self.outsider.user_id))
        check_code(self, res, 403, 3)

    def test_message_send_bad_method(self):
        res = post_json(self.client, SEND, method='GET')
        check_code(self, res, 405, -3)

    # message pull
    def message_pull_setup(self) -> list[Message]:
        another_conversation = create_group_chat_lazy(self.main_user, self.partners)
        messages1 = create_messages_lazy(5,MESSAGE,self.main_user,self.conversation,0)
        messages2 = create_messages_lazy(5,MESSAGE,self.main_user,another_conversation,5)
        return messages1+messages2

    def wrap_message_pull_data(self, user_id, conversation_id='', after='', limit='') -> dict:
        return {
            'userId': user_id,
            'conversationId': conversation_id,
            'after': after,
            'limit': limit
        }

    def test_message_pull_all_success(self):
        messages = self.message_pull_setup()
        data = self.wrap_message_pull_data(self.main_user.user_id)

        res = post_json(self.client, PULL,data,user_id_to_jwt_header(self.main_user.user_id),method='GET')

        check_code(self, res, 200, 0)
        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual([message.serialize() for message in messages], res.json()['messages'])

    def test_message_pull_one_conversation_success(self):
        messages = self.message_pull_setup()
        data = self.wrap_message_pull_data(self.main_user.user_id, self.conversation.conversation_id)

        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.main_user.user_id),method='GET')

        check_code(self, res, 200, 0)

        filtered_messages = list(filter(lambda message: message['conversationId']==self.conversation.conversation_id,[message.serialize() for message in messages]))

        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual(filtered_messages, res.json()['messages'])

    def test_message_pull_after_success(self):
        messages = self.message_pull_setup()
        data = self.wrap_message_pull_data(self.main_user.user_id, after=5000)

        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.main_user.user_id),method='GET')

        check_code(self, res, 200, 0)

        filtered_messages = list(filter(lambda message: message['createTime']>=5000,[message.serialize() for message in messages]))

        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual(filtered_messages, res.json()['messages'])
    
    def test_message_pull_limit_success(self):
        messages = self.message_pull_setup()
        data = self.wrap_message_pull_data(self.main_user.user_id, limit=3)

        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.main_user.user_id),method='GET')

        check_code(self, res, 200, 0)

        filtered_messages = [message.serialize() for message in messages][:3]

        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual(filtered_messages, res.json()['messages'])
        self.assertTrue(res.json()['hasNext'])

    def test_message_pull_invalid_jwt(self):
        test_cases = generate_jwt_test_cases(self.main_user.user_id)
        data = self.wrap_message_pull_data(self.main_user.user_id)

        for test_case in test_cases:
            res = post_json(self.client, PULL, data, test_case['headers'], method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

    def test_message_pull_invalid_params(self):
        data = self.wrap_message_pull_data(self.main_user.user_id, self.conversation.conversation_id)

        # userId
        test_cases = generate_userid_test_cases()
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['userId'] = test_case['userId']
            res = post_json(self.client, PULL, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

        # conversationId
        test_cases = generate_conversationid_test_cases()
        test_cases.remove(
            {
                'conversationId': '',
                'status_code': 400,
                'code': -1
            }
        ) # since here conversation id is not necessary
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['conversationId'] = test_case['conversationId']
            res = post_json(self.client, PULL, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

        # after
        data = self.wrap_message_pull_data(self.main_user.user_id, after='string')
        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
        check_code(self, res, 400, -1)

        # limit
        data = self.wrap_message_pull_data(self.main_user.user_id, limit='string')
        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
        check_code(self, res, 400, -1)

    def test_message_pull_user_not_in_conversation(self):
        data = self.wrap_message_pull_data(self.outsider.user_id, self.conversation.conversation_id)

        res = post_json(self.client, PULL, data, user_id_to_jwt_header(self.outsider.user_id),method='GET')

        check_code(self, res, 403, 3)

     # message pull
    
    # message history
    def message_history_setup(self) -> list[Message]:
        messages = create_messages_lazy(5,MESSAGE,self.main_user,self.conversation,0)
        return messages

    def wrap_message_history_data(self, user_id, conversation_id='', after='', limit='') -> dict:
        return {
            'userId': user_id,
            'conversationId': conversation_id,
            'after': after,
            'limit': limit
        }

    def test_message_history_all_success(self):
        messages = self.message_history_setup()
        data = self.wrap_message_history_data(self.main_user.user_id, self.conversation.conversation_id)

        res = post_json(self.client, HISTORY, data, user_id_to_jwt_header(self.main_user.user_id), method='GET')

        check_code(self, res, 200, 0)
        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual([message.serialize() for message in messages], res.json()['messages'])

    def test_message_history_after_success(self):
        messages = self.message_history_setup()
        data = self.wrap_message_history_data(self.main_user.user_id,self.conversation.conversation_id, after=5000)

        res = post_json(self.client, HISTORY, data, user_id_to_jwt_header(self.main_user.user_id),method='GET')

        check_code(self, res, 200, 0)

        filtered_messages = list(filter(lambda message: message['createTime']>=5000,[message.serialize() for message in messages]))

        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual(filtered_messages, res.json()['messages'])
    
    def test_message_history_limit_success(self):
        messages = self.message_history_setup()
        data = self.wrap_message_history_data(self.main_user.user_id,self.conversation.conversation_id, limit=3)

        res = post_json(self.client, HISTORY, data, user_id_to_jwt_header(self.main_user.user_id), method='GET')

        check_code(self, res, 200, 0)

        filtered_messages = [message.serialize() for message in messages][:3]

        # Can't use assertSetEqual because dict is not hashable, but since we return message list ordered by time, it's ok
        self.assertEqual(filtered_messages, res.json()['messages'])
        self.assertTrue(res.json()['hasNext'])

    def test_message_history_invalid_jwt(self):
        test_cases = generate_jwt_test_cases(self.main_user.user_id)
        data = self.wrap_message_history_data(self.main_user.user_id, self.conversation.conversation_id)

        for test_case in test_cases:
            res = post_json(self.client, HISTORY, data, test_case['headers'], method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

    def test_message_history_invalid_params(self):
        data = self.wrap_message_history_data(self.main_user.user_id, self.conversation.conversation_id)

        # userId
        test_cases = generate_userid_test_cases()
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['userId'] = test_case['userId']
            res = post_json(self.client, HISTORY, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

        # conversationId
        test_cases = generate_conversationid_test_cases()
        for test_case in test_cases:
            temp_data = data.copy()
            temp_data['conversationId'] = test_case['conversationId']
            res = post_json(self.client, HISTORY, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
            check_code(self, res, test_case['status_code'], test_case['code'])

        # after
        temp_data = data.copy()
        temp_data['after'] = 'string'
        res = post_json(self.client, HISTORY, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
        check_code(self, res, 400, -1)

        # limit
        temp_data = data.copy()
        temp_data['limit'] = 'string'
        res = post_json(self.client, HISTORY, temp_data, user_id_to_jwt_header(self.main_user.user_id), method='GET')
        check_code(self, res, 400, -1)

    def test_message_history_user_not_in_conversation(self):
        data = self.wrap_message_history_data(self.outsider.user_id, self.conversation.conversation_id)

        res = post_json(self.client, HISTORY, data, user_id_to_jwt_header(self.outsider.user_id), method='GET')

        check_code(self, res, 403, 3)


# an invalid case generator for jwt
def generate_jwt_test_cases(user_id: int) -> list[dict]:

    test_cases = []

    payload2header = lambda payload: {'HTTP_AUTHORIZATION': generate_jwt_token(payload, SALT)}

    # other's JWT
    payload = {
        "iat": int(time.time()) ,
        "exp": int(time.time()) + EXPIRE_IN_SECONDS ,
        "data": {
            "user_id": user_id + 1
        }
    }
    test_cases.append(
        {
            'headers': payload2header(payload),
            'status_code': 401,
            'code': 2
        }
    )


    # expired JWT
    payload = {
        "iat": int(time.time()) - 2*EXPIRE_IN_SECONDS,
        "exp": int(time.time()) - EXPIRE_IN_SECONDS ,
        "data": {
            "user_id": user_id
        }
    }
    test_cases.append(
        {
            'headers': payload2header(payload),
            'status_code': 401,
            'code': 2
        }
    )

    # invalid JWT
    test_cases.append(
        {
            'headers': {'HTTP_AUTHORIZATION': 'Invalid JWT.'},
            'status_code': 401,
            'code': 2
        }
    )

    # missing JWT
    test_cases.append(
        {
            'headers': {},
            'status_code': 401,
            'code': 2
        }
    )

    return test_cases

# an invalid case generator for userId
def generate_userid_test_cases() -> list[dict]:
    test_cases = []

    # error type userId
    test_cases.append(
        {
            'userId': 'string',
            'status_code': 400,
            'code': -1
        }
    )

    # missing param userId
    test_cases.append(
        {
            'userId': '',
            'status_code': 400,
            'code': -1
        }
    )

    # user not exist
    test_cases.append(
        {
            'userId': User.objects.order_by('user_id').last().user_id + 1,
            'status_code': 404,
            'code': -4
        }
    )

    return test_cases

# an invalid case generator for conversationId
def generate_conversationid_test_cases() -> list[dict]:
    test_cases = []

    # error type conversationId
    test_cases.append(
        {
            'conversationId': 'string',
            'status_code': 400,
            'code': -1
        }
    )

    # missing param conversationId
    test_cases.append(
        {
            'conversationId': '',
            'status_code': 400,
            'code': -1
        }
    )

    # conversation not exist
    test_cases.append(
        {
            'conversationId': Conversation.objects.order_by('conversation_id').last().conversation_id + 1,
            'status_code': 404,
            'code': -4
        }
    )

    return test_cases

# lazy create a list of users with prefix and password:
def create_users_lazy(number: int, username_prefix: str, password: str) -> list[User]:
    users = User.objects.bulk_create(
        [
            User(
                user_name=username_prefix + str(i),
                password=make_password(password)
            ) for i in range(number)
        ]
    )
    return users
    
# lazy send some messages
def create_messages_lazy(number: int, prefix: str, sender: User, conversation: Conversation, start_time: float, time_gap: float=1) -> list[Message]:
    messages = Message.objects.bulk_create(
        [
            Message(
                sender_id=sender.user_id,
                conversation=conversation,
                create_time=start_time+time_gap*i,
                message_body=prefix+str(i)
            ) for i in range(number)
        ]
    )
    for member in conversation.members.all():
        UserMessage.objects.bulk_create(
            [
                UserMessage(
                    user=member,
                    message=message,
                    conversation=conversation,
                    update_time=message.create_time
                ) for message in messages
            ]
        )
    return messages

# lazy create group_chat
def create_group_chat_lazy(owner: User, other_members: list[User]) -> Conversation:
    conversation = Conversation.objects.create(
        conversation_name=CONVERSATION_NAME,
        conversation_type='group',
        owner=owner,
    )
    conversation.members.set(other_members+[owner])
    conversation.save()
    return conversation