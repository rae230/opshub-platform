import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db.database import SessionLocal, engine
from app.engine import work_once
from app.main import app
from app.models import User
from app.models.operations import Artifact, Operation


def account(role):
    assert (engine.url.database, engine.url.username, engine.url.host) == (
        "opshub_test",
        "runner",
        "127.0.0.1",
    )
    client = TestClient(
        app, base_url="https://testserver/api/v1/", headers={"x-opshub": "1"}
    )
    credentials = {
        "email": secrets.token_hex(8) + "@example.org",
        "password": secrets.token_hex(),
    }
    uid = client.post("register", json=dict(**credentials, full_name="Review")).json()[
        "id"
    ]
    with SessionLocal.begin() as db:
        user = db.get(User, uid)
        user.role = role
        user.is_active = True
    assert client.post("login", json=credentials).status_code == 200
    return client, uid


def request():
    return {
        "key": str(uuid4()),
        "inputs": {
            "environment": "staging",
            "minimum": 1,
            "maximum": 2,
            "targets": [1, 3, 24, 72],
        },
        "confirmed": True,
    }


def decide(client, data, action="approve"):
    return client.post(
        "operations/" + data["key"] + "/decision",
        json={"action": action, "confirmed": True},
    )


def test_queue():
    admin, _ = account("admin")
    operator, _ = account("operator")
    viewer, _ = account("viewer")
    data = request()
    path = "operations/helm"
    assert viewer.get("operations/stream").status_code == 403
    assert viewer.get("operations").status_code == 403
    assert viewer.post(path, json=data).status_code == 403
    assert operator.post(path, json=data | {"confirmed": False}).status_code == 422
    assert (
        operator.post(
            path, json=data | {"inputs": data["inputs"] | {"maximum": 0}}
        ).status_code
        == 422
    )
    assert operator.post(path, json=data).status_code == 200
    assert operator.post(path, json=data).json() == {"id": data["key"]}
    assert operator.post(path, json=request()).status_code == 409
    assert (
        operator.post(
            path, json=data | {"inputs": data["inputs"] | {"maximum": 3}}
        ).status_code
        == 409
    )
    assert decide(operator, data).status_code == 403
    assert decide(admin, data).status_code == 200
    assert decide(admin, data).status_code == 409
    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: work_once(), range(2))) == [False, True]
    updates = operator.get("operations/stream")
    assert updates.headers["content-type"].startswith("text/event-stream")
    assert "succeeded" in updates.text and "event: finished" in updates.text
    job = operator.get("operations").json()[0]
    assert [step["state"] for step in job["history"]] == [
        "pending",
        "queued",
        "running",
        "succeeded",
    ]
    assert (
        operator.get("operations/" + data["key"] + "/artifact").json() == job["payload"]
    )
    url = "operations/" + data["key"] + "/patch"
    assert viewer.get(url).status_code == 403
    assert "+  maximum: 2" in operator.get(url).text
    assert decide(admin, data, "cancel").status_code == 409
    assert data["key"] in admin.get("audit").json()[0]["action"]
    other = request()
    assert admin.post(path, json=other).status_code == 200
    assert decide(admin, other).status_code == 403
    assert decide(operator, other, "cancel").status_code == 404
    assert decide(admin, other, "cancel").status_code == 200


def test_recovery_and_revocation():
    admin, uid = account("admin")
    operator, _ = account("operator")
    for outcome in ["rejected", "succeeded", "failed", "blocked"]:
        data = request()
        key = data["key"]
        assert operator.post("operations/helm", json=data).status_code == 200
        if outcome == "rejected":
            assert decide(admin, data, "reject").status_code == 200
            assert not work_once()
        else:
            assert decide(admin, data).status_code == 200
            with SessionLocal.begin() as db:
                job = db.get(Operation, key)
                if outcome == "blocked":
                    db.get(User, uid).is_active = False
                elif outcome == "failed":
                    job.payload = {}
                else:
                    job.state = "running"
                    job.updated_at = datetime.now(UTC) - timedelta(minutes=3)
            assert work_once()
        with SessionLocal.begin() as db:
            assert db.get(Operation, key).state == outcome
            assert (db.get(Artifact, key) is not None) == (outcome == "succeeded")


