import json

import httpx

from app.lab import cluster, gitops, log_rows


def test_log_projection():
    event = {"route": "/api/v1/me", "status": 200, "id": "a" * 32, "other": "private"}
    rows = [
        ["1000000", json.dumps(event)],
        ["2000000", json.dumps(dict(event, route="/api/v1/me?private"))],
        ["3000000", "not JSON"],
    ]

    def respond(request):
        return httpx.Response(200, json={"data": {"result": [{"values": rows}]}})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert log_rows(client) == [
            {"time": 1, "id": "a" * 32, "route": "/api/v1/me", "status": 200}
        ]


def test_missing_samples_are_not_healthy_or_zero():
    def respond(request):
        return httpx.Response(200, json={"data": {"result": []}})

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        data = cluster(client, "opshub-staging")
    assert data["up"] is None and data["rate"] is None and data["ratio"] is None
    assert data["replicas"]["api"] == {"available": None, "desired": None}


def test_gitops_does_not_substitute_another_namespace():
    def respond(request):
        return httpx.Response(
            200,
            text='argocd_app_info{name="opshub",sync_status="Synced",health_status="Healthy"} 1\n',
        )

    with httpx.Client(transport=httpx.MockTransport(respond)) as client:
        assert gitops(client, "opshub-staging") is None
        assert gitops(client, "opshub") == {"sync": "Synced", "health": "Healthy"}
