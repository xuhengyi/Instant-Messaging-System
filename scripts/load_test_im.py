from __future__ import annotations

import asyncio
import json
import os
import statistics
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any
from urllib import parse as urlparse
from urllib import error as urlerror
from urllib import request as urlrequest

import websockets


API_URL = os.getenv("LOAD_TEST_API_URL", "http://127.0.0.1:8000")
WS_URL = os.getenv("LOAD_TEST_WS_URL", "ws://127.0.0.1:8000/ws/")
OUTPUT_DIR = Path("artifacts")
OUTPUT_DIR.mkdir(exist_ok=True)


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = max(0, min(len(ordered) - 1, int(round((len(ordered) - 1) * p))))
    return round(ordered[index], 2)


def safe_avg(values: list[float]) -> float:
    return round(statistics.mean(values), 2) if values else 0.0


def safe_max(values: list[float]) -> float:
    return round(max(values), 2) if values else 0.0


def api_request(path: str, method: str = "GET", payload: dict | None = None, token: str | None = None, query: dict | None = None) -> dict:
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = token
    url = f"{API_URL}{path}"
    if query:
        url += "?" + urlparse.urlencode(query)
    req = urlrequest.Request(
        url,
        data=json.dumps(payload or {}).encode("utf-8") if method != "GET" else None,
        headers=headers,
        method=method,
    )
    try:
        with urlrequest.urlopen(req, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
            body["_status"] = response.status
            return body
    except urlerror.HTTPError as exc:
        body = json.loads(exc.read().decode("utf-8"))
        body["_status"] = exc.code
        return body


def register_user(username: str, password: str) -> dict:
    return api_request("/user/register", method="POST", payload={"username": username, "password": password})


def create_direct_conversation(sender: dict, receiver: dict) -> int:
    sent = api_request(
        "/friend/request/send",
        method="POST",
        payload={"targetUserId": receiver["user"]["userId"]},
        token=sender["token"],
    )
    accepted = api_request(
        "/friend/request/respond",
        method="POST",
        payload={"requestId": sent["request"]["requestId"], "action": "accept"},
        token=receiver["token"],
    )
    return accepted["conversationId"]


async def connect_socket(token: str):
    websocket = await websockets.connect(f"{WS_URL}?token={token}", open_timeout=10, close_timeout=5)
    await websocket.recv()
    return websocket


async def measure_fanout(sender: dict, conversation_id: int, receiver_socket, iterations: int = 10) -> list[float]:
    latencies = []
    for index in range(iterations):
        payload = {
            "conversationId": conversation_id,
            "messageBody": f"fanout-{index}-{time.time_ns()}",
            "clientMessageId": f"fanout-{index}-{time.time_ns()}",
        }
        started = time.perf_counter()
        api_request("/message/send", method="POST", payload=payload, token=sender["token"])
        await receiver_socket.recv()
        latencies.append((time.perf_counter() - started) * 1000)
    return latencies


def main():
    suffix = str(int(time.time()))[-6:]
    password = "Load123!"
    users = [register_user(f"load{index}_{suffix}", password) for index in range(6)]
    owner = users[0]
    peers = users[1:]
    conversations = {
        peer["user"]["userId"]: create_direct_conversation(owner, peer)
        for peer in peers
    }

    def send_once(peer: dict, index: int) -> dict[str, float | bool]:
        started = time.perf_counter()
        response = api_request(
            "/message/send",
            method="POST",
            payload={
                "conversationId": conversations[peer["user"]["userId"]],
                "messageBody": f"burst-{index}-{time.time_ns()}",
                "clientMessageId": f"burst-{index}-{time.time_ns()}",
            },
            token=owner["token"],
        )
        return {
            "latency": (time.perf_counter() - started) * 1000,
            "ok": response["_status"] == 200,
        }

    def list_once() -> dict[str, float | bool]:
        started = time.perf_counter()
        response = api_request("/conversation/list", token=owner["token"])
        return {
            "latency": (time.perf_counter() - started) * 1000,
            "ok": response["_status"] == 200,
        }

    with ThreadPoolExecutor(max_workers=4) as executor:
        send_futures = [
            executor.submit(send_once, peers[index % len(peers)], index)
            for index in range(15)
        ]
        list_futures = [executor.submit(list_once) for _ in range(20)]
        send_results = [future.result() for future in send_futures]
        list_results = [future.result() for future in list_futures]
        send_latencies = [result["latency"] for result in send_results if result["ok"]]
        list_latencies = [result["latency"] for result in list_results if result["ok"]]

    async def async_part():
        sockets = [await connect_socket(user["token"]) for user in users]
        fanout_latencies = await measure_fanout(owner, conversations[peers[0]["user"]["userId"]], sockets[1], iterations=10)
        for socket in sockets:
            await socket.close()
        return fanout_latencies, len(sockets)

    fanout_latencies, online_connections = asyncio.run(async_part())

    results = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "assumptions": {
            "registeredUsers": len(users),
            "onlineConnectionsChecked": online_connections,
            "messageBurstRequests": len(send_results),
            "conversationListRequests": len(list_results),
        },
        "messageSendMs": {
            "avg": safe_avg(send_latencies),
            "p95": percentile(send_latencies, 0.95),
            "max": safe_max(send_latencies),
            "successRate": round(sum(1 for result in send_results if result["ok"]) / len(send_results), 3),
        },
        "conversationListMs": {
            "avg": safe_avg(list_latencies),
            "p95": percentile(list_latencies, 0.95),
            "max": safe_max(list_latencies),
            "successRate": round(sum(1 for result in list_results if result["ok"]) / len(list_results), 3),
        },
        "fanoutMs": {
            "avg": safe_avg(fanout_latencies),
            "p95": percentile(fanout_latencies, 0.95),
            "max": safe_max(fanout_latencies),
        },
    }
    output_path = OUTPUT_DIR / "load-test-results.json"
    output_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))
    print(f"\nSaved to {output_path}")


if __name__ == "__main__":
    main()
