"""Synthetic outage rehearsal. Run only from scripts/postgres-failover.sh."""

import os
import re
import subprocess
import time

import psycopg
from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app


def docker(*args):
    # Fixed Docker operations, checked against the disposable container IDs below.
    return subprocess.check_output(["docker", *args], text=True).strip()  # noqa: S603


def main():
    if (
        not __debug__
        or settings.POSTGRES_DB != "opshub_test"
        or settings.POSTGRES_USER != "runner"
    ):
        raise SystemExit("Use the disposable harness")
    assert settings.POSTGRES_HOST == settings.POSTGRES_ALTERNATE_HOST == "127.0.0.1"
    source = os.environ["SOURCE_CONTAINER"]
    standby = os.environ["STANDBY_CONTAINER"]
    for container, port in (
        (source, settings.POSTGRES_PORT),
        (standby, settings.POSTGRES_ALTERNATE_PORT),
    ):
        assert re.fullmatch("[0-9a-f]{64}", container)
        assert docker("port", container, "5432/tcp") == f"127.0.0.1:{port}"
        check = docker(
            "inspect",
            "-f",
            '{{.HostConfig.AutoRemove}} {{index .HostConfig.Tmpfs "/var/lib/postgresql/data"}}',
            container,
        )
        assert check.startswith("true uid=70,gid=70,mode=0700")
    with psycopg.connect(
        dbname="opshub_test",
        user="runner",
        host="127.0.0.1",
        port=settings.POSTGRES_PORT,
        password=os.environ["POSTGRES_PASSWORD"],
        autocommit=True,
    ) as primary:
        # Wait until pg_basebackup has finished copying configuration files.
        for _ in range(80):
            if primary.execute(
                "SELECT count(*) FROM pg_stat_replication WHERE state='streaming' AND application_name='walreceiver'"
            ).fetchone() == (1,):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("Standby did not start streaming")
        primary.execute("ALTER SYSTEM SET synchronous_standby_names = '*'")
        primary.execute("ALTER SYSTEM SET synchronous_commit = 'remote_apply'")
        primary.execute("SELECT pg_reload_conf()")
        for _ in range(80):
            if primary.execute(
                "SELECT count(*) FROM pg_stat_replication WHERE state='streaming' AND sync_state='sync'"
            ).fetchone() == (1,):
                break
            time.sleep(0.5)
        else:
            raise RuntimeError("No synchronous standby")
    client = TestClient(
        app, base_url="http://testserver/api/v1/", headers={"x-opshub": "1"}
    )
    result = client.post(
        "login",
        json={"email": "lead@example.org", "password": os.environ["DRILL_PASSWORD"]},
    )
    assert result.status_code == 200
    assert client.get("database").json()["endpoint"] == "preferred"
    ticket = {
        "title": "Before outage",
        "priority": 1,
        "severity": 2,
        "description": "synthetic",
    }
    assert client.post("incidents", json=ticket).status_code == 201
    assert (
        client.post("incidents/1/comments", json={"text": "Replicated"}).status_code
        == 201
    )
    with psycopg.connect(
        dbname="opshub_test",
        user="opshub_runtime",
        host="127.0.0.1",
        port=settings.POSTGRES_ALTERNATE_PORT,
        password=os.environ["ROLE_SECRET"],
    ) as replica:
        assert replica.execute(
            "SELECT pg_is_in_recovery(),count(*) FROM incidents"
        ).fetchone() == (True, 1)
        assert replica.execute(
            "SELECT count(*) FROM events WHERE incident_id=1"
        ).fetchone() == (2,)
    print("Synchronous replication and standby readback passed", flush=True)
    start = time.monotonic()
    docker("kill", source)
    for _ in range(100):
        if not docker("ps", "-aq", "--filter", f"id={source}"):
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("Source removal unconfirmed. Refusing promotion.")
    assert client.get("http://testserver/live").status_code == 200
    assert client.get("http://testserver/ready").status_code == 503
    print("Old primary removed and standby-only readiness rejected", flush=True)
    docker("exec", standby, "pg_ctl", "promote", "-w", "-t", "30")
    assert client.get("http://testserver/ready").status_code == 200
    assert client.get("database").json()["endpoint"] == "alternate"
    assert (
        client.get("incidents/1").json()["timeline"][-1]["action"]
        == "Comment: Replicated"
    )
    result = client.post("incidents", json={**ticket, "title": "After promotion"})
    assert result.status_code == 201
    # Sequence reservations may leave gaps after physical promotion.
    new_id = result.json()["id"]
    assert new_id > 1
    assert (
        client.get(f"incidents/{new_id}").json()["incident"]["title"]
        == "After promotion"
    )
    assert len(client.get("incidents").json()) == 2
    print(f"Session, history and new write verified in {time.monotonic() - start:.2f}s")


if __name__ == "__main__":
    main()