def test_local_pipeline(monkeypatch):
    from app import checks

    operator, _ = account("operator")
    data = {"key": str(uuid4()), "confirmed": True}
    path = "operations/checks"
    monkeypatch.setattr(checks.settings, "LOCAL_CHECKS", False)
    assert operator.post(path, json=data).status_code == 424
    monkeypatch.setattr(checks, "unavailable", lambda: None)
    assert operator.post(path, json=data | {"command": "unexpected"}).status_code == 422
    monkeypatch.setattr(checks, "run_step", lambda name: "failed")
    assert operator.post(path, json=data).status_code == 200
    assert work_once()
    assert operator.get("operations").json()[0]["state"] == "failed"
    data["key"] = str(uuid4())
    assert operator.post(path, json=data).status_code == 200

    def cancel(name):
        assert decide(operator, data, "cancel").status_code == 200
        return "passed"

    monkeypatch.setattr(checks, "run_step", cancel)
    assert work_once()
    assert operator.get("operations").json()[0]["state"] == "cancelled"


def test_recovery_disabled(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "RECOVERY_PASSWORD", None)
    viewer, _ = account("viewer")
    operator, _ = account("operator")
    assert viewer.get("operations/recovery").status_code == 403
    assert operator.get("operations/recovery").json()["reason"]
    assert operator.get("operations/recovery/preview").status_code == 424


def test_release_rejects_unscoped_inputs(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "REHEARSAL_ENABLED", False)
    operator, _ = account("operator")
    viewer, _ = account("viewer")
    assert viewer.get("operations/release").status_code == 403
    assert operator.get("operations/release").status_code == 424
    for data in (
        {"action": "deploy", "namespace": "opshub"},
        {"action": "scale", "replicas": 4},
        {"action": "promote", "image": "other"},
    ):
        assert operator.post("operations/release/preview", json=data).status_code == 422


def test_dispatch_never_replays_uncertain_request(monkeypatch):
    from app import dispatch

    actor, _ = account("operator")
    admin, _ = account("admin")
    path = "operations/dispatch"
    data = {"key": str(uuid4()), "confirmed": True, "sha": "e" * 40}
    monkeypatch.setattr(dispatch.settings, "ACTIONS_DISPATCH_TOKEN", None)
    assert actor.post(path, json=data).status_code == 424
    monkeypatch.setattr(
        dispatch, "preview", lambda: {"sha": data["sha"], "reason": None}
    )
    assert actor.post(path, json=data).status_code == 200
    assert decide(admin, data).status_code == 200
    with SessionLocal.begin() as db:
        job = db.get(Operation, data["key"])
        job.state = "running"
        job.updated_at = datetime.now(UTC) - timedelta(minutes=4)
    monkeypatch.setattr(
        dispatch, "execute", lambda _: pytest.fail("Unexpected dispatch")
    )
    assert work_once()
    assert actor.get("operations").json()[0]["state"] == "blocked"


