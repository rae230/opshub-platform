"""Durable, two-person operation queue for transactional local executors."""

import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from threading import Event as Stop
from threading import Thread
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import PlainTextResponse, StreamingResponse
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app import checks, dispatch, gitops, recovery, rollout
from app.auth import DB, Actor, Form, current, require
from app.db.database import SessionLocal
from app.models import User
from app.models.operations import Artifact, Event, Operation
from app.previews import Helm, helm

router = APIRouter(prefix="/api/v1/operations")
writers = ("operator", "admin")
log = logging.getLogger(__name__)


class Command(Form):
    key: UUID
    confirmed: Literal[True]


class Submit(Command):
    inputs: Helm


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
    if target == "checks/local":
        record(db, job, actor.id, "queued", "Local verification requested")
    else:
        record(
            db, job, actor.id, "pending", "Independent administrator review required"
        )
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


class Dispatch(Command):
    sha: str


@router.get("/dispatch")
def dispatch_preview(actor: Actor):
    require(actor, writers)
    return dispatch.preview()


@router.post("/dispatch")
def request_dispatch(data: Dispatch, actor: Actor, db: DB):
    require(actor, writers)
    payload = {"sha": data.sha, "ref": "main", "workflow": "verify.yml"}
    if not db.get(Operation, str(data.key)):
        capability = dispatch.preview()
        if capability["reason"]:
            raise HTTPException(424, capability["reason"])
        if data.sha != capability["sha"]:
            raise HTTPException(
                409, "The main branch changed. Refresh and review again."
            )
    return submit(db, actor, data.key, "github/verify", payload)


class Release(Command):
    change: rollout.Change
    generation: int
    uid: UUID


@router.get("/release")
def release_status(actor: Actor):
    require(actor, writers)
    try:
        with rollout.client() as session:
            obj = rollout.read(session)
            return {
                **rollout.state(obj),
                "ready": rollout.ready(obj),
                "current": rollout.CURRENT,
                "previous": rollout.PREVIOUS,
            }
    except ValueError as exc:
        raise HTTPException(424, str(exc)) from None


@router.post("/release/preview")
def release_preview(change: rollout.Change, actor: Actor):
    require(actor, writers)
    try:
        with rollout.client() as session:
            return rollout.plan(rollout.read(session), change)
    except ValueError as exc:
        raise HTTPException(409, str(exc)) from None


@router.post("/release")
def release_request(data: Release, actor: Actor, db: DB):
    require(actor, writers)
    previous = db.get(Operation, str(data.key))
    if previous:
        if (
            previous.requester == actor.id
            and previous.target == "rehearsal/web"
            and previous.payload["action"] == data.change.action
            and previous.payload["before"]["uid"] == str(data.uid)
            and previous.payload["before"]["generation"] == data.generation
            and data.change.replicas
            == (
                previous.payload["after"]["replicas"]
                if data.change.action == "scale"
                else None
            )
        ):
            return {"id": previous.id}
        raise HTTPException(409, "Request key already used.")
    plan = release_preview(data.change, actor)
    if (
        plan["before"]["uid"] != str(data.uid)
        or plan["before"]["generation"] != data.generation
    ):
        raise HTTPException(409, "Deployment changed. Refresh and preview again.")
    return submit(db, actor, data.key, "rehearsal/web", plan)


class RecoveryRequest(Command):
    archive: UUID | None = None
    fingerprint: str


@router.get("/recovery")
def recovery_status(actor: Actor):
    require(actor, writers)
    try:
        return {"archives": recovery.recent(), "reason": None}
    except ValueError:
        return {
            "archives": [],
            "reason": "The separate recovery database is disabled or unreachable. Check its role, schema and local connection.",
        }


@router.get("/recovery/preview")
def recovery_preview(actor: Actor, db: DB, archive: UUID | None = None):
    require(actor, writers)
    try:
        return recovery.preview(db, archive)
    except ValueError:
        raise HTTPException(
            424, "Check the recovery database, archive and size limits."
        ) from None


@router.post("/recovery")
def request_recovery(data: RecoveryRequest, actor: Actor, db: DB):
    require(actor, writers)
    prior = db.get(Operation, str(data.key))
    if prior:
        if (
            prior.requester == actor.id
            and prior.target == "incident-recovery"
            and prior.payload["fingerprint"] == data.fingerprint
            and prior.payload.get("archive")
            == (str(data.archive) if data.archive else None)
        ):
            return {"id": prior.id}
        raise HTTPException(409, "Request key already used.")
    plan = recovery_preview(actor, db, data.archive)
    if plan["fingerprint"] != data.fingerprint:
        raise HTTPException(409, "Source changed. Preview again.")
    return submit(db, actor, data.key, "incident-recovery", plan)


class Pipeline(Command):
    template: Literal["all", "security", "chart"] = "all"


def templates():
    steps = list(checks.STEPS)
    return {"all": steps, "security": steps[:2], "chart": steps[2:]}


@router.get("/checks")
def check_preview(actor: Actor):
    require(actor, writers)
    return {
        "steps": list(checks.STEPS),
        "templates": templates(),
        "reason": checks.unavailable(),
    }


@router.post("/checks")
def run_checks(data: Pipeline, actor: Actor, db: DB):
    require(actor, writers)
    if reason := checks.unavailable():
        raise HTTPException(424, reason)
    return submit(
        db, actor, data.key, "checks/local", {"steps": templates()[data.template]}
    )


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


def snapshot(request, offset):
    with SessionLocal() as db:
        return jsonable_encoder(history(current(request, db), db, offset))


