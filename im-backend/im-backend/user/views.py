from django.shortcuts import render
import json
from django.http import HttpRequest, HttpResponse
from friend.models import Friend
from message.models import Message
from user.models import User
from utils.utils_request import BAD_METHOD, request_failed, request_success, return_field
from utils.utils_require import CheckRequire, require, require_get, check_valid_param
from utils.utils_time import get_timestamp
from utils.utils_jwt import generate_jwt_token, check_jwt_token
from django.contrib.auth.hashers import make_password, check_password

INVALID_EXPIRED_JWT = "Invalid or expired JWT"
USER_404 = "User not found"

# Create your views here.

def startup(req: HttpRequest):
    return HttpResponse("10kgFishToday")

def exception_handler(req: HttpRequest):
    # Handle Internal Server Error(500)
    return request_failed(-4, "Database I/O error", 500)

@CheckRequire
def login(req: HttpRequest):
    # the login function should handle following situaitons:
    # user not exist:
    # correct passwd: return request_success with jwt_token
    # wrong passwd:
    if req.method != 'POST':
        return BAD_METHOD

    body = json.loads(req.body.decode("utf-8"))

    # def require(body, key, type="string", err_msg=None, err_code=-2)
    username = require(body, "username", "string", err_msg="Missing or error type of [username]")
    password = require(body, "password", "string", err_msg="Missing or error type of [password]")
    bad_params = check_valid_param({'username': username, "password": password})
    if bad_params != []:
        return request_failed(-1, f"Bad param {[bad for bad in bad_params]}", 400)
    if not User.objects.filter(user_name=username).exists():
        # {
        #   "code": -4,
        #   "info": "User not found"
        # }
        return request_failed(-4, USER_404, 404)
    else:
        user = User.objects.get(user_name=username)
        passwd = user.password
        if check_password(password, passwd):
            # def request_success(data={}): data is the jwt token
            jwt_token = generate_jwt_token(user_id=user.user_id)
            return request_success({"token": jwt_token, "user_id": user.user_id})
        else:
            # {
            #     "code": 2,
            #     "info": "Wrong password"
            # }
            return request_failed(2, "Wrong Password", 401)

@CheckRequire
def register(req: HttpRequest):
    # the register function should handle following situaitons:
    # user already exist:
    #
    if req.method != 'POST':
        return BAD_METHOD

    body = json.loads(req.body.decode("utf-8"))

    # def require(body, key, type="string", err_msg=None, err_code=-2)
    username = require(body, "username", "string", err_msg="Missing or error type of [username]")
    password = require(body, "password", "string", err_msg="Missing or error type of [password]")
    bad_params = check_valid_param({'username': username, "password": password})
    if bad_params != []:
        return request_failed(-1, f"Bad param {[bad for bad in bad_params]}", 400)
    # encode password
    password = make_password(password)
    if User.objects.filter(user_name=username).exists():
        # User already exists
        return request_failed(-1, 'User already exists', 400)
    else:
        # create new user
        user = User(user_name=username, password=password, created_time=get_timestamp())
        user.save()
        jwt_token = generate_jwt_token(user_id=user.user_id)
        return request_success({"token": jwt_token})

@CheckRequire
def user_delete(req: HttpRequest):
    # delete an user
    # if expired JWT:
    # if unauthorized:

    # request body：
    # {
    #     "user_id": "string"
    # }
    if req.method != 'DELETE':
        return BAD_METHOD

    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "user_id", "int", err_msg="Missing or error type of [user_id]")

    user_name_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_name_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    user_body = User.objects.filter(user_id=user_id)

    if not user_body.exists():
        return request_failed(-1, "Bad param [user_id]", 400)

    if user_id != user_name_jwt["user_id"]:
        return request_failed(3, "Unable to delete other accounts", 403)


    user = user_body.first()

    # Remove all private chats (Friend relations are removed by CASCADE automatically, but their conversations are not)
    friend_relations = Friend.objects.filter(user_id=user)
    for relation in friend_relations:
        Message.objects.filter(conversation=relation.conversation).delete()
        relation.conversation.delete()

    user_body.delete()
    return request_success()

