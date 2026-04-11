from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib import request as urlrequest

from playwright.sync_api import BrowserContext, Page, sync_playwright


API_URL = os.getenv("DEEP_ACCEPTANCE_API_URL", "http://127.0.0.1:18000")
WEB_URL = os.getenv("DEEP_ACCEPTANCE_WEB_URL", "http://127.0.0.1:13000")
ARTIFACT_DIR = Path("artifacts")
ARTIFACT_DIR.mkdir(exist_ok=True)


def api_request(path: str, payload: dict | None = None, token: str | None = None, method: str = "GET") -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    req = urlrequest.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload or {}).encode("utf-8") if method != "GET" else None,
        headers=headers,
        method=method,
    )
    try:
        with urlrequest.urlopen(req, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"{method} {path} failed with HTTP {exc.code}: {body}") from exc


def expect_http_error(path: str, payload: dict | None = None, token: str | None = None, method: str = "GET") -> tuple[int, dict]:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    req = urlrequest.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload or {}).encode("utf-8") if method != "GET" else None,
        headers=headers,
        method=method,
    )
    try:
        with urlrequest.urlopen(req, timeout=20) as response:
            return response.status, json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        return exc.code, json.loads(exc.read().decode("utf-8"))


def register_user(username: str, password: str) -> dict:
    return api_request("/user/register", {"username": username, "password": password}, method="POST")


def attach_api_proxy(page: Page) -> None:
    page.route(
        "**/api/**",
        lambda route: route.continue_(url=route.request.url.replace(f"{WEB_URL}/api", API_URL)),
    )


def login_page(page: Page, username: str, password: str) -> None:
    page.goto(WEB_URL, wait_until="networkidle")
    inputs = page.locator(".ant-tabs-tabpane-active input")
    inputs.nth(0).fill(username)
    inputs.nth(1).fill(password)
    page.locator(".ant-tabs-tabpane-active button.ant-btn-primary").click()
    page.wait_for_url("**/home**", timeout=30000)
    page.wait_for_timeout(1500)


