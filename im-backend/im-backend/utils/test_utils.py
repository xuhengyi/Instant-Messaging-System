import datetime
import hashlib
import hmac
import time
import json
import base64
from functools import wraps
from contextlib import contextmanager
from django.test import TestCase
from django.contrib.auth.hashers import make_password, check_password
from django.http import HttpResponse
from user.models import User
from friend.models import Friend
from conversation.models import Conversation
from utils.utils_jwt import EXPIRE_IN_SECONDS, SALT, b64url_encode

# Utility
def generate_jwt_token(payload: dict, salt: str):
    # * headers
    headers = {
        "alg": "HS256",
        "typ": "JWT"
    }
    # dump to str. remove `\n` and space after `:`
    headers_str = json.dumps(headers, separators=(",", ":"))
    # use base64url to encode, instead of base64
    headers_b64 = b64url_encode(headers_str)

    # * payload
    payload_str = json.dumps(payload, separators=(",", ":"))
    payload_b64 = b64url_encode(payload_str)

    # * signature
    signature_str = headers_b64 + "." + payload_b64
    signature = hmac.new(salt, signature_str.encode("utf-8"), digestmod=hashlib.sha256).digest()
    signature_b64 = b64url_encode(signature)

    return headers_b64 + "." + payload_b64 + "." + signature_b64

# @param test_self is a TestCase Object
def check_code(test_self, res: HttpResponse,status_code: int, code: int):
    test_self.assertEqual(res.status_code, status_code)
    test_self.assertEqual(res.json()['code'], code)

# @param test_client  is a TestCase.client Object
# @param data is the request body
# @param query is ONLY used in GET-POST, where Query is parsed and appended to the back of url to construct GET-like urls
def post_json(test_client, url: str, data=None, headers=None, query=None, method='POST') -> HttpResponse:
    if method == 'POST':
        if headers is None:
            return test_client.post(url, data=data, content_type='application/json')
        else:
            return test_client.post(url, data=data, content_type='application/json', **headers)
    elif method == 'DELETE':
        if headers is None:
            return test_client.delete(url, data=data, content_type='application/json')
        else:
            return test_client.delete(url, data=data, content_type='application/json', **headers)
    elif method == 'GET':
        if headers is None:
            return test_client.get(url, data=data)
        else:
            return test_client.get(url, data=data, **headers)

    elif method == 'GET-POST':
        # encapsuled approach to handle both Query and request body params, must be a POST
        # parse @param query and construct url
        tail = '&'.join([f"{k}={v}" for (k,v) in query.items()])
        return test_client.post(
            url+'?'+tail,
            data=data,
            content_type='application/json',
            **headers
        )
    # ...
    return None

# check require
def switch_type(body: dict, keys, types) -> dict:
    for i in range(0, len(keys)):
        k = keys[i]
        type = types[i]
        if k in body:
            if type == "int":
                body[k] = "abc"
            elif type == "string":
                body[k] = -1
            elif type == "dict":
                body[k] = -1
            # ...
    return body

