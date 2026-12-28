"""Exercise the two-replica team overlay with a throwaway PostgreSQL cluster."""

import os
import secrets
import subprocess
import time

import httpx
from teams import ROOT, Workspace, database_image, new_team


def wait_count(client, expected):
    start = time.monotonic()
    while time.monotonic() - start < 35:
        try:
            status = client.get("services", timeout=1)
            if (
                status.status_code == 200
                and status.json().get("ready_replicas") == expected
            ):
                print(
                    f"Ready API count {expected} after {time.monotonic() - start:.1f}s",
                    flush=True,
                )
                return
        except httpx.TransportError:
            pass
        time.sleep(0.3)
    raise RuntimeError("Router did not converge")


def main():
    if not __debug__:
        raise SystemExit("Run the drill without Python optimization")
    database_image()
    team = new_team(
        "drill" + secrets.token_hex(4), 214, "example/service", "example.org"
    )
    workspace = Workspace(team, [team], test=True, redundant=True)
    password = secrets.token_hex(24)
    try:
        workspace.initialize(password)
        workspace.compose("up", "--wait", "-d")
        with httpx.Client(
            base_url=workspace.url + "/api/v1/",
            headers={"X-OpsHub": "1"},
            trust_env=False,
        ) as client:
            assert (
                client.post(
                    "login", json={"email": "lead@example.org", "password": password}
                ).status_code
                == 200
            )
            wait_count(client, 2)
            api_ids = subprocess.check_output(
                [
                    "docker",
                    "ps",
                    "-q",
                    "--filter",
                    f"label=com.docker.compose.project={workspace.project}",
                    "--filter",
                    "label=com.docker.compose.service=api",
                ],
                env=workspace.env,
                text=True,
            ).splitlines()
            if len(api_ids) != 2 or not workspace.test:
                raise RuntimeError("Expected exactly two disposable API containers")
            for index, container in enumerate(api_ids, 1):
                subprocess.run(
                    ["docker", "pause", container],
                    env=workspace.env,
                    check=True,
                    stdout=subprocess.DEVNULL,
                )
                try:
                    wait_count(client, 1)
                    for _ in range(10):
                        assert client.get("me").status_code == 200
                    ticket = {
                        "title": f"During pause {index}",
                        "description": "synthetic",
                        "severity": 2,
                        "priority": 1,
                    }
                    assert client.post("incidents", json=ticket).status_code == 201
                    assert len(client.get("incidents").json()) == index
                    if index == 1:
                        subprocess.run(
                            ["npm", "test", "--", "--grep", "API replica outage"],
                            cwd=ROOT / "frontend",
                            check=True,
                            env={
                                **os.environ,
                                "STACK_URL": workspace.url,
                                "FAILOVER_TEST": "1",
                                "TEST_LOGIN": password,
                                "LD_LIBRARY_PATH": str(
                                    ROOT / ".tools/browser/usr/lib/x86_64-linux-gnu"
                                )
                                + os.pathsep
                                + os.environ.get("LD_LIBRARY_PATH", ""),
                            },
                        )
                finally:
                    subprocess.run(
                        ["docker", "unpause", container],
                        env=workspace.env,
                        check=True,
                        stdout=subprocess.DEVNULL,
                    )
                wait_count(client, 2)
            assert {row["title"] for row in client.get("incidents").json()} == {
                "During pause 1",
                "During pause 2",
            }
            print("Session, reads and two distinct writes verified after both outages")
    finally:
        workspace.compose("down")


if __name__ == "__main__":
    main()
