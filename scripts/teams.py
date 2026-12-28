"""Local team pilot, one Compose project and credential set per workspace."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = Path.home() / ".config" / "opshub" / "teams"


def new_team(name, address, repository, domain):
    if not re.fullmatch("[a-z][a-z0-9]{0,23}", name) or not 2 <= address <= 254:
        raise SystemExit(
            "Choose a lowercase team ID and a loopback index from 2 to 254"
        )
    return {
        "TEAM_ID": name,
        "PROJECT_SUFFIX": secrets.token_hex(5),
        "TEAM_IP": f"127.0.0.{address}",
        "DELIVERY_REPOSITORY": repository,
        "REGISTRATION_DOMAIN": domain,
        "POSTGRES_DB": f"opshub_{name}",
        "POSTGRES_USER": "owner",
        "POSTGRES_PASSWORD": secrets.token_hex(32),
        "RUNTIME_PASSWORD": secrets.token_hex(32),
        "JWT_SECRET": secrets.token_hex(48),
    }


def recovery_credentials():
    return {
        "ARCHIVE_OWNER": secrets.token_hex(32),
        "RECOVERY_PASSWORD": secrets.token_hex(32),
    }


def origin(team):
    return f"http://{team['TEAM_IP']}:8080"


def database_image():
    subprocess.run(
        ["docker", "build", "-q", "-t", "opshub-postgres:hardened", "database"],
        cwd=ROOT,
        check=True,
    )


class Workspace:
    def __init__(self, team, teams, *, test=False, redundant=False):
        self.team = team
        self.test = test
        self.redundant = (
            redundant if test else (STORE / f"{team['TEAM_ID']}.ha").is_file()
        )
        self.url = origin(team)
        self.name = team["TEAM_ID"]
        self.env = {
            k: os.environ[k]
            for k in (
                "HOME",
                "PATH",
                "DOCKER_HOST",
                "DOCKER_CONTEXT",
                "XDG_RUNTIME_DIR",
            )
            if k in os.environ
        }
        self.env.update(team)
        self.env["TEAM_DIRECTORY"] = json.dumps(
            {t["TEAM_ID"]: origin(t) for t in teams if t["TEAM_ID"] != self.name}
        )
        self.project = (
            ("opshubtest-" if test else "opshubteam-")
            + self.name
            + "-"
            + team["PROJECT_SUFFIX"]
        )

    def compose(self, *args, extra=None, stdin=None):
        cmd = ["docker", "compose", "--env-file", "/dev/null", "-p", self.project]
        files = ["docker-compose.yml", "stack.yaml", "team.yaml"]
        if self.test:
            files.append("team-test.yaml")
        if "RECOVERY_PASSWORD" in self.env:
            files.append("team-recovery.yaml")
            if self.test:
                files.append("team-recovery-test.yaml")
        if not self.test and (STORE / f"{self.name}.share").is_file():
            files.append("team-share.yaml")
        if self.redundant:
            files.append("team-ha.yaml")
        for path in files:
            cmd.extend(["-f", path])
        subprocess.run(
            [*cmd, *args],
            env={**self.env, **(extra or {})},
            cwd=ROOT / "backend",
            stdin=stdin,
            check=True,
        )

    def build_services(self):
        services = ["api", "web"]
        if self.redundant:
            services.append("router")
        self.compose("build", *services)

    def enable_recovery(self):
        self.build_services()
        self.compose("up", "-d", "--wait", "archive")
        with (ROOT / "database/recovery.sql").open() as schema:
            self.compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "-e",
                "ARCHIVE_OWNER",
                "api",
                "python",
                "-m",
                "app.team_archive",
                stdin=schema,
            )

    def initialize(self, password=None):
        self.build_services()
        self.compose("up", "-d", "--wait", "db")
        owner = [
            "run",
            "--rm",
            "--no-deps",
            "-T",
            "-e",
            "POSTGRES_USER",
            "-e",
            "POSTGRES_PASSWORD",
        ]
        self.compose(*owner, "api", "alembic", "upgrade", "head")
        self.compose(
            *owner,
            "-e",
            "ROLE_SECRET",
            "api",
            "python",
            "-c",
            "from app.runtime_role import provision_team; provision_team()",
            extra={"ROLE_SECRET": self.team["RUNTIME_PASSWORD"]},
        )
        if self.test and password:
            self.compose(
                "run",
                "--rm",
                "--no-deps",
                "-T",
                "-e",
                "TEST_LOGIN",
                "api",
                "python",
                "-c",
                "import os; from unittest.mock import patch; from app.bootstrap import bootstrap; "
                "patch('builtins.input',side_effect=['Lead','lead@example.org']).start(); "
                "patch('app.bootstrap.getpass',return_value=os.environ['TEST_LOGIN']).start(); bootstrap()",
                extra={"TEST_LOGIN": password},
            )
        else:
            self.compose(
                "run", "--rm", "--no-deps", "api", "python", "-m", "app.bootstrap"
            )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    add = sub.add_parser("add")
    add.add_argument("name")
    add.add_argument("address", type=int)
    add.add_argument("repository")
    add.add_argument("domain")
    for action in ("init", "start", "stop", "recovery"):
        sub.add_parser(action).add_argument("name")
    args = parser.parse_args()
    os.umask(0o077)
    STORE.mkdir(parents=True, exist_ok=True)
    teams = [json.loads(path.read_text()) for path in sorted(STORE.glob("*.json"))]
    if args.action == "add":
        team = new_team(args.name, args.address, args.repository, args.domain)
        if any(t["TEAM_IP"] == team["TEAM_IP"] for t in teams):
            parser.error("Each team needs a unique loopback address")
        with tempfile.TemporaryDirectory() as scratch:
            validate = subprocess.run(
                [sys.executable, "-c", "from app.core.config import settings"],
                cwd=scratch,
                env={
                    **team,
                    "PYTHONPATH": str(ROOT / "backend"),
                    "COMPANY_MODE": "true",
                    "COOKIE_SECURE": "false",
                },
                stderr=subprocess.DEVNULL,
                check=False,
            )
        if validate.returncode:
            parser.error("Check repository, domain and the backend Python environment")
        with (STORE / f"{args.name}.json").open("x") as out:
            json.dump(team, out)
        return
    for team in teams:
        if team["TEAM_ID"] == args.name:
            credentials = STORE / (team["TEAM_ID"] + ".recovery")
            if args.action == "recovery" and not credentials.exists():
                with credentials.open("x") as out:
                    json.dump(recovery_credentials(), out)
            if credentials.exists():
                team.update(json.loads(credentials.read_text()))
            workspace = Workspace(team, teams)
            if args.action == "recovery":
                workspace.enable_recovery()
            if args.action == "stop":
                workspace.compose("stop")
                return
            if args.action == "init":
                database_image()
                workspace.initialize()
            if args.action == "start" and (
                workspace.redundant or (STORE / f"{workspace.name}.share").is_file()
            ):
                workspace.build_services()
            workspace.compose("up", "--wait", "-d")
            print(workspace.url)
            return
    parser.error("Unknown workspace")


if __name__ == "__main__":
    main()
