"""Single-tenant authorization code flow. Provider tokens never leave the API."""

import base64
import hashlib
import secrets
import time
from urllib.parse import urlencode
from uuid import UUID

import httpx
import jwt
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field

from app.auth import DB, entra_prefix, issue, key, public
from app.core.config import settings
from app.models import User
from app.models.operations import Event, Login

router = APIRouter(prefix="/api/v1/entra")
HOST = "https://login.microsoftonline.com"
FLOW = "__Host-opshub-flow"


class Callback(BaseModel):
    code: str = Field(min_length=1, max_length=16384)
    state: str = Field(pattern=r"^[a-f0-9]{64}$")


@router.get("/mode")
def mode():
    return {"enabled": settings.ENTRA_ENABLED}


def authority():
    if not settings.ENTRA_ENABLED:
        raise HTTPException(404)
    return f"{HOST}/{settings.ENTRA_TENANT}"


@router.post("/start")
def start(response: Response):
    tenant = authority()
    verifier = secrets.token_urlsafe(48)
    challenge = (
        base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest())
        .decode()
        .rstrip("=")
    )
    state, nonce = secrets.token_hex(32), secrets.token_hex(32)
    flow = jwt.encode(
        {
            "aud": f"entra-flow:{settings.session_audience}",
            "exp": int(time.time()) + 300,
            "verifier": verifier,
            "state": state,
            "nonce": nonce,
        },
        key,
        algorithm="HS256",
    )
    response.set_cookie(
        FLOW, flow, secure=True, httponly=True, samesite="strict", path="/", max_age=300
    )
    query = urlencode(
        {
            "client_id": settings.ENTRA_CLIENT,
            "response_type": "code",
            "response_mode": "fragment",
            "redirect_uri": settings.ENTRA_REDIRECT,
            "scope": "openid profile",
            "state": state,
            "nonce": nonce,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
        }
    )
    return {"url": f"{tenant}/oauth2/v2.0/authorize?{query}"}


def exchange(tenant, code, verifier, nonce):
    if not settings.ENTRA_SECRET:
        raise ValueError("Entra unavailable")
    with httpx.Client(timeout=6, trust_env=False, follow_redirects=False) as client:
        token = (
            client.post(
                f"{tenant}/oauth2/v2.0/token",
                data={
                    "client_id": str(settings.ENTRA_CLIENT),
                    "client_secret": settings.ENTRA_SECRET.get_secret_value(),
                    "redirect_uri": settings.ENTRA_REDIRECT,
                    "code_verifier": verifier,
                    "grant_type": "authorization_code",
                    "code": code,
                },
            )
            .raise_for_status()
            .json()["id_token"]
        )
        keys = client.get(f"{tenant}/discovery/v2.0/keys").raise_for_status().json()
    kid = jwt.get_unverified_header(token)["kid"]
    signing = next(
        k
        for k in keys["keys"]
        if k["kid"] == kid and k["kty"] == "RSA" and k.get("use") == "sig"
    )
    claims = jwt.decode(
        token,
        jwt.PyJWK.from_dict(signing, algorithm="RS256").key,
        algorithms=["RS256"],
        audience=str(settings.ENTRA_CLIENT),
        issuer=f"{tenant}/v2.0",
        options={
            "strict_aud": True,
            "require": ["exp", "iat", "nbf", "sub", "tid", "oid", "nonce"],
        },
    )
    if claims["nonce"] != nonce or claims["tid"] != str(settings.ENTRA_TENANT):
        raise ValueError("Invalid identity")
    return UUID(claims["oid"])


@router.post("/finish")
def finish(data: Callback, request: Request, response: Response, db: DB):
    tenant = authority()
    try:
        flow = jwt.decode(
            request.cookies.get(FLOW, ""),
            key,
            algorithms=["HS256"],
            audience=f"entra-flow:{settings.session_audience}",
            options={"require": ["exp"]},
        )
        if not secrets.compare_digest(flow["state"], data.state):
            raise ValueError("Invalid state")
        oid = exchange(tenant, data.code, flow["verifier"], flow["nonce"])
    except (
        jwt.PyJWTError,
        httpx.HTTPError,
        ValueError,
        KeyError,
        TypeError,
        StopIteration,
        AttributeError,
    ):
        raise HTTPException(403, "Microsoft sign-in failed. Start again.") from None
    uid = settings.ENTRA_USERS.get(oid)
    user = db.get(User, uid, with_for_update=True) if uid else None
    if not user or not user.is_active:
        raise HTTPException(403, "Contact an administrator to check your account.")
    session = Login(
        id=entra_prefix(user.id) + secrets.token_hex(24),
        user_id=user.id,
        expires=int(time.time()) + 3600,
    )
    issue(response, session)
    response.delete_cookie(
        FLOW, path="/", secure=True, httponly=True, samesite="strict"
    )
    db.add_all([session, Event(actor=user.id, action="login via Microsoft Entra ID")])
    db.commit()
    return public(user)