def main() -> int:
    suffix = str(int(time.time()))[-6:]
    password = "Deep123!"

    report: dict = {"api": {}, "ui": {}, "status": {}}

    health_frontend = json.loads(urlrequest.urlopen(f"{WEB_URL}/api/health", timeout=10).read().decode())
    health_backend = api_request("/health/")
    ready_backend = api_request("/ready/")
    metrics_before = api_request("/metrics/")
    report["api"]["health"] = {
        "frontend": health_frontend,
        "backend": health_backend,
        "ready": ready_backend,
        "metricsAvailable": "metrics" in metrics_before,
    }

    owner = register_user(f"owner{suffix}", password)
    member = register_user(f"member{suffix}", password)
    outsider = register_user(f"outsider{suffix}", password)
    extra = register_user(f"extra{suffix}", password)
    ui_a = register_user(f"uia{suffix}", password)
    ui_b = register_user(f"uib{suffix}", password)

    wrong_login_status, wrong_login_body = expect_http_error(
        "/user/login",
        {"username": owner["user"]["username"], "password": "bad-pass"},
        method="POST",
    )
    public_info = api_request(f"/user/info?user_id={owner['user']['userId']}")
    private_info_status, _ = expect_http_error("/user/private", method="GET")
    profile_update = api_request(
        "/user/profile/update",
        {"title": "QA Lead", "currentPassword": password, "newPassword": "Deep1234!"},
        token=owner["token"],
        method="POST",
    )
    relogin = api_request(
        "/user/login",
        {"username": owner["user"]["username"], "password": "Deep1234!"},
        method="POST",
    )
    owner["token"] = relogin["token"]

    friend_request = api_request(
        "/friend/request/send",
        {"targetUserId": member["user"]["userId"]},
        token=owner["token"],
        method="POST",
    )
    inbox = api_request("/friend/requests", token=member["token"])
    friend_accept = api_request(
        "/friend/request/respond",
        {"requestId": friend_request["request"]["requestId"], "action": "accept"},
        token=member["token"],
        method="POST",
    )
    repeat_accept = api_request(
        "/friend/request/respond",
        {"requestId": friend_request["request"]["requestId"], "action": "accept"},
        token=member["token"],
        method="POST",
    )
    owner_contacts = api_request("/friend/list", token=owner["token"])
    member_contacts = api_request("/friend/list", token=member["token"])

    group = api_request(
        "/conversation/create",
        {
            "conversationName": f"Deep Group {suffix}",
            "description": "acceptance coverage group",
            "memberIds": [member["user"]["userId"]],
            "isDiscoverable": True,
        },
        token=owner["token"],
        method="POST",
    )
    group_id = group["conversation"]["conversationId"]
    member_conversations = api_request("/conversation/list", token=member["token"])
    discover = api_request("/conversation/discover?q=Deep", token=outsider["token"])
    self_join = api_request(
        "/conversation/request/create",
        {"conversationId": group_id, "note": "want in"},
        token=outsider["token"],
        method="POST",
    )
    pending_join_requests = api_request(f"/conversation/requests?conversationId={group_id}", token=owner["token"])
    accept_self_join = api_request(
        "/conversation/accept",
        {"conversationId": group_id, "requestId": self_join["request"]["requestId"], "action": "accept"},
        token=owner["token"],
        method="POST",
    )
    member_add_request = api_request(
        "/conversation/invite",
        {"conversationId": group_id, "inviteUserId": extra["user"]["userId"]},
        token=member["token"],
        method="POST",
    )
    pending_member_add = api_request(f"/conversation/requests?conversationId={group_id}", token=owner["token"])
    accept_member_add = api_request(
        "/conversation/accept",
        {"conversationId": group_id, "requestId": member_add_request["request"]["requestId"], "action": "accept"},
        token=owner["token"],
        method="POST",
    )
    preference_update = api_request(
        "/conversation/preferences",
        {"conversationId": group_id, "isPinned": True, "isMuted": True, "isArchived": True},
        token=member["token"],
        method="POST",
    )

    text_message = api_request(
        "/message/send",
        {"conversationId": friend_accept["conversationId"], "messageBody": f"deep text {suffix}", "clientMessageId": f"text-{suffix}"},
        token=owner["token"],
        method="POST",
    )
    duplicate_text = api_request(
        "/message/send",
        {"conversationId": friend_accept["conversationId"], "messageBody": f"deep text {suffix}", "clientMessageId": f"text-{suffix}"},
        token=owner["token"],
        method="POST",
    )
    reply_message = api_request(
        "/message/send",
        {
            "conversationId": friend_accept["conversationId"],
            "messageBody": "reply body",
            "replyToId": text_message["message"]["messageId"],
            "clientMessageId": f"reply-{suffix}",
        },
        token=member["token"],
        method="POST",
    )
    link_message = api_request(
        "/message/send",
        {
            "conversationId": friend_accept["conversationId"],
            "messageBody": f"check https://example.com/{suffix}",
            "messageType": "link",
            "clientMessageId": f"link-{suffix}",
        },
        token=owner["token"],
        method="POST",
    )
    image_message = api_request(
        "/message/send",
        {
            "conversationId": friend_accept["conversationId"],
            "messageBody": "tiny image",
            "messageType": "image",
            "metadata": {"name": "tiny.png", "dataUrl": "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+i0noAAAAASUVORK5CYII=", "mimeType": "image/png"},
            "clientMessageId": f"img-{suffix}",
        },
        token=owner["token"],
        method="POST",
    )
    file_message = api_request(
        "/message/send",
        {
            "conversationId": friend_accept["conversationId"],
            "messageBody": "tiny file",
            "messageType": "file",
            "metadata": {"name": "tiny.txt", "dataUrl": "data:text/plain;base64,aGVsbG8=", "mimeType": "text/plain"},
            "clientMessageId": f"file-{suffix}",
        },
        token=owner["token"],
        method="POST",
    )
    edited_message = api_request(
        "/message/edit",
        {"messageId": text_message["message"]["messageId"], "messageBody": f"deep text edited {suffix}"},
        token=owner["token"],
        method="POST",
    )
    deleted_message = api_request(
        "/message/delete",
        {"messageId": link_message["message"]["messageId"]},
        token=owner["token"],
        method="POST",
    )
    search_results = api_request(
        f"/message/search?conversationId={friend_accept['conversationId']}&q=edited",
        token=member["token"],
    )
    pulled_messages = api_request(
        f"/message/pull?conversationId={friend_accept['conversationId']}&after=0&limit=50",
        token=member["token"],
    )
    api_request(
        "/conversation/markread",
        {"conversationId": friend_accept["conversationId"], "readIndex": reply_message["message"]["createTime"]},
        token=member["token"],
        method="POST",
    )
    monotonic_read = api_request(
        "/conversation/markread",
        {"conversationId": friend_accept["conversationId"], "readIndex": 1},
        token=member["token"],
        method="POST",
    )

    audit_log_path = Path("im-backend/im-backend/audit.log")
    audit_log_exists = audit_log_path.exists()
    audit_log_tail = audit_log_path.read_text(encoding="utf-8")[-2000:] if audit_log_exists else ""
    load_test_path = Path("artifacts/load-test-results.json")

    report["api"]["auth"] = {
        "wrongLoginStatus": wrong_login_status,
        "wrongLoginCode": wrong_login_body.get("code"),
        "publicInfoKeys": sorted(public_info.keys()),
        "privateInfoUnauthorizedStatus": private_info_status,
        "profileUpdateTitle": profile_update["user"]["title"],
        "reloginTokenPresent": bool(relogin["token"]),
    }
    report["api"]["friends"] = {
        "inboxCount": len(inbox["received"]),
        "directConversationId": friend_accept["conversationId"],
        "repeatAcceptConversationId": repeat_accept.get("conversationId"),
        "ownerContacts": len(owner_contacts["contacts"]),
        "memberContacts": len(member_contacts["contacts"]),
    }
    report["api"]["groups"] = {
        "groupVisibleToMember": any(item["conversationId"] == group_id for item in member_conversations["conversations"]),
        "discoverableFound": any(item["conversationId"] == group_id for item in discover["conversations"]),
        "selfJoinAccepted": outsider["user"]["userId"] in [m["userId"] for m in accept_self_join["conversation"]["members"]],
        "memberInviteMode": member_add_request["mode"],
        "memberInviteAccepted": extra["user"]["userId"] in [m["userId"] for m in accept_member_add["conversation"]["members"]],
        "pendingRequestCounts": [len(pending_join_requests["requests"]), len(pending_member_add["requests"])],
        "preferenceFlags": preference_update["conversation"]["preferences"],
    }
    report["api"]["messages"] = {
        "duplicateMessageIdEqual": text_message["message"]["messageId"] == duplicate_text["message"]["messageId"],
        "replyToId": reply_message["message"]["replyToId"],
        "linkPreviewHost": link_message["message"]["metadata"]["preview"]["host"],
        "imageType": image_message["message"]["messageType"],
        "fileType": file_message["message"]["messageType"],
        "editedMessageBody": edited_message["message"]["messageBody"],
        "deletedFlag": deleted_message["message"]["isDeleted"],
        "searchCount": len(search_results["messages"]),
        "pullCount": len(pulled_messages["messages"]),
        "monotonicReadIndex": next(member_item["readIndex"] for member_item in monotonic_read["conversation"]["members"] if member_item["userId"] == member["user"]["userId"]),
    }
    report["api"]["ops"] = {
        "auditLogExists": audit_log_exists,
        "auditLogMentions": {
            "friendRequest": "friend.request" in audit_log_tail,
            "conversationJoin": "conversation.join_request" in audit_log_tail or "conversation.self_join_request" in audit_log_tail,
            "messageDelete": "message.delete" in audit_log_tail,
        },
        "loadTestArtifactExists": load_test_path.exists(),
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context_a = browser.new_context(viewport={"width": 1440, "height": 1024}, permissions=["notifications"])
        context_b = browser.new_context(viewport={"width": 1440, "height": 1024}, permissions=["notifications"])
        page_a = context_a.new_page()
        page_b = context_b.new_page()
        auth_guard_page = browser.new_page()
        mobile_context = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["notifications"])
        mobile_page = mobile_context.new_page()

        for page in (page_a, page_b, auth_guard_page, mobile_page):
            attach_api_proxy(page)

        ui_friend_request = api_request(
            "/friend/request/send",
            {"targetUserId": ui_b["user"]["userId"]},
            token=ui_a["token"],
            method="POST",
        )
        ui_inbox = api_request("/friend/requests", token=ui_b["token"])
        api_request(
            "/friend/request/respond",
            {"requestId": ui_inbox["received"][0]["requestId"], "action": "accept"},
            token=ui_b["token"],
            method="POST",
        )

        auth_guard_page.goto(f"{WEB_URL}/home", wait_until="networkidle")
        auth_guard_page.wait_for_timeout(1000)
        auth_guard_redirected = auth_guard_page.url.rstrip("/") == WEB_URL.rstrip("/")

        login_page(page_a, ui_a["user"]["username"], password)
        login_page(page_b, ui_b["user"]["username"], password)
        login_page(mobile_page, ui_a["user"]["username"], password)

        # home UI baseline
        page_a.get_by_role("button", name="全 部").wait_for(timeout=10000)

        # conversation search
        page_a.get_by_placeholder("搜索会话，按回车搜索用户").fill(ui_b["user"]["username"])
        page_a.wait_for_timeout(500)

        # unread and realtime
        page_a.get_by_text(ui_b["user"]["username"]).first.click()
        page_a.locator("textarea").fill(f"ui message {suffix}")
        page_a.get_by_role("button", name="发送(Enter)").click()
        page_a.get_by_text(f"ui message {suffix}").first.wait_for(timeout=5000)
        page_b.get_by_text(ui_a["user"]["username"]).first.wait_for(timeout=10000)
        badges_before = page_b.locator(".ant-badge-count").all_inner_texts()
        page_b.get_by_text(ui_a["user"]["username"]).first.click()
        page_b.wait_for_timeout(2500)
        badges_after = page_b.locator(".ant-badge-count").all_inner_texts()

        # layout
        layout = page_a.evaluate(
            """
            () => {
              const button = Array.from(document.querySelectorAll('button'))
                .find((item) => item.textContent && item.textContent.includes('置顶'));
              const firstItem = document.querySelector('.ant-list-item');
              if (!button || !firstItem) return {available:false};
              const fb = button.parentElement.getBoundingClientRect();
              const fi = firstItem.getBoundingClientRect();
              return {available:true, filterBottom:fb.bottom, firstTop:fi.top, overlapped:fi.top < fb.bottom};
            }
            """
        )

        # friends page batch UI
        page_a.locator(".ant-float-btn").click()
        page_a.get_by_role("button", name="好友列表").click()
        page_a.wait_for_url("**/friends**", timeout=10000)
        page_a.wait_for_timeout(1000)
        friends_page_text = page_a.locator("body").inner_text()

        # mobile chat usability
        mobile_page.get_by_text(ui_b["user"]["username"]).first.click()
        mobile_page.wait_for_timeout(1000)
        mobile_textarea_visible = mobile_page.locator("textarea").is_visible()

        page_a.screenshot(path=str(ARTIFACT_DIR / "deep-acceptance-home-a.png"), full_page=True)
        page_b.screenshot(path=str(ARTIFACT_DIR / "deep-acceptance-home-b.png"), full_page=True)
        mobile_page.screenshot(path=str(ARTIFACT_DIR / "deep-acceptance-mobile.png"), full_page=True)

        browser.close()

    report["ui"] = {
        "authGuardRedirected": auth_guard_redirected,
        "layout": layout,
        "unread": {
            "before": badges_before,
            "after": badges_after,
            "persists": any(text.strip() not in ("", "0") for text in badges_after),
        },
        "friendsPageHasBatchGroup": "批量分组" in friends_page_text,
        "friendsPageHasGroupTags": "全部" in friends_page_text,
        "mobileChatOpened": mobile_page is not None,
        "mobileTextareaVisible": mobile_textarea_visible,
    }

    report["status"] = {
        "authOk": wrong_login_status == 401 and private_info_status == 401 and bool(relogin["token"]),
        "friendFlowOk": len(owner_contacts["contacts"]) == 1 and len(member_contacts["contacts"]) == 1 and friend_accept["conversationId"] == repeat_accept["conversationId"],
        "groupFlowOk": report["api"]["groups"]["groupVisibleToMember"] and report["api"]["groups"]["discoverableFound"] and report["api"]["groups"]["selfJoinAccepted"] and report["api"]["groups"]["memberInviteAccepted"],
        "messageFlowOk": report["api"]["messages"]["duplicateMessageIdEqual"] and report["api"]["messages"]["replyToId"] == text_message["message"]["messageId"] and report["api"]["messages"]["deletedFlag"],
        "opsOk": audit_log_exists and load_test_path.exists(),
        "uiOk": auth_guard_redirected and not layout.get("overlapped", True) and not report["ui"]["unread"]["persists"] and report["ui"]["friendsPageHasBatchGroup"] and report["ui"]["friendsPageHasGroupTags"] and report["ui"]["mobileTextareaVisible"],
    }

    output_path = ARTIFACT_DIR / "deep-acceptance-report.json"
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))

    return 0 if all(report["status"].values()) else 1


if __name__ == "__main__":
    sys.exit(main())
