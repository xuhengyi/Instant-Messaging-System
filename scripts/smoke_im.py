from pathlib import Path
import json
import time
from urllib import request as urlrequest

from playwright.sync_api import sync_playwright


BASE_URL = "http://127.0.0.1:3000"
API_URL = "http://127.0.0.1:8000"
OUTPUT_DIR = Path("artifacts")
OUTPUT_DIR.mkdir(exist_ok=True)


def fill_auth_form(page, username: str, password: str, register: bool):
    if register:
        page.get_by_text("注册", exact=True).first.click()
    active_inputs = page.locator(".ant-tabs-tabpane-active input")
    active_inputs.nth(0).fill(username)
    active_inputs.nth(1).fill(password)
    if register:
        active_inputs.nth(2).fill(password)


def api_post(path: str, payload: dict, token: str | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    req = urlrequest.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST",
    )
    with urlrequest.urlopen(req) as response:
        return json.loads(response.read().decode("utf-8"))


def prepare_data(user_a: str, user_b: str, password: str):
    register_a = api_post("/user/register", {"username": user_a, "password": password})
    register_b = api_post("/user/register", {"username": user_b, "password": password})
    request_payload = api_post(
        "/friend/request/send",
        {"targetUserId": register_b["user"]["userId"]},
        register_a["token"],
    )
    api_post(
        "/friend/request/respond",
        {"requestId": request_payload["request"]["requestId"], "action": "accept"},
        register_b["token"],
    )


def login_user(page, username: str, password: str):
    page.goto(BASE_URL, wait_until="networkidle")
    fill_auth_form(page, username, password, False)
    page.locator(".ant-tabs-tabpane-active button.ant-btn-primary").click()
    page.wait_for_url("**/home**", timeout=30000)


def open_conversation(page, username: str):
    page.get_by_text(username).first.click()


def send_message(page, text: str):
    page.locator("textarea").fill(text)
    page.get_by_role("button", name="发送(Enter)").click()


def main():
    suffix = str(int(time.time()))[-6:]
    user_a = f"smokea{suffix}"
    user_b = f"smokeb{suffix}"
    password = "Smoke123!"
    message_text = f"smoke message {suffix}"

    prepare_data(user_a, user_b, password)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page_a = browser.new_page()
        page_b = browser.new_page()

        for page in (page_a, page_b):
            page.on("dialog", lambda dialog: dialog.accept())

        login_user(page_a, user_a, password)
        login_user(page_b, user_b, password)

        open_conversation(page_a, user_b)
        open_conversation(page_b, user_a)

        send_message(page_a, message_text)
        page_b.wait_for_timeout(2000)
        page_b.get_by_text(message_text).first.wait_for(timeout=10000)

        page_a.screenshot(path=str(OUTPUT_DIR / "smoke-user-a.png"), full_page=True)
        page_b.screenshot(path=str(OUTPUT_DIR / "smoke-user-b.png"), full_page=True)
        browser.close()


if __name__ == "__main__":
    main()
