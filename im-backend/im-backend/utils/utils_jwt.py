import datetime
import hashlib
import hmac
import time
import json
import base64
from typing import Optional

from django.http import HttpRequest

from utils.utils_request import request_failed

# c.f. https://thuse-course.github.io/course-index/basic/jwt/#jwt
# !Important! Change this to your own salt, better randomly generated!"
SALT = ("Okawaiikoto" + datetime.datetime.now().strftime("%Y%m%d%H%M")).encode("utf-8")
EXPIRE_IN_SECONDS = 60 * 60 * 24 * 1  # 1 day
ALT_CHARS = "-_".encode("utf-8")

def b64url_encode(s):
    if isinstance(s, str):
        return base64.b64encode(s.encode("utf-8"), altchars=ALT_CHARS).decode("utf-8")
    else:
        return base64.b64encode(s, altchars=ALT_CHARS).decode("utf-8")

def b64url_decode(s: str, decode_to_str=True):
    if decode_to_str:
        return base64.b64decode(s, altchars=ALT_CHARS).decode("utf-8")
    else:
        return base64.b64decode(s, altchars=ALT_CHARS)

def generate_jwt_token(user_id: int):
    # * header
    header = {
        "alg": "HS256",
        "typ": "JWT"
    }
    # dump to str. remove `\n` and space after `:`
    header_str = json.dumps(header, separators=(",", ":"))
    # use base64url to encode, instead of base64
    header_b64 = b64url_encode(header_str)

    # * payload
    payload = {
        "iat": int(time.time()),
        "exp": int(time.time()) + EXPIRE_IN_SECONDS,
        "data": {
            "user_id": user_id
            # And more data for your own usage
        }
    }
    payload_str = json.dumps(payload, separators=(",", ":"))
    payload_b64 = b64url_encode(payload_str)

    # * signature
    signature_raw = header_b64 + "." + payload_b64
    signature = hmac.new(SALT, signature_raw.encode("utf-8"), digestmod=hashlib.sha256).digest()
    signature_b64 = b64url_encode(signature)

    return header_b64 + "." + payload_b64 + "." + signature_b64


def check_jwt_token(token: str) -> Optional[dict]:
    # * Split token
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except:
        return None

    payload_str = b64url_decode(payload_b64)

    # * Check signature
    signature_str_check = header_b64 + "." + payload_b64
    signature_check = hmac.new(SALT, signature_str_check.encode("utf-8"), digestmod=hashlib.sha256).digest()
    signature_b64_check = b64url_encode(signature_check)

    if signature_b64_check != signature_b64:
        return None

    # Check expire
    payload = json.loads(payload_str)
    if payload["exp"] < time.time():
        return None

    return payload["data"]


def check_jwt_lazy(req: HttpRequest, user_id: int):
    '''Returns None if JWT is valid.'''
    user_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_id_jwt is None or user_id != user_id_jwt["user_id"]:
        return request_failed(2, 'Invalid or expired JWT', 401)
    return None