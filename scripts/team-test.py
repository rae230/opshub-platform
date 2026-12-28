import os
import secrets
import subprocess
from contextlib import ExitStack

import httpx
from teams import ROOT, Workspace, database_image, new_team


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
