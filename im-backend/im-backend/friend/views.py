import json
from django.http import HttpRequest, HttpResponse
from conversation.models import Conversation
from user.models import User
from .models import Friend
from utils.utils_request import BAD_METHOD, request_failed, request_success, return_field
from utils.utils_require import CheckRequire, require, require_get, check_valid_param
from utils.utils_time import get_timestamp
from utils.utils_jwt import generate_jwt_token, check_jwt_token
from django.contrib.auth.hashers import make_password, check_password

INVALID_EXPIRED_JWT = "Invalid or expired JWT"
USER_404 = "User not found"

# Create your views here.

def startup(req: HttpRequest):
    return HttpResponse("friend page")

def exception_handler(req: HttpRequest):
    # Handle Internal Server Error(500)
    return request_failed(-4, "Database I/O error", 500)

@CheckRequire
def search_user(req: HttpRequest):
    if req.method != "GET":
        return BAD_METHOD

    username = req.GET.get("username")
    if username is None:
        return request_failed(-1, "Missing or error type [username]", 400)
    else:
        username = require_get(username, "string", err_code=-1)
    # blank input GET
    bad_params = check_valid_param(rec={"username": username})
    if bad_params != []:
        return request_failed(-1, f"Bad param {[bad for bad in bad_params]}", 400)
    users = User.objects.filter(user_name__contains=username)
    return request_success(data={"users": [user.serialize() for user in users.all()]})

@CheckRequire
def friend(req: HttpRequest):
    """ NOTE:
    this function assembles add_friend, accept, delete_friend
    routing: friend/op?op_type={"add"/"accept"/"delete"}
    request header: JWT
    request body:
    {
        "request_user_id": int,
        "target_user_id": int
    } """
    if req.method != 'POST':
        return BAD_METHOD
    op = req.GET.get("op_type")
    if op is None:
        return request_failed(-1, "Missing or error type [op_type]", 400)
    else:
        op = require_get(op, "string", err_code=-1)
    body = json.loads(req.body.decode('utf-8'))
    request_id = require(body, "request_user_id", "int", err_msg="Missing or error type [request_user_id]", err_code=-2)
    target_id = require(body, "target_user_id", "int", err_msg="Missing or error type [target_user_id]", err_code=-2)
    if request_id < 1 or target_id < 1:
        return request_failed(-1, "Bad param [request_user_id]", 400)
    # requester authorized
    req_id_jwt = check_jwt_token(req.headers.get("Authorization"))
    if req_id_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)
    if request_id != req_id_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    # requester exists
    requester = User.objects.filter(user_id = request_id).first()
    if not requester:
        return request_failed(-1, "Bad param [request_user_id]", 400)

    # target exists
    target = User.objects.filter(user_id = target_id).first()
    if not target:
        return request_failed(-4, USER_404, 404)

    # Cannot send request to oneself
    if request_id == target_id:
        return request_failed(-3, "Cannot send friend request to oneself.", 403)

    if op == 'add':
        past_req = Friend.objects.filter(user_id = requester, friend_user_id = target).first()
        if past_req:
            # already friends
            if past_req.accepted:
                return request_failed(-3, "Can't send friend request to a friend.", 403)
            else:
                past_req.update_time = get_timestamp()
                past_req.save()
        else:
            request = Friend.objects.create(user_id = requester, friend_user_id = target, accepted = False)
            request.save()

    elif op == 'accept':
        records = Friend.objects.filter(user_id = target, friend_user_id = requester).first()
        if records is None or records.accepted == True:
            return request_failed(-3, "No sent friend request", 403)
        else:
            acc = Friend.objects.create(user_id = requester, friend_user_id = target, accepted = True)
            acc.accepted = True
            records.accepted = True
            
            conversation = Conversation.objects.create(
                conversation_name = "Private",
                conversation_type = "private",
                owner = requester
            )
            conversation.members.set([requester, target])
            conversation.save()

            acc.conversation = conversation
            records.conversation = conversation

            acc.save()
            records.save()


    elif op == 'delete':
        rel1 = Friend.objects.filter(user_id = requester, friend_user_id = target).first()
        rel2 = Friend.objects.filter(user_id = target, friend_user_id = requester).first()
        if rel1 is None or rel2 is None:
            return request_failed(-3, "Can't delete someone that is not your friend.", 403)
        elif rel1.accepted == False or rel2.accepted == False:
            return request_failed(-3, "Can't delete someone that is not your friend.", 403)
        else:
            conversation = rel1.conversation
            rel1.delete()
            rel2.delete()
            conversation.delete()


    else:
        return request_failed(-1, "Bad param [op_type]", 400)

    return request_success()

@CheckRequire
def friend_list(req: HttpRequest):
    if req.method != 'GET':
        return BAD_METHOD
    uid = req.GET.get('user_id')
    if uid is None:
        return request_failed(-1, "Missing or error type [op_type]", 400)
    else:
        uid = require_get(uid, "int", err_code=-1)

    uid_jwt = check_jwt_token(req.headers.get("Authorization"))
    if uid_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)
    if uid != uid_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    user = User.objects.filter(user_id = uid).first()
    if not user:
        return request_failed(-4, "User not found", 404)
    else:
        friends = [f.friend_serialize() for f in Friend.objects.filter(user_id=user, accepted=True)]
        return request_success(data={"friends": friends})

@CheckRequire
def requests(req: HttpRequest):
    if req.method != 'GET':
        return BAD_METHOD
    uid = req.GET.get('user_id')
    if uid is None:
        return request_failed(-1, "Missing or error type [op_type]", 400)
    else:
        uid = require_get(uid, "int", err_code=-1)

    uid_jwt = check_jwt_token(req.headers.get("Authorization"))
    if uid_jwt is None:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)
    if uid != uid_jwt["user_id"]:
        return request_failed(2, INVALID_EXPIRED_JWT, 401)

    user = User.objects.filter(user_id = uid).first()
    if not user:
        return request_failed(-4, "User not found", 404)
    else:
        requests = [f.serialize() for f in Friend.objects.filter(friend_user_id=user, accepted=False)]
        return request_success(data={"requests": requests})

@CheckRequire
def group(req: HttpRequest):
    if req.method != 'POST':
        return BAD_METHOD
    body = json.loads(req.body.decode('utf-8'))
    request_id = require(body, "request_user_id", "int", err_msg="Missing or error type [request_user_id]", err_code=-2)
    target_id = require(body, "target_user_id", "int", err_msg="Missing or error type [target_user_id]", err_code=-2)
    group = require(body, "group", "string", err_msg="Missing or error type [group]", err_code=-2)
    if request_id < 1:
        return request_failed(-1, 'Bad param [request_user_id]', 400)
    if target_id < 1:
        return request_failed(-1, 'Bad param [target_user_id]', 400)
    requester = User.objects.filter(user_id=request_id).first()
    target = User.objects.filter(user_id=target_id).first()
    if not requester or not target:
        return request_failed(-4, "User not found", 404)
    rela = Friend.objects.filter(user_id=requester, friend_user_id=target, accepted=True).first()
    if not rela:
        return request_failed(-3, "Can't set group for non-friends", 403)
    else:
        rela.add_tag(tag=group)
        rela.save()
        return request_success()