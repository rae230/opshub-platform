from unittest.mock import Mock

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.delivery import Snapshot, checks, registry, workflows
from app.main import app


def test_delivery_requires_session():
    with TestClient(app) as client:
        for source in ("runs", "images", "checks"):
            assert client.get("/api/v1/delivery/" + source).status_code == 401


def test_public_data_projection():
    def respond(request):
        if request.url.host == "api.github.com":
            return httpx.Response(
                200,
                json={
                    "workflow_runs": [
                        {
                            "id": 12,
                            "head_sha": "a" * 40,
                            "head_branch": "main",
                            "conclusion": "success",
                            "created_at": "today",
                            "extra": "ignored",
                        }
                    ]
                },
            )
        if request.url.path == "/token":
            return httpx.Response(200, json={"token": "placeholder"})
        assert request.method == "HEAD" and request.url.host == "ghcr.io"
        return httpx.Response(
            200, headers={"docker-content-digest": "sha256:" + "b" * 64}
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert set(workflows(client)[0]) == {
            "id",
            "sha",
            "branch",
            "state",
            "created",
            "attempt",
        }
        images = registry(client)
        assert len(images) == 2
        assert all(set(i) == {"image", "sha", "digest"} for i in images)


def test_failed_fetch_is_sanitised_and_throttled():
    load = Mock(side_effect=ValueError("provider payload"))
    source = Snapshot(load)
    for _ in range(2):
        with pytest.raises(HTTPException) as error:
            source.read()
        assert error.value.status_code == 424 and "payload" not in error.value.detail
    load.assert_called_once()


def test_security_preserves_failed_and_missing_checks():
    def respond(request):
        if request.url.path.endswith("/runs"):
            assert request.url.params["status"] == "completed"
            return httpx.Response(
                200,
                json={
                    "workflow_runs": [{"id": 1, "head_sha": "f" * 40, "run_attempt": 2}]
                },
            )
        assert request.url.path.endswith("/runs/1/attempts/2/jobs")
        return httpx.Response(
            200,
            json={
                "jobs": [
                    {
                        "name": "verify",
                        "steps": [
                            {
                                "name": "Dependency and image gates",
                                "conclusion": "failure",
                            }
                        ],
                    }
                ]
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        states = {row["gate"]: row["state"] for row in checks(client)}
    assert states["Dependency and image gates"] == "failure"
    assert states["Helm validation"] == "unreported"


def test_dispatch_contract(monkeypatch):
    from pathlib import Path

    from pydantic import SecretStr

    from app import dispatch

    workflow = (
        Path(__file__).resolve().parents[2] / ".github/workflows/verify.yml"
    ).read_bytes()
    monkeypatch.setattr(
        dispatch.settings, "ACTIONS_DISPATCH_TOKEN", SecretStr("placeholder")
    )
    calls = []
    sha = "b" * 40

    def respond(request):
        calls.append(request.method)
        if request.url.path.endswith("/commits/main"):
            return httpx.Response(200, json={"sha": sha})
        if "/contents/" in request.url.path:
            return httpx.Response(200, content=workflow)
        if request.method == "POST":
            assert request.url.path.endswith("/verify.yml/dispatches")
            return httpx.Response(200, json={"workflow_run_id": 123})
        return httpx.Response(
            200,
            json={
                "id": 123,
                "event": "workflow_dispatch",
                "head_sha": sha,
                "head_branch": "main",
                "path": ".github/workflows/verify.yml",
            },
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        with pytest.raises(ValueError):
            dispatch.send(client, "a" * 40)
        assert "POST" not in calls
        assert dispatch.send(client, sha) == 123
        assert calls.count("POST") == 1


def test_repository_writes_are_bound_to_reviewed_chart():
    import json
    from uuid import uuid4

    from app import gitops, reviews

    key = uuid4()
    base = "a" * 40
    commit = "c" * 40
    values = {
        "environment": "staging",
        "autoscaling": {"minimum": 2, "maximum": 3},
        "slaHours": [1, 4, 24, 72],
    }
    writes = []

    def respond(req):
        path = req.url.path
        if path.endswith("/commits/main"):
            return httpx.Response(
                200, json={"sha": base, "commit": {"tree": {"sha": "b" * 40}}}
            )
        if "/contents/" in path:
            assert req.url.params["ref"] == base
            return httpx.Response(
                200, content=(gitops.CHART / path.split("/")[-1]).read_bytes()
            )
        if req.method == "GET":
            assert path.endswith("/pulls/41")
            return httpx.Response(
                200,
                json={
                    "head": {"sha": commit},
                    "base": {"sha": base, "ref": "main"},
                    "state": "open",
                },
            )
        assert req.method == "POST"
        body = json.loads(req.content)
        writes.append(path.split("/")[-1])
        if path.endswith("/trees"):
            assert [t["path"] for t in body["tree"]] == [
                "deploy/chart/values-staging.yaml"
            ]
            assert "minimum: 2" in body["tree"][0]["content"]
            return httpx.Response(201, json={"sha": "d" * 40})
        if path.endswith("/commits"):
            assert body["parents"] == [base]
            return httpx.Response(201, json={"sha": commit})
        if path.endswith("/refs"):
            assert body["ref"] == "refs/heads/opshub/helm-" + str(key)
            return httpx.Response(201, json={"object": {"sha": commit}})
        assert path.endswith("/pulls") and body["base"] == "main"
        return httpx.Response(201, json={"number": 41})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        plan, _, _ = reviews.plan(client, key, values)
        with pytest.raises(ValueError):
            reviews.publish(client, plan | {"diff": "changed"}, values)
        assert not writes
        assert reviews.publish(client, plan, values) == 41
        assert writes == ["trees", "commits", "refs", "pulls"]
