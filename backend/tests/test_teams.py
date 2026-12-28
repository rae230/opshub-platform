import pytest
from pydantic import ValidationError
from test_engine import account

from app.core.config import Settings, settings


def team(**changes):
    options = {
        "COMPANY_MODE": True,
        "DELIVERY_REPOSITORY": "example/red",
        "TEAM_ID": "red",
        "POSTGRES_DB": "opshub_red",
        "COOKIE_SECURE": True,
        "TEAM_DIRECTORY": {"blue": "https://blue.example.org"},
    }
    return Settings(**(options | changes))


@pytest.mark.parametrize(
    "change",
    [
        {"POSTGRES_DB": "opshub_blue"},
        {"COMPANY_MODE": False},
        {"TEAM_ID": ""},
        {"TEAM_DIRECTORY": {"red": "https://other.example.org"}},
        {"TEAM_DIRECTORY": {"blue": "https://user@example.org"}},
        {"TEAM_DIRECTORY": {"blue": "https://example.org/?team=one"}},
        {"TEAM_DIRECTORY": {"blue": "http://127.0.0.2:8080"}},
        {"TEAM_DIRECTORY": {"blue": "javascript:alert(1)"}},
    ],
)
def test_reject_mixed_team_configuration(change):
    with pytest.raises(ValidationError):
        team(**change)


def test_team_session_audience(monkeypatch):
    assert team().session_audience == "opshub:red"
    monkeypatch.setattr(settings, "TEAM_ID", "red")
    user, _ = account("admin")
    assert user.get("delivery/workspace/profile").json()["team"] == "red"
    assert user.post("refresh").status_code == 200
    monkeypatch.setattr(settings, "TEAM_ID", "blue")
    assert user.get("me").status_code == 401
    assert user.post("refresh").status_code == 401


@pytest.mark.parametrize("binding", [[], [("blue",)], [("red",), ("blue",)]])
def test_wrong_archive_fails_before_listing(monkeypatch, binding):
    from unittest.mock import MagicMock

    from pydantic import SecretStr

    from app import recovery

    monkeypatch.setattr(settings, "TEAM_ID", "red")
    monkeypatch.setattr(settings, "RECOVERY_PASSWORD", SecretStr("fixture"))
    connect = MagicMock()
    conn = connect.return_value.__enter__.return_value
    conn.execute.return_value.fetchall.return_value = binding
    monkeypatch.setattr(recovery.psycopg, "connect", connect)
    with pytest.raises(ValueError, match="Team archive mismatch"):
        recovery.recent()
    conn.execute.assert_called_once_with("SELECT team FROM recovery.workspace")
