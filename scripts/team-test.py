import os
import secrets
import subprocess
import time
from contextlib import ExitStack
from uuid import uuid4

import httpx
from teams import ROOT, Workspace, database_image, new_team, recovery_credentials


def main():
    database_image()
    suffix = secrets.token_hex(4)
    teams = [
        new_team(label + suffix, index, "example-org/" + label, "example.org")
        for label, index in [("red", 212), ("blue", 213)]
    ]
    red, blue = [Workspace(t, teams, test=True) for t in teams]
    passwords = [secrets.token_hex(24) for _ in teams]
    with ExitStack() as stack:
        for workspace, password in zip((red, blue), passwords, strict=True):
            stack.callback(workspace.compose, "down")
            workspace.initialize(password)
            workspace.env.update(recovery_credentials())
            workspace.enable_recovery()
            workspace.compose("up", "--wait", "-d")

        def client(workspace):
            return stack.enter_context(
                httpx.Client(
                    base_url=workspace.url + "/api/v1/",
                    headers={"X-OpsHub": "1"},
                    trust_env=False,
                )
            )

        a, b = client(red), client(blue)

        def login(c, password):
            return c.post(
                "login", json={"email": "lead@example.org", "password": password}
            ).status_code

        assert login(a, passwords[0]) == 200
        assert login(b, passwords[0]) == 401
        assert login(b, passwords[1]) == 200
        for c, label in ((a, "red"), (b, "blue")):
            result = c.post(
                "incidents",
                json={
                    "title": label,
                    "description": "pilot",
                    "priority": 1,
                    "severity": 1,
                },
            )
            assert result.status_code == 201 and result.json()["id"] == 1
        for c, label in ((a, "red"), (b, "blue")):
            assert [row["title"] for row in c.get("incidents").json()] == [label]
            assert c.get("incidents/1").json()["incident"]["title"] == label
        operator = client(red)
        credentials = {
            "email": "operator@example.org",
            "password": secrets.token_hex(24),
        }
        uid = operator.post(
            "register", json={**credentials, "full_name": "Operator"}
        ).json()["id"]
        assert (
            a.patch(
                f"users/{uid}", json={"is_active": True, "role": "operator"}
            ).status_code
            == 200
        )
        assert operator.post("login", json=credentials).status_code == 200
        path = "operations/recovery"
        archive = None
        for action in ("backup", "restore"):
            preview = operator.get(
                path + "/preview", params={"archive": archive} if archive else {}
            ).json()
            assert preview["action"] == action
            key = str(uuid4())
            assert (
                operator.post(
                    path,
                    json={
                        "archive": archive,
                        "confirmed": True,
                        "key": key,
                        "fingerprint": preview["fingerprint"],
                    },
                ).status_code
                == 200
            )
            assert (
                a.post(
                    f"operations/{key}/decision",
                    json={"action": "approve", "confirmed": True},
                ).status_code
                == 200
            )
            for _ in range(60):
                state = operator.get("operations").json()[0]["state"]
                if state not in ("queued", "running"):
                    break
                time.sleep(0.25)
            assert state == "succeeded"
            if not archive:
                archive = key
        assert a.get(path).json()["archives"][0]["restores"] == 1
        assert b.get(path).json()["archives"] == []
        assert b.get(path + "/preview", params={"archive": archive}).status_code == 424
        red.enable_recovery()  # A provisioning retry must retain existing archives.
        red.compose("pause", "archive")
        try:
            assert a.get(path, timeout=10).json()["reason"]
            assert a.get("incidents/1").json()["incident"]["title"] == "red"
            assert b.get(path).json()["reason"] is None
        finally:
            red.compose("unpause", "archive")
        assert a.get(path).json()["archives"][0]["id"] == archive
        print("Team recovery and archive outage checks passed", flush=True)
        foreign = client(blue)
        for cookie in a.cookies.jar:
            foreign.cookies.set(cookie.name, cookie.value)
        for route in (
            "me",
            "incidents",
            "users",
            "audit",
            "operations",
            "delivery/workspace/profile",
        ):
            assert foreign.get(route).status_code == 401, route
        assert foreign.post("refresh").status_code == 401
        assert foreign.delete("users/1/sessions").status_code == 401
        assert b.get("me").status_code == 200
        print(
            "Independent accounts, incident IDs and session boundaries passed",
            flush=True,
        )
        subprocess.run(
            ["npm", "test", "--", "--grep", "team workspace switch"],
            cwd=ROOT / "frontend",
            check=True,
            env={
                **os.environ,
                "LD_LIBRARY_PATH": str(ROOT / ".tools/browser/usr/lib/x86_64-linux-gnu")
                + os.pathsep
                + os.environ.get("LD_LIBRARY_PATH", ""),
                "STACK_URL": red.url,
                "TEAM_TARGET": blue.url,
                "TEAM_PASSWORD": passwords[0],
            },
        )


if __name__ == "__main__":
    main()
