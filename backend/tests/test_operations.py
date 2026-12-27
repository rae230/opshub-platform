import secrets

from fastapi.testclient import TestClient

from app.core.security import hash_password, verify_password
from app.db.database import SessionLocal, engine
from app.main import app
from app.models import User


def test_hash():
    p = secrets.token_hex()
    h = hash_password(p)
    assert verify_password(p, h) and not verify_password(p + "x", h)


def test_workflow():
    assert (
        engine.url.database == "opshub_test"
        and engine.url.username == "runner"
        and engine.url.host == "127.0.0.1"
    )
    c = TestClient(app, base_url="https://testserver/api/v1/")
    creds = {
        "email": secrets.token_hex(6) + "@example.org",
        "password": secrets.token_hex(),
    }
    signup = dict(**creds, full_name="Example")
    assert c.get("incidents").status_code == 401
    assert c.get("services").status_code == 401
    assert c.get("lab/development/logs").status_code == 401
    assert c.post("register", json=signup).status_code == 403
    c.headers["x-opshub"] = "1"
    assert c.post("register", json=dict(**signup, role="admin")).status_code == 422
    user = c.post("register", json=signup).json()
    assert user["role"] == "viewer" and "hashed_password" not in user
    assert c.post("register", json=signup).status_code == 409
    assert c.post("login", json=creds).status_code == 401
    with SessionLocal.begin() as db:
        db.get(User, user["id"]).is_active = True
    assert (
        c.post("login", json=dict(creds, password=secrets.token_hex())).status_code
        == 401
    )
    assert c.post("login", json=creds).status_code == 200
    overlay = {
        "environment": "staging",
        "minimum": 2,
        "maximum": 3,
        "targets": [1, 4, 24, 72],
    }
    assert c.post("previews/helm", json=overlay).status_code == 403
    snapshot = c.get("services").json()
    assert c.get("lab/development/logs").status_code == 403
    assert c.get("database").status_code == 403
    assert set(snapshot) == {"postgres_major", "requests", "server_errors", "mean_ms"}
    assert snapshot["postgres_major"] >= 17
    assert snapshot["requests"] > 0 and snapshot["mean_ms"] >= 0
    t = {
        "title": "Disk pressure",
        "description": "node",
        "severity": 1,
        "priority": 2,
        "assignee": user["id"],
    }
    assert c.post("incidents", json=t).status_code == 403
    assert c.get("audit").status_code == 403
    assert c.post("incidents/1/comments", json={"text": "test"}).status_code == 403
    old = c.cookies["refresh"]
    assert c.post("refresh").status_code == 200
    assert c.cookies["refresh"] != old
    replay = TestClient(app, headers={"x-opshub": "1"}, cookies={"refresh": old})
    assert replay.post("/api/v1/refresh").status_code == 401
    assert c.get("me").status_code == 401
    with SessionLocal.begin() as db:
        db.get(User, user["id"]).role = "operator"
    assert c.post("login", json=creds).status_code == 200
    assert c.get("audit").status_code == 403
    assert c.post("previews/helm", json=overlay).json() == {
        "environment": "staging",
        "autoscaling": {"minimum": 2, "maximum": 3},
        "slaHours": [1, 4, 24, 72],
    }
    for change in (
        {"maximum": 1},
        {"minimum": 0},
        {"maximum": 4},
        {"targets": [5, 4, 24, 72]},
        {"environment": "prod"},
        {"images": {}},
    ):
        assert c.post("previews/helm", json=overlay | change).status_code == 422
    cloud = {
        "environment": "development",
        "region": "eu-west-2",
        "kubernetes_version": "1.33",
    }
    assert c.post("previews/terraform", json=cloud).status_code == 403
    assert c.post("incidents", json=dict(t, severity=9)).status_code == 422
    i = c.post("incidents", json=t).json()["id"]
    path = f"incidents/{i}"
    assert c.get("incidents/summary").json()["open"] >= 1
    assert c.get("incidents?service_level=on_track").json()[0]["id"] == i
    assert c.get("incidents/analytics").json()["counts"]["on_track"] >= 1
    assert c.get("incidents?assignment=mine&severity=1").json()[0]["id"] == i
    assert all(x["id"] != i for x in c.get("incidents?assignment=unassigned").json())
    assert c.post(path + "/comments", json={"text": "  "}).status_code == 422
    note = c.post(path + "/comments", json={"text": "Checking storage"})
    assert note.status_code == 201 and note.json()["actor"] == user["id"]
    assert c.put(path, json=dict(t, status="archived")).status_code == 409
    for state in ["investigating", "resolved", "archived"]:
        assert c.put(path, json=dict(t, status=state)).status_code == 200
    assert c.post(path + "/comments", json={"text": "late"}).status_code == 409
    timeline = c.get(path).json()["timeline"]
    assert len(timeline) == 5 and timeline[1]["action"] == "Comment: Checking storage"
    assert c.get("incidents?q=disk&status=archived").json()[0]["id"] == i
    assert c.post("logout").status_code == 200
    assert c.get("me").status_code == 401


def test_admin():
    assert (
        engine.url.database == "opshub_test"
        and engine.url.username == "runner"
        and engine.url.host == "127.0.0.1"
    )
    admin, viewer = [
        TestClient(
            app, base_url="https://testserver/api/v1/", headers={"x-opshub": "1"}
        )
        for _ in range(2)
    ]
    for client in [admin, viewer]:
        creds = {
            "email": secrets.token_hex(6) + "@example.org",
            "password": secrets.token_hex(),
        }
        uid = client.post("register", json=dict(**creds, full_name="Member")).json()[
            "id"
        ]
        with SessionLocal.begin() as db:
            db.get(User, uid).is_active = True
        if client is admin:
            with SessionLocal.begin() as db:
                db.get(User, uid).role = "admin"
        assert client.post("login", json=creds).status_code == 200
    path = f"users/{uid}"
    policy = {"role": "operator", "is_active": False}
    assert viewer.patch(path, json=policy).status_code == 403
    assert admin.patch(path, json=policy).status_code == 200
    assert viewer.get("me").status_code == 401
    assert viewer.post("login", json=creds).status_code == 401
    assert admin.get("audit").json()[0]["actor"] != uid
    assert admin.get("users").status_code == 200
    cloud = {
        "environment": "development",
        "region": "eu-west-2",
        "kubernetes_version": "1.33",
    }
    assert admin.post("previews/terraform", json=cloud).json() == cloud | {
        "environment": "dev"
    }
    assert (
        admin.post("previews/terraform", json=cloud | {"apply": True}).status_code
        == 422
    )
    stats = admin.get("database").json()
    assert stats["bytes"] > 0 and stats["connections"] >= 1
    assert stats["recovering"] is False
    assert "opshub_http_seconds" in admin.get("https://testserver/metrics").text


def test_auth_backpressure():
    assert engine.url.database == "opshub_test" and engine.url.username == "runner"
    from app.core.security import hashing_slot

    with hashing_slot(), hashing_slot():
        response = TestClient(app).post(
            "/api/v1/register",
            headers={"x-opshub": "1"},
            json={
                "email": "busy@example.org",
                "full_name": "Busy",
                "password": secrets.token_hex(),
            },
        )
    assert response.status_code == 429
    assert response.headers["retry-after"] == "2"
