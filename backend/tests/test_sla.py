from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app import sla
from app.db.database import SessionLocal, engine
from app.main import app
from app.models import User
from app.models.operations import Event, Incident


def test_analytics_requires_session():
    assert TestClient(app).get("/api/v1/incidents/analytics").status_code == 401


def test_deadlines():
    assert (
        engine.url.database == "opshub_test"
        and engine.url.username == "runner"
        and engine.url.host == "127.0.0.1"
    )
    with SessionLocal() as db:
        now = db.scalar(select(func.now()))
        actor = User(
            email="sla@example.org",
            full_name="Fixture",
            hashed_password="disabled",
            is_active=False,
        )
        db.add(actor)
        db.flush()
        target = timedelta(hours=sla.targets[1])
        before = sla.report(db)
        for ratio, status, expected in [
            (0.2, "open", "on_track"),
            (0.8, "investigating", "at_risk"),
            (1.1, "open", "overdue"),
            (1, "resolved", "met"),
            (2, "archived", "missed"),
        ]:
            item = Incident(
                title="SLA",
                description="",
                severity=1,
                priority=1,
                status=status,
                created_at=now - target * ratio,
            )
            db.add(item)
            db.flush()
            if status in ("resolved", "archived"):
                db.add(
                    Event(
                        actor=actor.id,
                        incident_id=item.id,
                        action=sla.transition,
                        created_at=now,
                    )
                )
                db.add(
                    Event(
                        actor=actor.id,
                        incident_id=item.id,
                        action="Comment: text, " + sla.transition,
                        created_at=now + target,
                    )
                )
                db.flush()
            assert (
                db.execute(sla.records.where(Incident.id == item.id)).one().sla
                == expected
            )
        after = sla.report(db)
        assert after["completed"] == before["completed"] + 2
        assert after["counts"]["missed"] == before["counts"].get("missed", 0) + 1
        assert after["counts"]["met"] == before["counts"].get("met", 0) + 1
        for state in ("at_risk", "overdue", "met", "missed"):
            assert (
                after["by_severity"][1][state]
                == before["by_severity"][1].get(state, 0) + 1
            )
        assert (
            after["by_severity"][1]["unassigned"]
            == before["by_severity"][1]["unassigned"] + 3
        )
        assert after["by_severity"][2] == before["by_severity"][2]
        db.add(
            Incident(
                title="Assigned",
                description="",
                severity=2,
                priority=2,
                status="open",
                created_at=now,
                assignee=actor.id,
            )
        )
        db.flush()
        mixed = sla.report(db)
        assert mixed["counts"]["on_track"] == after["counts"]["on_track"] + 1
        assert (
            mixed["by_severity"][2]["unassigned"]
            == before["by_severity"][2]["unassigned"]
        )
        assert mixed["by_severity"][1] == after["by_severity"][1]
