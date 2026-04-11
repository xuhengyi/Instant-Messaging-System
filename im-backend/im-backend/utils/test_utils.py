import json

from django.contrib.auth.hashers import make_password

from common.auth import issue_token
from user.models import User


def create_user(username: str, password: str = "secret123", **extra) -> User:
    return User.objects.create(
        user_name=username,
        display_name=extra.pop("display_name", username.title()),
        password=make_password(password),
        **extra,
    )


def auth_headers(user: User) -> dict:
    return {"HTTP_AUTHORIZATION": issue_token(user.user_id)}


def api_post(client, url: str, payload: dict, headers: dict | None = None):
    return client.post(url, data=json.dumps(payload), content_type="application/json", **(headers or {}))


def api_get(client, url: str, params: dict | None = None, headers: dict | None = None):
    return client.get(url, data=params or {}, **(headers or {}))


def api_delete(client, url: str, payload: dict | None = None, headers: dict | None = None):
    return client.delete(url, data=json.dumps(payload or {}), content_type="application/json", **(headers or {}))


def assert_success(testcase, response, status_code: int = 200) -> dict:
    testcase.assertEqual(response.status_code, status_code)
    body = response.json()
    testcase.assertEqual(body["code"], 0)
    return body


def assert_error(testcase, response, status_code: int, code: int):
    testcase.assertEqual(response.status_code, status_code)
    testcase.assertEqual(response.json()["code"], code)
