"""Start a private, loopback-only OpsHub workspace using Docker Compose."""

import argparse
import json
import os
import re
import secrets
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORE = Path.home() / ".config" / "opshub" / "local"


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action", nargs="?", choices=["start", "stop", "status"], default="start"
    )
    parser.add_argument(
        "--instance", default="local", help="Separate workspace ID, e.g. support"
    )
    parser.add_argument("--name", help="Display name in the toolbar")
    parser.add_argument("--port", type=int, help="Loopback port (default 8080)")
    parser.add_argument(
        "--repository", help="Public GitHub owner/project or 'off' (default)"
    )
    parser.add_argument(
        "--registration",
        choices=["open", "closed"],
        help="Allow account requests (default closed)",
    )
    parser.add_argument(
        "--sla",
        type=int,
        nargs=4,
        metavar="HOURS",
        help="Four resolution targets, highest urgency first",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Rebuild the application after changing source",
    )
    args = parser.parse_args()
    if not re.fullmatch("[a-z][a-z0-9]{0,23}", args.instance):
        parser.error(
            "Use a lowercase instance ID starting with a letter, up to 24 letters or digits."
        )
    if args.port is not None and not 1024 <= args.port <= 65535:
        parser.error("Choose a port from 1024 to 65535.")
    if args.name is not None and (
        not args.name.strip() or not re.fullmatch(r"[^\x00-\x1f\x7f]{1,48}", args.name)
    ):
        parser.error("Choose a display name of 1 to 48 printable characters.")
    if args.sla and not all(1 <= n <= 8760 for n in args.sla):
        parser.error("Specify four targets between 1 and 8760 hours.")
    if args.repository is not None:
        args.repository = args.repository.lower()
        if args.repository != "off" and (
            not re.fullmatch(
                r"[a-z0-9][a-z0-9-]{0,38}/[a-z0-9_-][a-z0-9_.-]{0,99}", args.repository
            )
            or args.repository == "rae230/opshub-platform"
        ):
            parser.error(
                "Specify your own GitHub owner/project or off. The reference lab repository is reserved."
            )
    if args.action != "start" and any(
        [
            args.port,
            args.name,
            args.repository,
            args.registration,
            args.sla,
            args.rebuild,
        ]
    ):
        parser.error("Use start to change workspace preferences.")
    return args


def save(path, data):
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as out:
        json.dump(data, out)
    os.replace(out.name, path)


def main():
    args = arguments()
    subprocess.run(
        ["docker", "compose", "version"], check=True, stdout=subprocess.DEVNULL
    )
    endpoint = subprocess.run(
        ["docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    if not endpoint.startswith(("unix://", "npipe://")):
        raise SystemExit("Switch to a local Docker context before starting OpsHub.")
    STORE.mkdir(parents=True, mode=0o700, exist_ok=True)
    path = STORE / (args.instance + ".json")
    if not path.exists():
        if args.action != "start":
            raise SystemExit("Workspace not found. Run start first.")
        initial = {
            "suffix": secrets.token_hex(6),
            "owner": secrets.token_hex(32),
            "runtime": secrets.token_hex(32),
            "jwt": secrets.token_hex(48),
            "port": 8080,
            "name": "OpsHub",
            "registration": "closed",
            "repository": "off",
            "sla": [1, 4, 24, 72],
        }
        with open(
            path, "x", opener=lambda name, flags: os.open(name, flags, 0o600)
        ) as out:
            json.dump(initial, out)
    if path.is_symlink() or (
        os.name == "posix"
        and (path.stat().st_mode & 0o077 or path.stat().st_uid != os.getuid())
    ):
        raise SystemExit(
            "Workspace file must be private. Check file ownership and permissions."
        )
    state = json.loads(path.read_text())
    if not re.fullmatch("[0-9a-f]{12}", state["suffix"]):
        raise SystemExit(
            "Invalid workspace identity. Restore the original private workspace file."
        )
    for key in ("name", "port", "repository", "registration", "sla"):
        if getattr(args, key) is not None:
            state[key] = getattr(args, key)
    project = f"opshublocal-{args.instance}-{state['suffix']}"
    env = {
        k: v
        for k, v in os.environ.items()
        if k
        in (
            "PATH",
            "HOME",
            "DOCKER_CONFIG",
            "DOCKER_CONTEXT",
            "XDG_RUNTIME_DIR",
            "USERPROFILE",
            "SYSTEMROOT",
            "APPDATA",
            "LOCALAPPDATA",
            "TEMP",
            "TMP",
        )
    }
    env.update(
        POSTGRES_DB="opshub_" + args.instance,
        POSTGRES_USER="owner",
        POSTGRES_PASSWORD=state["owner"],
        RUNTIME_PASSWORD=state["runtime"],
        JWT_SECRET=state["jwt"],
        TEAM_ID=args.instance,
        COMPANY_NAME=state["name"],
        WEB_PORT=str(state["port"]),
        REGISTRATION_OPEN=str(state["registration"] == "open").lower(),
        DELIVERY_ENABLED=str(state["repository"] != "off").lower(),
        DELIVERY_REPOSITORY=state["repository"]
        if state["repository"] != "off"
        else "local/disabled",
        SLA_HOURS=json.dumps(state["sla"]),
    )

    def compose(*command):
        subprocess.run(
            [
                "docker",
                "compose",
                "--env-file",
                os.devnull,
                "-p",
                project,
                "-f",
                "stack.yaml",
                "-f",
                "local.yaml",
                *command,
            ],
            cwd=ROOT / "backend",
            env=env,
            check=True,
        )

    if args.action == "stop":
        compose("stop")
        return
    if args.action == "status":
        compose("ps")
        return
    compose("config", "--quiet")
    if state.get("installed"):
        # Never create a replacement empty database after a Docker context change.
        result = subprocess.run(
            ["docker", "volume", "inspect", project + "_data", "--format", "{{.Name}}"],
            check=False,
            env=env,
            capture_output=True,
            text=True,
        )
        if result.returncode or result.stdout.strip() != project + "_data":
            raise SystemExit(
                "Existing database volume not found. Check the Docker context and recover your volume before starting."
            )

    if not state.get("installed") or args.rebuild:
        print("Building OpsHub. The first build downloads dependencies.", flush=True)
        compose("build")
        compose("up", "-d", "--wait", "db")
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
        compose(*owner, "api", "alembic", "upgrade", "head")
        env["ROLE_SECRET"] = state["runtime"]
        compose(
            *owner,
            "-e",
            "ROLE_SECRET",
            "api",
            "python",
            "-c",
            "from app.runtime_role import provision_team; provision_team()",
        )
        del env["ROLE_SECRET"]
        compose("run", "--rm", "--no-deps", "api", "python", "-m", "app.local_admin")
    compose("up", "-d", "--wait", "--no-build")
    state["installed"] = True
    save(path, state)
    print(
        f"Open http://127.0.0.1:{state['port']} and sign in with your administrator account."
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("Cancelled. Rerun with the same instance to resume.")
    except FileNotFoundError as error:
        sys.exit(
            f"Required file or program unavailable: {error.filename}. Check Docker Compose and run from a complete OpsHub checkout."
        )
    except subprocess.CalledProcessError:
        sys.exit(
            "Setup did not complete. Check Docker, Compose support for !override and port availability. Retry with the same instance."
        )
    except (ValueError, KeyError):
        sys.exit(
            "Invalid workspace file. Restore the original private file before retrying."
        )
