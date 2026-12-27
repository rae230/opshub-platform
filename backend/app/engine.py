"""Durable, two-person operation queue for transactional local executors."""

import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from threading import Event as Stop
from threading import Thread
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.auth import DB, Actor, Form, require
from app.db.database import SessionLocal
from app.models import User
from app.models.operations import Artifact, Event, Operation
from app.previews import Helm, helm

router = APIRouter(prefix="/api/v1/operations")
writers = ("operator", "admin")
log = logging.getLogger(__name__)


class Submit(Form):
    key: UUID
    inputs: Helm
    confirmed: Literal[True]


class Decision(Form):
    action: Literal["approve", "reject", "cancel"]
    confirmed: Literal[True]


def record(db, job, actor, state, message):
    job.state = state
    job.updated_at = datetime.now(UTC)
    job.history = [
        *job.history,
        {
            "at": job.updated_at.isoformat(),
            "state": state,
            "actor": actor,
            "message": message,
        },
    ]
    db.add(
        Event(actor=actor, action=f"Operation {job.id} {job.target} {state}: {message}")
    )


def submit(db, actor, key, target, payload):
    job = Operation(
        id=str(key), requester=actor.id, target=target, payload=payload, history=[]
    )
    db.add(job)
    record(db, job, actor.id, "pending", "Independent administrator review required")
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        prior = db.get(Operation, str(key))
        if (
            prior
            and prior.requester == actor.id
            and prior.target == target
            and prior.payload == payload
        ):
            return {"id": prior.id}
        raise HTTPException(
            409,
            "Request key already used or another operation is active for this target.",
        ) from None
    return {"id": job.id}


@router.post("/helm")
def request_helm(data: Submit, actor: Actor, db: DB):
    values = jsonable_encoder(helm(data.inputs, actor))
    return submit(db, actor, data.key, f"helm/{data.inputs.environment}", values)


@router.get("")
def history(actor: Actor, db: DB, offset: int = Query(0, ge=0)):
    require(actor, writers)
    query = select(Operation)
    if actor.role != "admin":
        query = query.where(Operation.requester == actor.id)
    return db.scalars(
        query.order_by(Operation.created_at.desc(), Operation.id)
        .offset(offset)
        .limit(25)
    ).all()


@router.post("/{key}/decision")
def decide(key: UUID, data: Decision, actor: Actor, db: DB):
    require(actor, writers)
    job = db.get(Operation, str(key), with_for_update=True)
    if not job or (actor.role != "admin" and job.requester != actor.id):
        raise HTTPException(404)
    if data.action == "cancel":
        if job.state not in ("queued", "pending"):
            raise HTTPException(409, "Already executing or completed.")
        record(db, job, actor.id, "cancelled", "Cancelled before execution")
    else:
        require(actor)
        if actor.id == job.requester:
            raise HTTPException(403, "A different administrator must review.")
        if job.state != "pending":
            raise HTTPException(409, "Request already reviewed.")
        job.reviewer = actor.id
        if data.action == "approve":
            record(db, job, actor.id, "queued", "Approved for execution")
        else:
            record(db, job, actor.id, "rejected", "Review declined")
    db.commit()
    return {"id": job.id}


@router.get("/{key}/artifact")
def artifact(key: UUID, actor: Actor, db: DB):
    require(actor, writers)
    job = db.get(Operation, str(key))
    if (
        not job
        or (actor.role != "admin" and job.requester != actor.id)
        or job.state != "succeeded"
    ):
        raise HTTPException(404)
    item = db.get(Artifact, job.id)
    if not item:
        raise HTTPException(404)
    return item.content


def execute(db, job, requester):
    values = job.payload
    if job.target != "helm/" + values["environment"]:
        raise ValueError
    bounds = values["autoscaling"]
    inputs = Helm(
        environment=values["environment"],
        minimum=bounds["minimum"],
        maximum=bounds["maximum"],
        targets=values["slaHours"],
    )
    regenerated = jsonable_encoder(helm(inputs, requester))
    if regenerated != values:
        raise ValueError
    db.add(Artifact(operation_id=job.id, content=regenerated))
    db.flush()
    if (
        db.scalar(select(Artifact.content).where(Artifact.operation_id == job.id))
        != values
    ):
        raise ValueError
    return "Approved Helm values saved and read back. No deployment performed."


def work_once():
    # A crashed worker can only leave a claim. All local effects and the final
    # transition commit together. External side effects need separate reconciliation.
    with SessionLocal.begin() as db:
        job = db.scalar(
            select(Operation)
            .where(
                or_(
                    Operation.state == "queued",
                    and_(
                        Operation.state == "running",
                        Operation.updated_at < func.now() - timedelta(minutes=2),
                    ),
                )
            )
            .order_by(Operation.updated_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        if not job:
            return False
        key = job.id
        record(db, job, job.requester, "running", "Worker claimed request")
    with SessionLocal.begin() as db:
        job = db.get(Operation, key, with_for_update=True)
        if not job or job.state != "running":
            return True
        people = {
            u.id: u
            for u in db.scalars(
                select(User)
                .where(User.id.in_([job.requester, job.reviewer]))
                .order_by(User.id)
                .with_for_update(read=True)
            )
        }
        owner = people.get(job.requester)
        reviewer = people.get(job.reviewer) if job.reviewer is not None else None
        if not (
            owner
            and owner.is_active
            and owner.role in writers
            and reviewer
            and reviewer.is_active
            and reviewer.role == "admin"
            and reviewer.id != owner.id
        ):
            record(
                db,
                job,
                job.requester,
                "blocked",
                "Request or approval permissions changed",
            )
        else:
            try:
                with db.begin_nested():
                    result = execute(db, job, owner)
            except (ValueError, KeyError, TypeError, HTTPException, SQLAlchemyError):
                record(
                    db,
                    job,
                    owner.id,
                    "failed",
                    "Execution or verification failed. Changes rolled back.",
                )
            else:
                record(db, job, owner.id, "succeeded", result)
    return True


def consume(stop):
    while not stop.is_set():
        try:
            if not work_once():
                stop.wait(2)
        except SQLAlchemyError:
            log.warning("Operation queue unavailable")
            stop.wait(10)


@asynccontextmanager
async def lifespan(app):
    stop = Stop()
    thread = Thread(target=consume, args=(stop,), daemon=True)
    thread.start()
    try:
        yield
    finally:
        stop.set()
        thread.join(timeout=5)
