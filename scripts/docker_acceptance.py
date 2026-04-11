from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from urllib.error import HTTPError
from urllib import request as urlrequest

from playwright.sync_api import sync_playwright


API_URL = os.getenv("DOCKER_ACCEPTANCE_API_URL", "http://127.0.0.1:8000")
WEB_URL = os.getenv("DOCKER_ACCEPTANCE_WEB_URL", "http://127.0.0.1:3000")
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


def json_get(url: str) -> dict:
    try:
        with urlrequest.urlopen(url, timeout=20) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GET {url} failed with HTTP {exc.code}: {body}") from exc


def register_user(username: str, password: str) -> dict:
    return api_request("/user/register", {"username": username, "password": password}, method="POST")


def login_page(page, username: str, password: str) -> None:
    page.goto(WEB_URL, wait_until="networkidle")
    inputs = page.locator(".ant-tabs-tabpane-active input")
    inputs.nth(0).fill(username)
    inputs.nth(1).fill(password)
    page.locator(".ant-tabs-tabpane-active button.ant-btn-primary").click()
    page.wait_for_url("**/home**", timeout=30000)
    page.wait_for_timeout(1200)


def main() -> int:
    suffix = str(int(time.time()))[-6:]
    password = "Docker123!"
    try:
        user_a = register_user(f"acca{suffix}", password)
        user_b = register_user(f"accb{suffix}", password)
    except RuntimeError as exc:
        print("Docker acceptance blocked before UI testing.")
        print(str(exc))
        print("")
        print("Most likely the running containers are stale or the backend failed during startup/migration.")
        print("Recreate the stack with the latest repo state:")
        print("  sudo ./scripts/compose.sh down -v")
        print("  sudo ./scripts/compose.sh up --build")
        return 2

    api_request(
        "/friend/request/send",
        {"targetUserId": user_b["user"]["userId"]},
        token=user_a["token"],
        method="POST",
    )
    requests = api_request("/friend/requests", token=user_b["token"])
    request_id = requests["received"][0]["requestId"]
    api_request(
        "/friend/request/respond",
        {"requestId": request_id, "action": "accept"},
        token=user_b["token"],
        method="POST",
    )

    report: dict = {
        "users": [user_a["user"]["username"], user_b["user"]["username"]],
        "health": {
            "frontend": json_get(f"{WEB_URL}/api/health"),
            "backend": json_get(f"{API_URL}/health/"),
            "ready": json_get(f"{API_URL}/ready/"),
        },
    }

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page_a = browser.new_page(viewport={"width": 1440, "height": 1024})
        page_b = browser.new_page(viewport={"width": 1440, "height": 1024})

        for page in (page_a, page_b):
            page.route(
                "**/api/**",
                lambda route: route.continue_(
                    url=route.request.url.replace(f"{WEB_URL}/api", API_URL)
                ),
            )

        login_page(page_a, user_a["user"]["username"], password)
        login_page(page_b, user_b["user"]["username"], password)

        page_a.screenshot(path=str(ARTIFACT_DIR / "docker-acceptance-home-a.png"), full_page=True)

        layout = page_a.evaluate(
            """
            () => {
              const button = Array.from(document.querySelectorAll('button'))
                .find((item) => item.textContent && item.textContent.includes('置顶'));
              const firstItem = document.querySelector('.ant-list-item');
              if (!button || !firstItem) {
                return {available: false};
              }
              const filterBar = button.parentElement;
              const fb = filterBar.getBoundingClientRect();
              const fi = firstItem.getBoundingClientRect();
              return {
                available: true,
                filterBottom: fb.bottom,
                firstTop: fi.top,
                overlapped: fi.top < fb.bottom
              };
            }
            """
        )

        page_a.get_by_text(user_b["user"]["username"]).first.click()
        page_a.locator("textarea").fill(f"docker acceptance message {suffix}")
        page_a.get_by_role("button", name="发送(Enter)").click()
        page_b.get_by_text(user_a["user"]["username"]).first.wait_for(timeout=10000)
        badges_before = page_b.locator(".ant-badge-count").all_inner_texts()
        page_b.get_by_text(user_a["user"]["username"]).first.click()
        page_b.wait_for_timeout(2500)
        badges_after = page_b.locator(".ant-badge-count").all_inner_texts()
        badge_persists = any(text.strip() not in ("", "0") for text in badges_after)

        page_b.screenshot(path=str(ARTIFACT_DIR / "docker-acceptance-home-b.png"), full_page=True)
        browser.close()

    report["layout"] = layout
    report["unread"] = {
        "badgesBefore": badges_before,
        "badgesAfter": badges_after,
        "badgePersists": badge_persists,
    }
    report["status"] = {
        "layoutOk": bool(layout.get("available")) and not bool(layout.get("overlapped")),
        "unreadOk": not badge_persists,
    }

    output_path = ARTIFACT_DIR / "docker-acceptance-report.json"
    output_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))

    return 0 if report["status"]["layoutOk"] and report["status"]["unreadOk"] else 1


if __name__ == "__main__":
    sys.exit(main())
