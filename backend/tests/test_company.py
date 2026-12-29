import httpx
import pytest
from pydantic import SecretStr, ValidationError
from test_engine import account

from app import delivery, dispatch, reviews
from app.core.config import Settings, settings


@pytest.mark.parametrize(
    "value",
    [
        "../repo",
        "org/..",
        "org/repo?ref=other",
        "a/b/c",
        "https://example.org/a/b",
        "a/b%2fc",
        "x/name#main",
    ],
)
def test_invalid_repo(value):
    with pytest.raises(ValidationError):
        Settings(DELIVERY_REPOSITORY=value)


def test_read_scope(monkeypatch):
    monkeypatch.setattr(settings, "DELIVERY_REPOSITORY", "company/service")
    monkeypatch.setattr(settings, "DELIVERY_READ_TOKEN", SecretStr("test-only"))
    monkeypatch.setattr(settings, "DELIVERY_ACCESS", None)
    monkeypatch.setattr(
        delivery, "REPOSITORY_URL", "https://api.github.com/repos/company/service"
    )
    assert settings.minimum_access == "admin"
    assert not dispatch.enabled() and not reviews.enabled()
    for url in [
        "https://ghcr.io/token",
        "https://api.github.com/repos/company/service-alt/pulls",
        "https://api.github.com.evil.invalid/repos/company/service/pulls",
    ]:
        request = httpx.Request("GET", url)
        delivery.authorize_read(request)
        assert "Authorization" not in request.headers
    request = httpx.Request("GET", delivery.REPOSITORY_URL + "/pulls")
    delivery.authorize_read(request)
    assert "Authorization" in request.headers
    write = httpx.Request("POST", delivery.REPOSITORY_URL + "/pulls")
    delivery.authorize_read(write)
    assert "Authorization" not in write.headers


def test_company_access(monkeypatch):
    admin, _ = account("admin")
    operator, _ = account("operator")
    viewer, _ = account("viewer")
    monkeypatch.setattr(settings, "DELIVERY_REPOSITORY", "company/service")
    monkeypatch.setattr(settings, "DELIVERY_ACCESS", None)
    monkeypatch.setattr(settings, "REGISTRATION_DOMAIN", "example.org")
    profile = "delivery/workspace/profile"
    assert admin.get(profile).json()["repository"] == "company/service"
    assert admin.get("delivery/images").status_code == 424
    for user in (operator, viewer):
        assert user.get(profile).json()["repository"] is None
        assert user.get("delivery/runs/1/1").status_code == 403
        for name in ("checks", "images", "releases", "reviews", "runs"):
            assert user.get("delivery/" + name).status_code == 403
    monkeypatch.setattr(settings, "DELIVERY_ACCESS", "operator")
    assert operator.get(profile).json()["repository"] == "company/service"
    assert viewer.get(profile).json()["repository"] is None
    data = {
        "email": "someone@other.example.org",
        "full_name": "Test",
        "password": "only for testing",
    }
    assert viewer.post("register", json=data).status_code == 403
    data["email"] = "someone@example.org"
    assert viewer.post("register", json=data).json()["is_active"] is False
    monkeypatch.setattr(settings, "REGISTRATION_OPEN", False)
    assert viewer.post("register", json=data).status_code == 403


def test_company_mode_never_falls_back_to_demo():
    with pytest.raises(ValidationError):
        Settings(COMPANY_MODE=True)
    with pytest.raises(ValidationError):
        Settings(DELIVERY_READ_TOKEN=SecretStr("test-only"))
    with pytest.raises(ValidationError):
        Settings(REGISTRATION_DOMAIN="*.example.org")
    cfg = Settings(
        COMPANY_MODE=True,
        DELIVERY_REPOSITORY="Example-Org/Operations",
        DELIVERY_ACCESS=None,
        REGISTRATION_DOMAIN="Example.ORG",
    )
    assert cfg.DELIVERY_REPOSITORY == "example-org/operations"
    assert cfg.REGISTRATION_DOMAIN == "example.org"
    assert not cfg.lab_delivery and cfg.minimum_access == "admin"


def test_local_workspace_without_delivery(monkeypatch):
    admin, _ = account("admin")
    monkeypatch.setattr(settings, "DELIVERY_ENABLED", False)
    profile = admin.get("delivery/workspace/profile").json()
    assert profile["repository"] is None and profile["lab"] is False
    assert (
        not settings.lab_delivery and not dispatch.enabled() and not reviews.enabled()
    )
    for source in delivery.sources:
        assert admin.get(f"delivery/{source}").status_code == 403
