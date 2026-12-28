"""Session, RBAC and transaction checks on disposable PostgreSQL only."""

import secrets
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import inspect, select, text

from app.db.database import SessionLocal, engine
from app.main import app
from app.models import User
from app.models.operations import Event, Login


@pytest.fixture(autouse=True)
def isolated():
    assert (engine.url.host, engine.url.database, engine.url.username) == (
        "127.0.0.1",
        "opshub_test",
        "runner",
    )


def client():
    return TestClient(
        app, base_url="https://testserver/api/v1/", headers={"x-opshub": "1"}
    )


def member(role="viewer"):
    c = client()
    data = {
        "email": secrets.token_hex(8) + "@example.org",
        "password": secrets.token_hex(),
    }
    uid = c.post("register", json=dict(data, full_name="Reviewer")).json()["id"]
    with SessionLocal.begin() as db:
        u = db.get(User, uid)
        u.is_active = True
        u.role = role
    assert c.post("login", json=data).status_code == 200
    return c, uid


def test_access_only_logout_revokes_server_session():
    c, _ = member()
    other = client()
    other.cookies.update(c.cookies)
    c.cookies.delete("refresh")
    assert c.post("logout").status_code == 200
    assert other.get("me").status_code == 401
    assert other.post("refresh").status_code == 401


def test_token_types_are_not_interchangeable():
    c, _ = member()
    other = client()
    other.cookies.set("access", c.cookies["refresh"])
    other.cookies.set("refresh", c.cookies["access"])
    assert other.get("me").status_code == 401
    assert other.post("refresh").status_code == 401
    assert c.get("me").status_code == 200


def test_database_expiry_overrides_valid_cookies():
    c, uid = member()
    with SessionLocal.begin() as db:
        db.scalar(select(Login).where(Login.user_id == uid)).expires = (
            int(time.time()) - 1
        )
    assert c.get("me").status_code == 401
    assert c.post("refresh").status_code == 401


def test_admin_policy_boundaries():
    c, uid = member("admin")
    policy = {"role": "operator", "is_active": True}
    assert c.patch(f"users/{uid}", json=policy).status_code == 409
    assert (
        c.patch(f"users/{uid}", json=dict(policy, is_active="yes")).status_code == 422
    )
    assert c.get("me").json()["role"] == "admin"


def test_rejected_transition_does_not_write_history():
    c, uid = member("operator")
    ticket = {"title": "Fault", "description": "Test", "severity": 1, "priority": 1}
    for assignee in (True, -1, 2147483647):
        assert (
            c.post("incidents", json=dict(ticket, assignee=assignee)).status_code == 422
        )
    iid = c.post("incidents", json=ticket).json()["id"]
    assert (
        c.put(f"incidents/{iid}", json=dict(ticket, status="resolved")).status_code
        == 409
    )
    with SessionLocal() as db:
        assert list(
            db.scalars(select(Event.action).where(Event.incident_id == iid))
        ) == ["created"]
    assert (
        c.patch(f"users/{uid}", json={"role": "admin", "is_active": True}).status_code
        == 403
    )


def test_migration_head_and_foreign_keys():
    with engine.connect() as conn:
        assert (
            conn.scalar(text("SELECT version_num FROM alembic_version"))
            == "91ac4ea13d02"
        )
    schema = inspect(engine)
    assert {fk["referred_table"] for fk in schema.get_foreign_keys("operations")} == {
        "users"
    }
    assert {fk["referred_table"] for fk in schema.get_foreign_keys("artifacts")} == {
        "operations"
    }
    assert {fk["referred_table"] for fk in schema.get_foreign_keys("events")} == {
        "users",
        "incidents",
    }
    assert any(
        c["column_names"] == ["email"] for c in schema.get_unique_constraints("users")
    )


def test_browser_write_origin():
    c, _ = member("operator")
    for site in ("cross-site", "same-site", "none"):
        blocked = c.post("logout", headers={"sec-fetch-site": site})
        assert blocked.status_code == 403
        assert blocked.headers["cache-control"] == "no-store"
        assert c.get("me").status_code == 200
    assert (
        c.post("logout", headers={"sec-fetch-site": "same-origin"}).status_code == 200
    )
    assert c.get("me").status_code == 401