@CheckRequire
def logout(req: HttpRequest):
    # request body：
    # {
    #     "user_id": "string"
    # }
    if req.method != 'DELETE':
        return BAD_METHOD

    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "user_id", "int", err_msg="Missing or error type of [user_id]")

    user_name_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_name_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    user_body = User.objects.filter(user_id=user_id)

    if not user_body.exists():
        return request_failed(-1, "Bad param [user_id]", 400)

    if user_id != user_name_jwt["user_id"]:
        return request_failed(3, "Unable to logout other accounts", 403)

    return request_success()

@CheckRequire
def user_info(req: HttpRequest):
    if req.method != 'GET':
        return BAD_METHOD

    id = req.GET.get("user_id")
    if id is None:
        return request_failed(-1, "Missing or error type [user_id]", 400)
    else:
        id = require_get(id, "int", err_code=-1)
        if id < 1:
            return request_failed(-1, "Bad param [user_id]", 400)
    user = User.objects.filter(user_id = id).first()    # return None if user not exists

    # {
    #     "code": -4,
    #     "info": "User not found"
    # }
    if not user:
        return request_failed(-4, USER_404, 404)
    else:
        username = user.user_name
        avatar = user.gravatar_url()
        return request_success(data={
            "username": username,
            "avatar": avatar
        })

@CheckRequire
def user_private(req: HttpRequest):
    if req.method != 'GET':
        return BAD_METHOD

    id = req.GET.get("user_id")
    if id is None:
        return request_failed(-1, "Missing or error type [user_id]", 400)
    else:
        id = require_get(id, "int", err_code=-1)
        if id < 1:
            return request_failed(-1, "Bad param [user_id]", 400)
    user = User.objects.filter(user_id = id).first()    # return None if user not exists

    if not user:
        return request_failed(-4, USER_404, 404)
    # jwt authorization
    user_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_id_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    if id != user_id_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    return request_success(data={
        "email": user.email,
        "phone": user.phone
    })

@CheckRequire
def user_edit(req: HttpRequest):
    if req.method != 'POST':
        return BAD_METHOD
    # request header: JWT
    # request body:
    # {
    #     "user_id": 0,
    #     "password": "string",
    #     "modified": {
    #         "username": "string",
    #         "password": "string",
    #         "email": "string",
    #         "phone": "string"
    #     }
    # }
    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "user_id", "int", err_msg="Missing or error type of [user_id]")
    user = User.objects.filter(user_id = user_id).first()
    if not user:
        return request_failed(-4, USER_404, 404)

    # check jwt first
    user_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_id_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)
    if user_id != user_id_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    # check password
    passwd = require(body, "password", 'string', err_msg="Missing or error type of [password]")
    if not check_password(passwd, user.password):
        return request_failed(2, "Wrong password", 401)

    modified = require(body, "modified", "dict", err_msg="Missing or error type of [modified]")

    if "password" in modified.keys():
        user.password = make_password(modified["password"])

    if "email" in modified.keys():
        user.email = modified["email"]

    if "phone" in modified.keys():
        user.phone = modified["phone"]

    user.save()

    return request_success()

@CheckRequire
def user_rename(req: HttpRequest):
    if req.method != 'POST':
        return BAD_METHOD
    # headers: JWT
    # body:
    # {
    #     "user_id": 0,
    #     "newname": "string"
    # }
    body = json.loads(req.body.decode("utf-8"))
    user_id = require(body, "user_id", "int", err_msg="Missing or error type of [user_id]")
    user = User.objects.filter(user_id = user_id).first()
    if not user:
        return request_failed(-4, USER_404, 404)

    user_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if user_id_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)
    if user_id != user_id_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    newname = require(body, "newname", "string", err_msg="Missing or error type of [newname]")

    # if new name is already used by others
    if User.objects.filter(user_name = newname).exists():
        return request_failed(2, 'Username already exists', 400)

    user.user_name = newname
    user.save()

    return request_success()