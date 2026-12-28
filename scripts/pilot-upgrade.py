"""Rehearse application replacement on a fresh, shared-schema test database."""

import argparse
import re
import secrets
import subprocess
from pathlib import Path

import httpx
import yaml
from teams import Workspace, database_image, new_team

BASE = "bb80e95a9f0ceb9a7a44568301f86e071f5c89ea"


def command(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


class PublishedWorkspace(Workspace):
    """Use registry images for every application step, including bootstrap."""

    def pull_pair(self, values, tag):
        images = yaml.safe_load(values)["images"]
        for service in ("api", "web"):
            ref = images[service]
            if not re.fullmatch(
                rf"ghcr.io/rae230/opshub-{service}@sha256:[0-9a-f]{{64}}", ref
            ):
                raise ValueError("Expected a pinned OpsHub image")
            command("docker", "pull", "-q", ref)
            command("docker", "tag", ref, f"{self.project}-{service}:{tag}")

    def build_services(self):
        self.pull_pair(Path("deploy/pilot/v4.yaml").read_text(), "latest")


def prepare_images(workspace):
    project = workspace.project
    if isinstance(workspace, PublishedWorkspace):
        baseline = command(
            "git", "show", BASE + ":deploy/chart/values.yaml", capture_output=True
        )
        workspace.pull_pair(baseline.stdout, "stable")
    for service, folder in (("api", "backend"), ("web", "frontend")):
        image = f"{project}-{service}"
        command("docker", "tag", image, image + ":candidate")
        if isinstance(workspace, PublishedWorkspace):
            continue
        archive = command("git", "archive", BASE + ":" + folder, capture_output=True)
        command(
            "docker", "build", "-q", "-t", image + ":stable", "-", input=archive.stdout
        )


def replace(workspace, version):
    workspace.compose("stop", "web", "api")
    for service in ("api", "web"):
        image = f"{workspace.project}-{service}"
        command("docker", "tag", image + ":" + version, image)
    workspace.compose(
        "up",
        "-d",
        "--no-build",
        "--force-recreate",
        "--no-deps",
        "--wait",
        "api",
        "web",
    )


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization")
    command("git", "diff", "--exit-code", "--quiet", BASE, "--", "backend/alembic")
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--published",
        action="store_true",
        help="Use pinned GHCR images for both versions",
    )
    args = parser.parse_args()
    database_image()
    team = new_team(
        "upgrade" + secrets.token_hex(4), 216, "example/pilot", "example.org"
    )
    factory = PublishedWorkspace if args.published else Workspace
    workspace = factory(team, [team], test=True)
    password = secrets.token_hex(24)
    try:
        workspace.initialize(password)
        prepare_images(workspace)
        events = ["created"]
        path = None
        for step, version in enumerate(
            ("candidate", "stable", "candidate", "stable", "candidate")
        ):
            replace(workspace, version)
            with httpx.Client(
                base_url=workspace.url + "/api/v1/",
                headers={"X-OpsHub": "1", "Sec-Fetch-Site": "same-origin"},
                trust_env=False,
            ) as client:
                page = client.get(workspace.url + "/")
                assert page.status_code == 200
                assert (
                    "form-action 'self'"
                    in page.headers.get("content-security-policy", "")
                ) == (version == "candidate")
                assert (
                    client.post(
                        "login",
                        json={"email": "lead@example.org", "password": password},
                    ).status_code
                    == 200
                )
                if step == 0:
                    summary = client.get("incidents/summary")
                    assert summary.status_code == 200 and summary.json() == {}
                elif step == 1:
                    ticket = client.post(
                        "incidents",
                        json={
                            "title": "Upgrade rehearsal",
                            "description": "Synthetic",
                            "priority": 1,
                            "severity": 2,
                        },
                    )
                    assert ticket.status_code == 201
                    path = "incidents/" + str(ticket.json()["id"])
                else:
                    message = f"{version} step {step}"
                    assert (
                        client.post(
                            path + "/comments", json={"text": message}
                        ).status_code
                        == 201
                    )
                    events.append("Comment: " + message)
                if path:
                    detail = client.get(path).json()
                    assert detail["incident"]["title"] == "Upgrade rehearsal"
                    assert [e["action"] for e in detail["timeline"]] == events
                assert client.post("logout").is_success
            print(f"Verified stage {step} {version}", flush=True)
    finally:
        workspace.compose("down")


if __name__ == "__main__":
    main()
