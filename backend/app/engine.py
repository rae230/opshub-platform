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
from uuid import UUID, uuid5

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import PlainTextResponse, StreamingResponse
from pydantic import Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app import checks, dispatch, gitops, recovery, reviews, rollout, transfers
from app.auth import DB, Actor, Form, current, require
from app.db.database import SessionLocal
from app.models import User
from app.models.operations import Artifact, Event, Operation
from app.previews import Helm, Monitor, helm, monitor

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


class ArchiveSchedule(Command):
    first: datetime
    hour: int = Field(strict=True, ge=0, le=23)
    frequency: Literal["daily", "weekly"]


@router.post("/schedule")
def schedule(data: ArchiveSchedule, actor: Actor, db: DB):
    require(actor, writers)
    prior = db.get(Operation, str(data.key))
    if prior:
        if (
            prior.requester == actor.id
            and prior.target == "backup/schedule"
            and prior.payload["slots_utc"][0] == data.first.isoformat()
            and prior.payload["hour"] == data.hour
            and prior.payload["frequency"] == data.frequency
        ):
            return {"id": prior.id}
        raise HTTPException(409, "Request key already used.")
    recovery_preview(actor, db)
    if db.scalar(
        select(Operation.id).where(
            Operation.target == "backup/schedule", Operation.state == "scheduled"
        )
    ):
        raise HTTPException(409, "Cancel the existing backup schedule first.")
    now = datetime.now(UTC)
    first = now.replace(hour=data.hour, minute=0, second=0, microsecond=0)
    if first <= now:
        first += timedelta(days=1)
    if first != data.first:
        raise HTTPException(
            409, "Start time changed. Refresh the schedule before confirming."
        )
    interval = timedelta(days=1 if data.frequency == "daily" else 7)
    return submit(
        db,
        actor,
        data.key,
        "backup/schedule",
        {
            "action": "Automatically archive current incidents and timeline entries",
            "hour": data.hour,
            "frequency": data.frequency,
            "slots_utc": [(first + i * interval).isoformat() for i in range(4)],
        },
    )


def completed_slots(job: Operation) -> int:
    return sum(
        1 for event in job.history if event["message"].startswith("Archive slot ")
    )


