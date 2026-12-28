"""Explicit two-phase drill run by scripts/restore-test.sh only."""

import os

from fastapi.testclient import TestClient
from sqlalchemy import text
from test_engine import request

from app.core.security import hash_password
from app.db.database import SessionLocal, engine
from app.main import app
from app.models import User

TICKET = {
    "title": "Restore drill",
    "description": "Synthetic",
    "severity": 1,
    "priority": 2,
    "assignee": 1,
}


def login(role):
    client = TestClient(
        app, base_url="http://testserver/api/v1/", headers={"x-opshub": "1"}
    )
    result = client.post(
        "login",
        json={"email": f"{role}@example.org", "password": os.environ["DRILL_PASSWORD"]},
    )
    assert result.status_code == 200 and result.json()["role"] == role
    return client


def test_seed():
    assert (engine.url.host, engine.url.database, engine.url.username) == (
        "127.0.0.1",
        "opshub_test",
        "runner",
    )
    with SessionLocal.begin() as db:
        for role in ("operator", "viewer"):
            db.add(
                User(
                    full_name=role,
                    email=f"{role}@example.org",
                    role=role,
                    is_active=True,
                    hashed_password=hash_password(os.environ["DRILL_PASSWORD"]),
                )
            )
    client = login("operator")
    assert client.post("incidents", json=TICKET).status_code == 201
    assert (
        client.post("incidents/1/comments", json={"text": "Before outage"}).status_code
        == 201
    )
    assert client.post("operations/helm", json=request()).status_code == 200
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM logins")) == 1


def test_recovered():
    assert (engine.url.host, engine.url.database, engine.url.username) == (
        "127.0.0.1",
        "opshub_test",
        "opshub_runtime",
    )
    with engine.connect() as conn:
        assert conn.scalar(text("SELECT count(*) FROM logins")) == 0
        assert not conn.scalar(
            text("SELECT has_table_privilege(current_user, 'events','DELETE')")
        )
    viewer = login("viewer")
    assert viewer.post("incidents", json=TICKET).status_code == 403
    assert viewer.get("operations").status_code == 403
    operator = login("operator")
    assert operator.get("http://testserver/ready").status_code == 200
    detail = operator.get("incidents/1").json()
    assert all(detail["incident"][k] == v for k, v in TICKET.items())
    assert [entry["action"] for entry in detail["timeline"]] == [
        "created",
        "Comment: Before outage",
    ]
    assert operator.get("operations").json()[0]["state"] == "pending"
    assert operator.post("incidents", json=TICKET).json()["id"] == 2
