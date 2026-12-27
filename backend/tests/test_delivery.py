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
        assert set(workflows(client)[0]) == {"id", "sha", "branch", "state", "created"}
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