def run_schedule(now: datetime):
    with SessionLocal.begin() as db:
        job = db.scalar(
            select(Operation)
            .where(
                Operation.target == "backup/schedule", Operation.state == "scheduled"
            )
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not job:
            return
        slots = [datetime.fromisoformat(t) for t in job.payload["slots_utc"]]
        completed = completed_slots(job)
        if completed >= len(slots) or now < slots[completed]:
            return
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
        admin = people.get(job.reviewer) if job.reviewer is not None else None
        if not (
            owner
            and owner.is_active
            and owner.role in writers
            and admin
            and admin.is_active
            and admin.role == "admin"
            and owner.id != admin.id
        ):
            record(db, job, job.requester, "blocked", "Schedule permissions changed")
            return
        slot = slots[completed]
        if now >= slot + timedelta(hours=1):
            record(
                db,
                job,
                owner.id,
                "blocked",
                "Missed backup window. Review a new schedule.",
            )
            return
        key = uuid5(UUID(job.id), slot.isoformat())
        try:
            with db.begin_nested():
                result = recovery.scheduled_archive(db, key)
        except (ValueError, SQLAlchemyError):
            record(
                db,
                job,
                owner.id,
                "failed",
                "Scheduled archive unconfirmed. Inspect recovery before rescheduling.",
            )
            return
        state = "succeeded" if completed + 1 == len(slots) else "scheduled"
        record(
            db,
            job,
            owner.id,
            state,
            f"Archive slot {completed + 1} verified · {key} · {result['incidents']} incidents · {result['events']} entries",
        )


class RecoveryRequest(Command):
    archive: UUID | None = None
    fingerprint: str


class TransferInput(Form):
    action: Literal["send", "fetch"]
    receipt: str | None = Field(default=None, pattern=transfers.RECEIPT)


class TransferPlan(TransferInput):
    team: str = Field(pattern=r"^[a-z][a-z0-9]{0,23}$")
    destination: str = Field(pattern=r"^[a-f0-9]{64}$")
    key_generation: str = Field(pattern=r"^[a-f0-9]{64}$")
    sha256: str | None = Field(default=None, pattern=r"^[a-f0-9]{64}$")
    bytes: int | None = Field(default=None, gt=0, strict=True)


class TransferCommand(TransferInput, Command):
    plan: TransferPlan


@router.post("/share/preview")
def share_preview(data: TransferInput, actor: Actor):
    require(actor, writers)
    if (data.action == "fetch") != (data.receipt is not None):
        raise HTTPException(422, "Only retrieval requires a receipt")
    try:
        return transfers.invoke(data.action, data.receipt)
    except ValueError:
        raise HTTPException(
            424,
            "Check the mounted share, private key file and staged dump on the API host.",
        ) from None


@router.post("/share")
def request_transfer(data: TransferCommand, actor: Actor, db: DB):
    require(actor, writers)
    expected = data.plan.model_dump(exclude_none=True)
    prior = db.get(Operation, str(data.key))
    if prior:
        if (
            prior.requester == actor.id
            and prior.target == "backup/share"
            and prior.payload == expected
            and prior.payload.get("action") == data.action
            and prior.payload.get("receipt") == data.receipt
        ):
            return {"id": prior.id}
        raise HTTPException(409, "Request key already used.")
    plan = share_preview(data, actor)
    if plan != expected:
        raise HTTPException(409, "Backup or destination changed. Preview again.")
    return submit(db, actor, data.key, "backup/share", plan)


@router.get("/recovery")
def recovery_status(actor: Actor, db: DB):
    require(actor, writers)
    job = db.scalar(
        select(Operation)
        .where(
            Operation.target == "backup/schedule",
            Operation.state.in_(
                ["scheduled", "blocked", "failed", "cancelled", "succeeded"]
            ),
        )
        .order_by((Operation.state == "scheduled").desc(), Operation.updated_at.desc())
        .limit(1)
    )
    schedule_info = None
    if job:
        completed = completed_slots(job)
        slots = job.payload["slots_utc"]
        schedule_info = {
            "state": job.state,
            "completed": completed,
            "total": len(slots),
            "next": slots[completed]
            if job.state == "scheduled" and completed < len(slots)
            else None,
        }
    db.close()
    try:
        return {
            "archives": recovery.recent(),
            "reason": None,
            "schedule": schedule_info,
            "share": transfers.settings.SHARE_TEAM if transfers.enabled() else None,
        }
    except ValueError:
        return {
            "archives": [],
            "schedule": schedule_info,
            "share": transfers.settings.SHARE_TEAM if transfers.enabled() else None,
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


class MonitorRequest(Command):
    inputs: Monitor


@router.post("/monitor")
def request_monitor(data: MonitorRequest, actor: Actor, db: DB):
    return submit(
        db,
        actor,
        data.key,
        "monitor/" + data.inputs.environment,
        {"inputs": data.inputs.model_dump(), "manifest": monitor(data.inputs, actor)},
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
        if job.state not in ("queued", "pending", "scheduled") and not (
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
            if job.target == "backup/schedule":
                if db.scalar(
                    select(Operation.id).where(
                        Operation.target == job.target, Operation.state == "scheduled"
                    )
                ):
                    raise HTTPException(409, "An active schedule already exists.")
                if datetime.fromisoformat(job.payload["slots_utc"][0]) <= datetime.now(
                    UTC
                ):
                    raise HTTPException(
                        409,
                        "First backup time passed. Reject and request a new schedule.",
                    )
                record(
                    db,
                    job,
                    actor.id,
                    "scheduled",
                    "Approved four automatic incident backups",
                )
            else:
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


@router.get("/review-status")
def review_status(actor: Actor):
    require(actor)
    if not reviews.settings.lab_delivery:
        return {"reason": "Company repository connections are read-only."}
    if not reviews.enabled():
        return {
            "reason": "Missing REVIEW_TOKEN on the API host. Read-only access remains available."
        }
    try:
        with reviews.client() as session:
            session.get(f"{reviews.REPO}/commits/main").raise_for_status()
        return {"reason": None}
    except reviews.ERRORS:
        return {
            "reason": "Could not confirm repository access. Check token scope and connectivity."
        }


class ReviewRequest(Command):
    base: str


@router.get("/{key}/review")
def preview_review(key: UUID, actor: Actor, db: DB):
    values = artifact(key, actor, db)
    return reviews.preview(key, values)


@router.post("/{key}/review")
def request_review(key: UUID, data: ReviewRequest, actor: Actor, db: DB):
    values = artifact(key, actor, db)
    prior = db.get(Operation, str(data.key))
    if prior:
        if (
            prior.requester == actor.id
            and prior.target == "github/review"
            and prior.payload["artifact"] == str(key)
            and prior.payload["base"] == data.base
        ):
            return {"id": prior.id}
        raise HTTPException(409, "Request key already used.")
    payload = reviews.preview(key, values)
    if payload["base"] != data.base:
        raise HTTPException(409, "Main changed. Preview the diff again.")
    return submit(db, actor, data.key, "github/review", payload)


def execute(db, job, requester):
    if job.target == "backup/share":
        return transfers.execute(job)
    if job.target == "incident-recovery":
        return recovery.execute(db, job)
    values = job.payload
    if job.target.startswith("monitor/"):
        config = Monitor.model_validate(values["inputs"])
        if job.target != "monitor/" + config.environment:
            raise ValueError
        regenerated = {
            "inputs": config.model_dump(),
            "manifest": monitor(config, requester),
        }
    else:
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
    return "Approved configuration saved and read back. No deployment performed."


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
        if job.target == "backup/share" and job.state == "running":
            record(
                db,
                job,
                job.requester,
                "blocked",
                "Interrupted transfer. Inspect storage before resubmitting.",
            )
            return True
        if job.target in ("github/verify", "github/review") and job.state == "running":
            record(
                db,
                job,
                job.requester,
                "blocked",
                "Interrupted request. Inspect CI/CD Studio and Repository before resubmitting.",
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
        elif job.target == "github/review":
            item = db.get(Artifact, job.payload["artifact"])
            number = reviews.execute(job.payload, item.content) if item else None
            if number:
                record(
                    db,
                    job,
                    owner.id,
                    "succeeded",
                    f"Opened review #{number}. Track it in Repository.",
                )
            else:
                record(
                    db,
                    job,
                    owner.id,
                    "blocked",
                    "Review unconfirmed. Inspect Repository before retrying. No automatic retry.",
                )
        elif job.target == "github/verify":
            run_id = dispatch.execute(job.payload)
            if run_id:
                record(
                    db,
                    job,
                    owner.id,
                    "succeeded",
                    f"Confirmed dispatch of Verify #{run_id}. Inspect CI/CD Studio for its result.",
                )
            else:
                record(
                    db,
                    job,
                    owner.id,
                    "blocked",
                    "Dispatch unconfirmed. Inspect CI/CD Studio before another request. No automatic retry.",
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
                    if job.target in ("incident-recovery", "backup/share")
                    else "Execution or verification failed. Changes rolled back.",
                )
            else:
                record(db, job, owner.id, "succeeded", result)
    if observe:
        observe_release(key)
    return True


def consume(stop):
    next_tick = 0.0
    while not stop.is_set():
        try:
            if time.monotonic() >= next_tick:
                next_tick = time.monotonic() + 30
                run_schedule(datetime.now(UTC))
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
