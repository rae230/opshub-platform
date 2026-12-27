import time
from urllib.parse import parse_qs, urlparse
from uuid import uuid4

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from pydantic import SecretStr, ValidationError
from test_engine import account

from app.core.config import Settings, settings


def test_disabled():
    c, _ = account("viewer")
    assert c.post("entra/start").status_code == 404
    with pytest.raises(ValidationError):
        Settings(ENTRA_ENABLED=True, COOKIE_SECURE=False)


def test_entra(monkeypatch):
    c, uid = account("operator")
    tenant, client, oid = uuid4(), uuid4(), uuid4()
    for k, v in {
        "ENTRA_ENABLED": True,
        "ENTRA_TENANT": tenant,
        "ENTRA_CLIENT": client,
        "ENTRA_USERS": {oid: uid},
        "ENTRA_SECRET": SecretStr(uuid4().hex),
        "ENTRA_REDIRECT": "https://testserver/",
    }.items():
        monkeypatch.setattr(settings, k, v)
    assert c.get("me").status_code == 401
    assert (
        c.post(
            "login", json={"email": "member@example.org", "password": uuid4().hex}
        ).status_code
        == 403
    )
    url = urlparse(c.post("entra/start").json()["url"])
    assert url.hostname == "login.microsoftonline.com"
    query = parse_qs(url.query)
    assert query["code_challenge_method"] == ["S256"]
    payload = {"state": query["state"][0], "code": uuid4().hex}
    assert (
        c.post("entra/finish", json=dict(payload, state=uuid4().hex * 2)).status_code
        == 403
    )
    private = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    jwk = jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key(), as_dict=True)
    now = int(time.time())
    claims = {
        "iss": f"https://login.microsoftonline.com/{tenant}/v2.0",
        "tid": str(tenant),
        "aud": str(client),
        "sub": "test",
        "oid": str(oid),
        "iat": now,
        "exp": now + 300,
        "nbf": now,
        "nonce": query["nonce"][0],
        "roles": ["admin"],
    }

    def reply(request):
        if request.method == "GET":
            return httpx.Response(200, json={"keys": [dict(jwk, kid="one", use="sig")]})
        return httpx.Response(
            200,
            json={
                "id_token": jwt.encode(
                    claims, private, algorithm="RS256", headers={"kid": "one"}
                )
            },
        )

    original = httpx.Client
    monkeypatch.setattr(
        httpx,
        "Client",
        lambda **kw: original(transport=httpx.MockTransport(reply), **kw),
    )
    for field in ("nonce", "tid", "aud", "iss", "oid"):
        saved = claims[field]
        claims[field] = str(uuid4())
        assert c.post("entra/finish", json=payload).status_code == 403
        claims[field] = saved
    assert c.post("entra/finish", json=payload).json()["role"] == "operator"
    assert c.post("entra/finish", json=payload).status_code == 403
    assert c.get("me").json()["id"] == uid
    assert c.post("refresh").status_code == 200
    monkeypatch.setattr(settings, "ENTRA_USERS", {})
    assert c.get("me").status_code == 401