@router.get("/stream")
def stream(request: Request, actor: Actor, db: DB, offset: int = Query(0, ge=0)):
    require(actor, writers)
    db.close()

    async def updates():
        last = None
        for _ in range(40):
            try:
                rows = await run_in_threadpool(snapshot, request, offset)
            except (SQLAlchemyError, HTTPException):
                break
            if rows != last:
                yield f"data: {json.dumps(rows)}\n\n"
                last = rows
            if not any(row["state"] in ("queued", "running") for row in rows):
                break
            await asyncio.sleep(0.5)
        yield "event: finished\ndata: {}\n\n"

    return StreamingResponse(
        updates(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )


@router.post("/{key}/decision")
def decide(key: UUID, data: Decision, actor: Actor, db: DB):
    require(actor, writers)
    job = db.get(Operation, str(key), with_for_update=True)
    if not job or (actor.role != "admin" and job.requester != actor.id):
        raise HTTPException(404)
    if data.action == "cancel":
        if job.state not in ("queued", "pending") and not (
            job.target == "checks/local" and job.state == "running"
        ):
            raise HTTPException(409, "Already executing or completed.")
        record(db, job, actor.id, "cancelled", "Cancelled by user")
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


@router.get("/{key}/patch")
def download_patch(key: UUID, actor: Actor, db: DB):
    values = artifact(key, actor, db)
    job = db.get(Operation, str(key))
    if not job or not job.target.startswith("helm/"):
        raise HTTPException(404)
    return PlainTextResponse(gitops.patch(values))


def execute(db, job, requester):
    if job.target == "incident-recovery":
        return recovery.execute(db, job)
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


def verify_local(key):
    # Checks have no side effects. Each completed stage commits separately so
    # cancellation and role revocation are observed before starting another.
    with SessionLocal.begin() as db:
        initial = db.get(Operation, key, with_for_update=True)
        if not initial or initial.state != "running":
            return
        selected = initial.payload.get("steps")
        if not isinstance(selected, list) or selected not in templates().values():
            record(
                db, initial, initial.requester, "blocked", "Pipeline template changed"
            )
            return
    for step in selected:
        with SessionLocal.begin() as db:
            job = db.get(Operation, key, with_for_update=True)
            if not job or job.state != "running":
                return
            actor = db.get(User, job.requester)
            if (
                not actor
                or not actor.is_active
                or actor.role not in writers
                or job.payload != {"steps": selected}
                or checks.unavailable()
            ):
                record(
                    db,
                    job,
                    job.requester,
                    "blocked",
                    "Runner, inputs or permissions changed",
                )
                return
            record(db, job, actor.id, "running", f"Started {step}")
        status = checks.run_step(step)
        with SessionLocal.begin() as db:
            job = db.get(Operation, key, with_for_update=True)
            if not job or job.state != "running":
                return
            if status != "passed":
                record(db, job, job.requester, "failed", f"{step}: {status}")
                return
            record(db, job, job.requester, "running", f"{step}: passed")
    with SessionLocal.begin() as db:
        job = db.get(Operation, key, with_for_update=True)
        if job and job.state == "running":
            record(db, job, job.requester, "succeeded", "All local checks passed")


def observe_release(key):
    # No database transaction or mutation authority is held while waiting.
    with SessionLocal() as db:
        job = db.get(Operation, key)
        if not job or job.state != "running":
            return
    outcome = "failed"
    message = (
        "Rollout unverified. Inspect the rehearsal Deployment before another change."
    )
    try:
        with rollout.client() as session:
            deadline = time.monotonic() + 80
            while time.monotonic() < deadline:
                obj = rollout.read(session)
                if not rollout.applied(obj, job):
                    break
                if rollout.ready(obj):
                    outcome = "succeeded"
                    message = "Verified image, generation and available replica count in opshub-rehearsal."
                    break
                time.sleep(1)
    except (ValueError, KeyError, TypeError):
        pass
    with SessionLocal.begin() as db:
        job = db.get(Operation, key, with_for_update=True)
        if job and job.state == "running":
            record(db, job, job.requester, outcome, message)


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
        if job.target == "github/verify" and job.state == "running":
            record(
                db,
                job,
                job.requester,
                "blocked",
                "Interrupted dispatch. Check GitHub before submitting another request.",
            )
            return True
        key = job.id
        local = job.target == "checks/local"
        record(db, job, job.requester, "running", "Worker claimed request")
    observe = False
    if local:
        verify_local(key)
        return True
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
        elif job.target == "github/verify":
            run_id = dispatch.execute(job.payload)
            if run_id:
                record(
                    db,
                    job,
                    owner.id,
                    "succeeded",
                    f"Confirmed dispatch of Verify #{run_id}. Check GitHub for its result.",
                )
            else:
                record(
                    db,
                    job,
                    owner.id,
                    "blocked",
                    "Dispatch unconfirmed. Inspect GitHub before another request. No automatic retry.",
                )
        elif job.target == "rehearsal/web":
            try:
                rollout.start(job)
            except (ValueError, KeyError, TypeError):
                record(
                    db,
                    job,
                    owner.id,
                    "failed",
                    "Release not confirmed. Check generation, session and actual state before retrying.",
                )
            else:
                record(
                    db,
                    job,
                    owner.id,
                    "running",
                    "Waiting for the Deployment controller to report availability",
                )
                observe = True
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
                    "Execution or verification failed. Check the recovery target before retrying."
                    if job.target == "incident-recovery"
                    else "Execution or verification failed. Changes rolled back.",
                )
            else:
                record(db, job, owner.id, "succeeded", result)
    if observe:
        observe_release(key)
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
