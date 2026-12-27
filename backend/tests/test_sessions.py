import time
from uuid import uuid4

from sqlalchemy import select
from test_engine import account

from app.db.database import SessionLocal
from app.models.operations import Event, Login


def test_session_controls():
    admin, aid = account("admin")
    operator, uid = account("operator")
    viewer, _ = account("viewer")
    path = f"users/{uid}/sessions"
    assert operator.delete(path).status_code == 403
    assert viewer.delete(path).status_code == 403
    assert admin.delete(f"users/{aid}/sessions").status_code == 409
    assert admin.delete("users/-1/sessions").status_code == 404
    assert all("sessions" not in row for row in operator.get("users").json())
    with SessionLocal.begin() as db:
        for offset in (-60, 600):
            db.add(
                Login(
                    id=uuid4().hex,
                    nonce=uuid4().hex,
                    user_id=uid,
                    expires=int(time.time()) + offset,
                )
            )

    def member():
        return next(row for row in admin.get("users").json() if row["id"] == uid)

    before = member()
    assert before["sessions"] == 2
    assert admin.delete(path).json() == {"ended": 2}
    assert member() == dict(before, sessions=0)
    assert operator.get("me").status_code == 401
    assert operator.post("refresh").status_code == 401
    assert viewer.get("me").status_code == 200
    assert admin.delete(path).json() == {"ended": 0}
    with SessionLocal() as db:
        assert db.scalar(
            select(Event).where(
                Event.actor == aid, Event.action == f"user {uid} sessions ended=2"
            )
        )