# @param flag denotes the type of jwt error to be tested in test_fn
def Check_JWT(flag):
    def decorator(test_fn):
        @wraps(test_fn)
        def wrapper(self, *args, **kargs):
            # TODO: assign different req_data for invalid/expired/missing JWT
            user1, user2 = self.user1, self.user2
            req_data = {str: dict}
            if flag == 0:
                # success JWT
                data = {
                    "request_user_id": user1.user_id,
                    "target_user_id": user2.user_id
                    }
                payload = {
                    "iat": int(time.time()),
                    "exp": int(time.time()) + EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": user1.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 1:
                # Invalid JWT
                data = {
                    "request_user_id": user1.user_id,
                    "target_user_id": user2.user_id
                    }
                headers = {
                    "HTTP_AUTHORIZATION": "Invalid JWT"
                }

            elif flag == 2:
                # Expired JWT
                data = {
                    "request_user_id": user1.user_id,
                    "target_user_id": user2.user_id
                    }
                payload = {
                    "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
                    "exp": int(time.time()) - EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": user1.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 3:
                # Missing JWT
                data = {
                    "request_user_id": user1.user_id,
                    "target_user_id": user2.user_id
                    }
                headers = {}

            elif flag == 4:
                # Unauthorized
                data = {
                    "request_user_id": user1.user_id,
                    "target_user_id": user2.user_id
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

            elif flag == 5:
                # success JWT
                data = {
                    'userId': self.user1.user_id,
                    'conversationName': self.conv_name,
                    'members': self.members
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

            elif flag == 6:
                # Invalid JWT
                data = {
                    'userId': self.user1.user_id,
                    'conversationName': self.conv_name,
                    'members': self.members
                    }
                headers = {
                    "HTTP_AUTHORIZATION": "Invalid JWT"
                }

            elif flag == 7:
                # Expired JWT
                data = {
                    'userId': self.user1.user_id,
                    'conversationName': self.conv_name,
                    'members': self.members
                    }
                payload = {
                    "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
                    "exp": int(time.time()) - EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": self.user1.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 8:
                # Missing JWT
                data = {
                    'userId': self.user1.user_id,
                    'conversationName': self.conv_name,
                    'members': self.members
                    }
                headers = {}

            elif flag == 9:
                # Unauthorized
                data = {
                    'userId': self.user1.user_id,
                    'conversationName': self.conv_name,
                    'members': self.members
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

            elif flag == 10:
                # success JWT
                data = {
                    'userId': self.user3.user_id,
                    'conversationId': self.conv.conversation_id,
                    }
                payload = {
                    "iat": int(time.time()),
                    "exp": int(time.time()) + EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": self.user3.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 11:
                # Invalid JWT
                data = {
                    'userId': self.user3.user_id,
                    'conversationId': self.conv.conversation_id,
                    }
                headers = {
                    "HTTP_AUTHORIZATION": "Invalid JWT"
                }

            elif flag == 12:
                # Expired JWT
                data = {
                    'userId': self.user3.user_id,
                    'conversationId': self.conv.conversation_id,
                    }
                payload = {
                    "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
                    "exp": int(time.time()) - EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": self.user3.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 13:
                # Missing JWT
                data = {
                    'userId': self.user3.user_id,
                    'conversationId': self.conv.conversation_id,
                    }
                headers = {}

            elif flag == 14:
                # Unauthorized
                data = {
                    'userId': self.user3.user_id,
                    'conversationId': self.conv.conversation_id,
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

            elif flag == 15:
                # success JWT
                data = {
                    'userId': self.user1.user_id,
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

            elif flag == 16:
                # Invalid JWT
                data = {
                    'userId': self.user1.user_id,
                    }
                headers = {
                    "HTTP_AUTHORIZATION": "Invalid JWT"
                }

            elif flag == 17:
                # Expired JWT
                data = {
                    'userId': self.user1.user_id,
                    }
                payload = {
                    "iat": int(time.time()) - EXPIRE_IN_SECONDS * 2,
                    "exp": int(time.time()) - EXPIRE_IN_SECONDS,
                    "data": {
                        "user_id": self.user1.user_id
                    }
                }
                headers = {
                    "HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)
                }

            elif flag == 18:
                # Missing JWT
                data = {
                    'userId': self.user1.user_id,
                    }
                headers = {}

            elif flag == 19:
                # Unauthorized
                data = {
                    'userId': self.user1.user_id,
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

            # FIXME: OTHER @param flag is INVALID, should be enclosed with `else`

            req_data = {"data": data, "headers": headers}
            return test_fn(self, req_data, *args, **kargs) # must pass `self` as the first param placeholder
        return wrapper
    return decorator

@contextmanager
def check_conv(self, tf):
    conv = Conversation.objects.filter(
        conversation_name=self.conv_name,
        conversation_type='group',
        owner=self.user1
    ).first()
    if tf == 1:
        self.assertFalse(conv == None)
        self.assertSetEqual(set(self.members), set([m.user_id for m in conv.members.all()]))

    yield conv

# used to exchange request user and target user
def exchange_request_and_target(data: dict) -> dict:
    data_new = data.copy()
    data_new["request_user_id"], data_new["target_user_id"] =  data_new["target_user_id"], data_new["request_user_id"]
    return data_new

# user_id => JWT
def user_id_to_jwt_header(user_id: int) -> dict:
    payload = {
        "iat": int(time.time()),
        "exp": int(time.time()) + EXPIRE_IN_SECONDS,
        "data": {
            "user_id": user_id
        }
    }
    return {"HTTP_AUTHORIZATION": generate_jwt_token(payload, SALT)}