def test_scoped_templates(monkeypatch):
    from app import checks

    operator, _ = account("operator")
    viewer, _ = account("viewer")
    data = {"environment": "staging", "interval": "15s", "errors": 5, "duration": "1m"}
    path = "previews/monitor"
    assert viewer.post(path, json=data).status_code == 403
    assert operator.post(path, json=data | {"errors": 0}).status_code == 422
    assert operator.post(path, json=data | {"job": "other"}).status_code == 422
    monitor, alert = operator.post(path, json=data).json()["items"]
    assert monitor["spec"]["namespaceSelector"]["matchNames"] == ["opshub-staging"]
    assert 'job="opshub-staging-api"' in alert["spec"]["groups"][0]["rules"][0]["expr"]
    monkeypatch.setattr(checks, "unavailable", lambda: None)
    ran = []
    monkeypatch.setattr(checks, "run_step", lambda name: ran.append(name) or "passed")
    cmd = {"confirmed": True, "key": str(uuid4()), "template": "chart"}
    assert (
        operator.post("operations/checks", json=cmd | {"template": "other"}).status_code
        == 422
    )
    assert operator.post("operations/checks", json=cmd).status_code == 200
    assert work_once()
    assert ran == ["Helm chart lint", "Development render", "Staging render"]


def test_review_from_approved_helm(monkeypatch):
    from app import reviews

    actor, _ = account("operator")
    admin, _ = account("admin")
    other, _ = account("operator")
    data = request()
    path = "operations/" + data["key"] + "/review"
    assert actor.post("operations/helm", json=data).status_code == 200
    assert actor.get(path).status_code == 404
    assert decide(admin, data).status_code == 200
    assert work_once()
    monkeypatch.setattr(reviews.settings, "REVIEW_TOKEN", None)
    assert actor.get(path).status_code == 424
    assert other.get(path).status_code == 404
    sha = "a" * 40
    monkeypatch.setattr(
        reviews, "preview", lambda key, values: {"base": sha, "artifact": str(key)}
    )
    cmd = {"confirmed": True, "key": str(uuid4()), "base": sha}
    assert actor.post(path, json=cmd | {"base": "b" * 40}).status_code == 409
    assert actor.post(path, json=cmd | {"branch": "main"}).status_code == 422
    assert actor.post(path, json=cmd).status_code == 200
    assert actor.post(path, json=cmd).status_code == 200
    assert decide(actor, cmd).status_code == 403
    assert decide(admin, cmd).status_code == 200
    monkeypatch.setattr(reviews, "execute", lambda payload, values: 123)
    assert work_once()
    assert actor.get("operations").json()[0]["state"] == "succeeded"


def test_plan_limits(monkeypatch):
    from app.core.config import settings

    monkeypatch.setattr(settings, "LOCAL_CHECKS", False)
    admin, _ = account("admin")
    actor, _ = account("operator")
    inputs = {
        "region": "eu-west-2",
        "environment": "development",
        "kubernetes_version": "1.33",
    }
    assert actor.post("previews/plan", json=inputs).status_code == 403
    assert (
        admin.post("previews/plan", json=inputs | {"command": "apply"}).status_code
        == 422
    )
    assert admin.post("previews/plan", json=inputs).status_code == 424
    assert actor.get("operations/review-status").status_code == 403


def test_monitor_approval():
    from uuid import UUID

    import httpx

    from app import reviews

    actor, _ = account("operator")
    admin, _ = account("admin")
    data = {
        "key": str(uuid4()),
        "confirmed": True,
        "inputs": {
            "environment": "staging",
            "interval": "15s",
            "errors": 4,
            "duration": "1m",
        },
    }
    assert actor.post("operations/monitor", json=data).status_code == 200
    assert decide(admin, data).status_code == 200
    assert work_once()
    values = actor.get("operations/" + data["key"] + "/artifact").json()
    assert values["manifest"]["items"][1]["kind"] == "PrometheusRule"

    def read(req):
        assert req.method == "GET"
        if req.url.path.endswith("/main"):
            return httpx.Response(
                200, json={"sha": "a" * 40, "commit": {"tree": {"sha": "b" * 40}}}
            )
        return httpx.Response(200, json={"truncated": False, "tree": []})

    with httpx.Client(transport=httpx.MockTransport(read)) as session:
        plan, _, content = reviews.plan(session, UUID(data["key"]), values)
        assert plan["path"] == "deploy/sre/proposals/staging-" + data["key"] + ".json"
        assert "OpsHubApiErrorThreshold" in content
