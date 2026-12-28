import secrets
import time
from typing import Annotated, Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StrictBool
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, verify_password
from app.db.database import get_db
from app.models import User
from app.models.operations import Event, Login

router = APIRouter(prefix="/api/v1")
DB = Annotated[Session, Depends(get_db)]
key = settings.JWT_SECRET.get_secret_value()
dummy = hash_password(secrets.token_hex(24))


class Form(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=12, max_length=128)


class Registration(Credentials):
    full_name: str = Field(min_length=1, max_length=150, pattern=r"\S")


class Policy(Form):
    role: Literal["viewer", "operator", "admin"]
    is_active: StrictBool


def public(u):
    return {
        "id": u.id,
        "email": u.email,
        "full_name": u.full_name,
        "role": u.role,
        "is_active": u.is_active,
    }


def issue(response, login):
    now = int(time.time())
    login.nonce = secrets.token_hex(24)
    for kind, expiry in [
        ("access", min(now + 600, login.expires)),
        ("refresh", login.expires),
    ]:
        token = jwt.encode(
            {
                "sid": login.id,
                "jti": login.nonce,
                "kind": kind,
                "exp": expiry,
                "iat": now,
                "aud": settings.session_audience,
            },
            key,
            algorithm="HS256",
        )
        response.set_cookie(
            kind,
            token,
            max_age=expiry - now,
            httponly=True,
            secure=settings.COOKIE_SECURE,
            samesite="strict",
            path="/api/v1",
        )


def entra_prefix(uid: int) -> str:
    import hashlib

    for oid, mapped in settings.ENTRA_USERS.items():
        if mapped == uid:
            binding = f"{settings.ENTRA_TENANT}:{settings.ENTRA_CLIENT}:{oid}"
            return "entra-" + hashlib.sha256(binding.encode()).hexdigest() + "-"
    raise HTTPException(401, "Account is not linked")


def identify(request, db, kind, *, lock=False):
    try:
        claims = jwt.decode(
            request.cookies.get(kind, ""),
            key,
            algorithms=["HS256"],
            audience=settings.session_audience,
            options={"require": ["exp", "kind", "sid", "jti", "iat"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Session expired")
    if claims["kind"] != kind:
        raise HTTPException(401)
    login = db.get(Login, claims["sid"], with_for_update=kind == "refresh" or lock)
    if not login or login.expires <= time.time():
        raise HTTPException(401)
    if login.nonce != claims["jti"]:
        if kind == "refresh":
            db.delete(login)
            db.commit()
        raise HTTPException(401)
    user = db.get(User, login.user_id)
    if settings.ENTRA_ENABLED:
        if not login.id.startswith(entra_prefix(login.user_id)):
            raise HTTPException(401)
    elif login.id.startswith("entra-"):
        raise HTTPException(401)
    if not user or not user.is_active:
        raise HTTPException(401)
    return user, login


def current(request: Request, db: DB):
    return identify(request, db, "access")[0]


Actor = Annotated[User, Depends(current)]


def require(user, roles=("admin",)):
    if user.role not in roles:
        raise HTTPException(403)


@router.post("/register", status_code=201)
def register(data: Registration, db: DB):
    if settings.ENTRA_ENABLED or not settings.REGISTRATION_OPEN:
        raise HTTPException(
            403, "New registrations are closed. Contact your administrator."
        )
    if (
        settings.REGISTRATION_DOMAIN
        and data.email.lower().rsplit("@", 1)[-1] != settings.REGISTRATION_DOMAIN
    ):
        raise HTTPException(
            403, "Use an email address from the approved company domain."
        )
    u = User(
        email=data.email.lower(),
        full_name=data.full_name.strip(),
        is_active=False,
        hashed_password=hash_password(data.password),
    )
    db.add(u)
    try:
        db.flush()
        db.add(Event(actor=u.id, action="registered"))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Registration unavailable")
    return public(u)


@router.post("/login")
def login(data: Credentials, response: Response, db: DB):
    if settings.ENTRA_ENABLED:
        raise HTTPException(403, "Use Microsoft Entra ID")
    u = db.scalar(select(User).where(User.email == data.email.lower()))
    if (
        not verify_password(data.password, u.hashed_password if u else dummy)
        or not u
        or not u.is_active
    ):
        raise HTTPException(401, "Invalid credentials")
    # Serialize session creation with administrative changes.
    verified_hash = u.hashed_password
    u = db.get(User, u.id, with_for_update=True, populate_existing=True)
    if not u or not u.is_active or u.hashed_password != verified_hash:
        raise HTTPException(401, "Invalid credentials")
    session = Login(
        id=secrets.token_hex(24), user_id=u.id, expires=int(time.time()) + 86400
    )
    issue(response, session)
    db.add_all([session, Event(actor=u.id, action="login")])
    db.commit()
    return public(u)


@router.post("/refresh")
def refresh(request: Request, response: Response, db: DB):
    u, session = identify(request, db, "refresh")
    issue(response, session)
    db.commit()
    return public(u)


@router.post("/logout")
def logout(request: Request, response: Response, db: DB):
    for kind in ("refresh", "access"):
        try:
            u, session = identify(request, db, kind, lock=True)
        except HTTPException:
            continue
        db.delete(session)
        db.add(Event(actor=u.id, action="logout"))
        db.commit()
        break
    for name in ("access", "refresh"):
        response.delete_cookie(
            name,
            path="/api/v1",
            secure=settings.COOKIE_SECURE,
            httponly=True,
            samesite="strict",
        )
    return {"ok": True}


@router.get("/me")
def me(actor: Actor):
    return public(actor)


@router.get("/users")
def users(actor: Actor, db: DB):
    require(actor, ("operator", "admin"))
    if actor.role == "operator":
        return [
            {"id": u.id, "full_name": u.full_name}
            for u in db.scalars(select(User).where(User.is_active).order_by(User.id))
        ]
    counts = dict(
        db.execute(
            select(Login.user_id, func.count())
            .where(Login.expires > int(time.time()))
            .group_by(Login.user_id)
        ).all()
    )
    return [
        dict(public(u), sessions=counts.get(u.id, 0))
        for u in db.scalars(select(User).order_by(User.id))
    ]


@router.delete("/users/{uid}/sessions")
def revoke_sessions(uid: int, actor: Actor, db: DB):
    require(actor)
    if actor.id == uid:
        raise HTTPException(409, "Use Sign out for your own session")
    if not db.get(User, uid, with_for_update=True):
        raise HTTPException(404)
    ended = len(
        db.scalars(
            delete(Login)
            .where(Login.user_id == uid, Login.expires > int(time.time()))
            .returning(Login.user_id)
        ).all()
    )
    db.add(Event(actor=actor.id, action=f"user {uid} sessions ended={ended}"))
    db.commit()
    return {"ended": ended}


@router.patch("/users/{uid}")
def change(uid: int, data: Policy, actor: Actor, db: DB):
    require(actor)
    if actor.id == uid:
        raise HTTPException(409, "Cannot change own privileges")
    u = db.get(User, uid, with_for_update=True)
    if not u:
        raise HTTPException(404)
    u.role = data.role
    u.is_active = data.is_active
    db.execute(delete(Login).where(Login.user_id == uid))
    db.add(
        Event(actor=actor.id, action=f"user {uid} {data.role} active={data.is_active}")
    )
    db.commit()
    return public(u)
