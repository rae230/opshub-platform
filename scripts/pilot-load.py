"""Bounded mixed workload for a disposable local team. No arbitrary target URLs."""

import math
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from threading import Barrier

import httpx
from teams import Workspace, database_image, new_team

USERS = 4
ROUNDS = 250


def run_user(client, index, barrier):
    samples = []
    ids = []

    def call(method, path, data=None):
        start = time.perf_counter()
        response = client.request(method, path, json=data)
        samples.append((method, (time.perf_counter() - start) * 1000))
        if response.status_code != (201 if method == "POST" else 200):
            raise RuntimeError(f"Unexpected {method} status {response.status_code}")
        return response.json()

    barrier.wait(timeout=15)
    for seq in range(ROUNDS):
        title = f"Pilot {index}-{seq}"
        ticket = call(
            "POST",
            "incidents",
            {"title": title, "description": "Synthetic", "priority": 1, "severity": 2},
        )
        uid = ticket["id"]
        ids.append(uid)
        path = f"incidents/{uid}"
        assert call("GET", path)["incident"]["title"] == title
        call("POST", path + "/comments", {"text": title})
        detail = call("GET", path)
        assert [event["action"] for event in detail["timeline"]] == [
            "created",
            "Comment: " + title,
        ]
        assert call("GET", "incidents/summary")["open"] >= seq + 1
    return samples, ids


def exercise(url, password):
    with ExitStack() as stack:
        clients = [
            stack.enter_context(
                httpx.Client(
                    base_url=url + "/api/v1/",
                    headers={"X-OpsHub": "1", "Sec-Fetch-Site": "same-origin"},
                    trust_env=False,
                    timeout=10,
                )
            )
            for _ in range(USERS)
        ]
        lead = clients[0]
        page = lead.get(url + "/")
        assert page.status_code == 200
        assert page.headers["referrer-policy"] == "no-referrer"
        assert page.headers["cross-origin-resource-policy"] == "same-origin"
        assert "camera=()" in page.headers["permissions-policy"]
        assert "form-action 'self'" in page.headers["content-security-policy"]
        for i, client in enumerate(clients):
            assert client.get("me").status_code == 401
            data = {
                "email": f"user{i}@example.org" if i else "lead@example.org",
                "password": secrets.token_hex(24) if i else password,
            }
            if i:
                uid = client.post(
                    "register", json={**data, "full_name": f"Pilot {i}"}
                ).json()["id"]
                assert (
                    lead.patch(
                        f"users/{uid}", json={"role": "operator", "is_active": True}
                    ).status_code
                    == 200
                )
            assert client.post("login", json=data).status_code == 200
            assert client.get("me").headers["cache-control"] == "no-store"
            if i:
                assert client.get("database").status_code == 403
        assert lead.get("services").json()["ready_replicas"] == 2
        assert lead.get("incidents").json() == []
        barrier = Barrier(USERS + 1)
        with ThreadPoolExecutor(max_workers=USERS) as pool:
            jobs = [pool.submit(run_user, c, i, barrier) for i, c in enumerate(clients)]
            start = time.perf_counter()
            barrier.wait(timeout=15)
            results = [job.result() for job in jobs]
            elapsed = time.perf_counter() - start
        samples = [sample for timings, _ in results for sample in timings]
        assert len({uid for _, ids in results for uid in ids}) == USERS * ROUNDS
        assert lead.get("incidents/summary").json() == {"open": USERS * ROUNDS}
        assert lead.get("services").json()["ready_replicas"] == 2
        for client in clients:
            assert client.post("logout").status_code == 200
            assert client.get("me").status_code == 401
        print(
            f"{len(samples)} requests in {elapsed:.2f}s, {len(samples) / elapsed:.1f} requests/s"
        )
        for method in ("GET", "POST"):
            times = sorted(t for m, t in samples if m == method)
            print(
                method,
                len(times),
                " ".join(
                    f"p{p}={times[math.ceil(len(times) * p / 100) - 1]:.1f}ms"
                    for p in (50, 95, 99)
                ),
            )
        print(f"{USERS * ROUNDS} distinct incidents and timelines verified")


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    database_image()
    team = new_team("pilot" + secrets.token_hex(4), 215, "example/pilot", "example.org")
    workspace = Workspace(team, [team], test=True, redundant=True)
    password = secrets.token_hex(24)
    try:
        workspace.initialize(password)
        workspace.compose("up", "--wait", "-d")
        exercise(workspace.url, password)
    finally:
        workspace.compose("down")


if __name__ == "__main__":
    main()
