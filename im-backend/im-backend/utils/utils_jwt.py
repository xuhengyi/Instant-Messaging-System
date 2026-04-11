from django.conf import settings
from django.http import HttpRequest

from common.auth import decode_token, issue_token, read_bearer_token
from utils.utils_request import request_failed

SALT = settings.SECRET_KEY.encode("utf-8")
EXPIRE_IN_SECONDS = settings.TOKEN_TTL_SECONDS
ALT_CHARS = "-_".encode("utf-8")


def b64url_encode(s):
    if isinstance(s, str):
        return s
    return s.decode("utf-8")


def b64url_decode(s: str, decode_to_str=True):
    return s if decode_to_str else s.encode("utf-8")


def generate_jwt_token(user_id: int):
    return issue_token(user_id)


def check_jwt_token(token: str):
    return decode_token(read_bearer_token(token))


def check_jwt_lazy(req: HttpRequest, user_id: int):
    user_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_id_jwt is None or user_id != user_id_jwt["user_id"]:
        return request_failed(2, 'Invalid or expired JWT', 401)
    return None
