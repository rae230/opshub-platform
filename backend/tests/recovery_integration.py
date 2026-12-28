"""Explicit isolated harness with scripts/recovery-test.sh."""

from uuid import uuid4

from sqlalchemy import func, select
from test_engine import account, decide, work_once

from app import recovery
from app.db.database import SessionLocal
from app.models.operations import Incident, Operation


def test_restore():
    operator, _ = account("operator")
    admin, _ = account("admin")
    path = "operations/recovery"
    item = {
        "title": "Recovery fixture",
        "severity": 1,
        "priority": 2,
        "description": "private incident content",
    }
    incident = operator.post("incidents", json=item).json()["id"]
    preview = operator.get(path + "/preview").json()
    assert preview["incidents"] == 1
    request = {
        "confirmed": True,
        "key": str(uuid4()),
        "fingerprint": preview["fingerprint"],
    }
    assert operator.post(path, json=request).status_code == 200
    assert (
        operator.post(
            f"incidents/{incident}/comments", json={"text": "added"}
        ).status_code
        == 201
    )
    assert decide(admin, request).status_code == 200
    assert work_once()
    assert operator.get("operations").json()[0]["state"] == "failed"
    assert not recovery.recent()
    preview = operator.get(path + "/preview").json()
    request = {
        "confirmed": True,
        "key": str(uuid4()),
        "fingerprint": preview["fingerprint"],
    }
    assert operator.post(path, json=request).status_code == 200
    assert decide(admin, request).status_code == 200
    assert work_once()
    archive = request["key"]
    assert operator.post(path, json=request).json() == {"id": archive}
    assert len(recovery.recent()) == 1
    request = {
        "confirmed": True,
        "key": str(uuid4()),
        "fingerprint": preview["fingerprint"],
        "archive": archive,
    }
    assert operator.post(path, json=request).status_code == 200
    assert decide(admin, request).status_code == 200
    assert work_once()
    assert operator.get("operations").json()[0]["state"] == "succeeded"
    assert operator.get(path).json()["archives"][0]["restores"] == 1
    assert "private incident" not in operator.get("operations").text
    with SessionLocal.begin() as db:
        assert db.scalar(select(func.count()).select_from(Incident)) == 1
        recovery.execute(db, db.get(Operation, request["key"]))
    with recovery.archive_db() as conn:
        assert (
            conn.execute("SELECT count(*) FROM recovery.incidents").fetchone()[0] == 1
        )
        assert conn.execute("SELECT count(*) FROM recovery.events").fetchone()[0] == 2
        assert not conn.execute(
            "SELECT has_table_privilege(current_user,'recovery.archives','delete')"
        ).fetchone()[0]


def test_automatic_backup_policy():
    from datetime import UTC, datetime, timedelta

    from app.engine import run_schedule

    operator, _ = account("operator")
    admin, _ = account("admin")
    cmd = {
        "key": str(uuid4()),
        "confirmed": True,
        "hour": (datetime.now(UTC).hour + 2) % 24,
        "frequency": "daily",
    }
    cmd["first"] = (
        (datetime.now(UTC) + timedelta(hours=2))
        .replace(minute=0, second=0, microsecond=0)
        .isoformat()
    )
    path = "operations/schedule"
    assert (
        operator.post(
            path, json=cmd | {"first": datetime.now(UTC).isoformat()}
        ).status_code
        == 409
    )
    assert operator.post(path, json=cmd | {"hour": 24}).status_code == 422
    assert operator.post(path, json=cmd).status_code == 200
    assert decide(operator, cmd).status_code == 403
    assert decide(admin, cmd).status_code == 200
    assert operator.post(path, json=cmd | {"key": str(uuid4())}).status_code == 409
    job = operator.get("operations").json()[0]
    start = datetime.fromisoformat(job["payload"]["slots_utc"][0])
    before = len(recovery.recent())
    run_schedule(start - timedelta(seconds=1))
    assert len(recovery.recent()) == before
    run_schedule(start)
    run_schedule(start)
    assert len(recovery.recent()) == before + 1
    status = operator.get("operations/recovery").json()["schedule"]
    assert status["completed"] == 1 and status["next"] == job["payload"]["slots_utc"][1]
    assert decide(operator, cmd, "cancel").status_code == 200
    run_schedule(start + timedelta(days=1))
    assert len(recovery.recent()) == before + 1
    status = operator.get("operations/recovery").json()["schedule"]
    assert status["state"] == "cancelled" and status["next"] is None
