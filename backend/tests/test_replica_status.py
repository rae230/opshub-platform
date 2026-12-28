from unittest.mock import patch

import httpx
import pytest
from test_engine import account

from app.core.config import settings
from app.services import ready_replicas


@pytest.mark.parametrize(
    ("body", "expected"),
    [("0", 0), ("1\n", 1), ("2", 2), ("3", None), ("", None), ("unknown", None)],
)
def test_router_count(body, expected):
    with patch("app.services.httpx.Client.get") as read:
        read.return_value = httpx.Response(
            200,
            text=body,
            request=httpx.Request("GET", "http://router:8404/ready-count"),
        )
        assert ready_replicas() == expected
        read.assert_called_once_with("http://router:8404/ready-count")


def test_unavailable_router_is_unknown(monkeypatch):
    user, _ = account("viewer")
    monkeypatch.setattr(settings, "TEAM_ROUTER", True)
    with patch(
        "app.services.httpx.Client.get", side_effect=httpx.ConnectTimeout("timeout")
    ):
        data = user.request("GET", "services").json()
    assert data["ready_replicas"] is None
    assert data["postgres_major"] >= 17
