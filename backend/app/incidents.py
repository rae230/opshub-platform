from typing import Annotated, Literal

from fastapi import HTTPException, Query
from pydantic import Field
from sqlalchemy import func, select

from app import sla
from app.auth import DB, Actor, Form, require, router
from app.models import User
from app.models.operations import Event, Incident

Level = Annotated[int, Field(ge=1, le=4, strict=True)]
State = Literal["open", "investigating", "resolved", "archived"]
transitions = {
    "open": ["investigating"],
    "investigating": ["resolved"],
    "resolved": ["open", "archived"],
    "archived": [],
}


class Ticket(Form):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(max_length=5000)
    severity: Level
    priority: Level
    assignee: Annotated[int, Field(strict=True, gt=0)] | None = None


class Edit(Ticket):
    status: State


def get(db, i, lock=False):
    item = db.get(Incident, i, with_for_update=lock)
    if not item:
        raise HTTPException(404)
    return item


def validate(actor, db, data):
    require(actor, ("operator", "admin"))
    if data.assignee is not None:
        user = db.get(User, data.assignee)
        if not user or not user.is_active:
            raise HTTPException(422, "Invalid assignee")


def save(actor, db, item, action):
    db.add(item)
    db.flush()
    db.add(Event(actor=actor.id, incident_id=item.id, action=action))
    db.commit()
    db.refresh(item)
    return item


@router.post("/incidents", status_code=201)
def create(data: Ticket, actor: Actor, db: DB):
    validate(actor, db, data)
    return save(actor, db, Incident(**data.model_dump()), "created")


@router.get("/incidents")
def listing(
    actor: Actor,
    db: DB,
    q: str = Query("", max_length=100),
    status: State | None = None,
    severity: int | None = Query(None, ge=1, le=4),
    service_level: Literal["on_track", "at_risk", "overdue", "met", "missed", "unknown"]
    | None = None,
    assignment: Literal["mine", "unassigned"] | None = None,
    offset: int = Query(0, ge=0),
    limit: int = Query(25, ge=1, le=100),
):
    stmt = sla.records.where(Incident.title.icontains(q, autoescape=True))
    if service_level:
        stmt = stmt.where(sla.state == service_level)
    if assignment == "mine":
        stmt = stmt.where(Incident.assignee == actor.id)
    elif assignment == "unassigned":
        stmt = stmt.where(Incident.assignee.is_(None))
    if status:
        stmt = stmt.where(Incident.status == status)
    if severity is not None:
        stmt = stmt.where(Incident.severity == severity)
    return [
        sla.present(item, level)
        for item, level in db.execute(
            stmt.order_by(Incident.id.desc()).offset(offset).limit(limit)
        )
    ]


@router.get("/incidents/analytics")
def analytics(actor: Actor, db: DB):
    return sla.report(db)


@router.get("/incidents/summary")
def summary(actor: Actor, db: DB):
    counts = db.execute(select(Incident.status, func.count()).group_by(Incident.status))
    return {state: count for state, count in counts}


class Comment(Form):
    text: str = Field(min_length=1, max_length=2000)


@router.post("/incidents/{i}/comments", status_code=201)
def comment(i: int, data: Comment, actor: Actor, db: DB):
    require(actor, ("operator", "admin"))
    item = get(db, i, True)
    if item.status == "archived":
        raise HTTPException(409, "Archived incidents are read-only")
    entry = Event(incident_id=i, actor=actor.id, action="Comment: " + data.text)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return entry


@router.get("/incidents/{i}")
def detail(i: int, actor: Actor, db: DB):
    row = db.execute(sla.records.where(Incident.id == i)).one_or_none()
    if not row:
        raise HTTPException(404)
    return {
        "incident": sla.present(*row),
        "timeline": db.scalars(
            select(Event).where(Event.incident_id == i).order_by(Event.id)
        ).all(),
    }


@router.put("/incidents/{i}")
def update(i: int, data: Edit, actor: Actor, db: DB):
    validate(actor, db, data)
    item = get(db, i, True)
    if item.status == "archived" or (
        data.status != item.status and data.status not in transitions[item.status]
    ):
        raise HTTPException(409, "Invalid transition")
    changes = []
    for k, v in data.model_dump().items():
        old = getattr(item, k)
        if old != v:
            changes.append(k if k in ("title", "description") else f"{k}: {old} -> {v}")
            setattr(item, k, v)
    if not changes:
        raise HTTPException(409, "No changes")
    return save(actor, db, item, ", ".join(changes))


@router.get("/audit")
def audit(actor: Actor, db: DB, offset: int = Query(0, ge=0)):
    require(actor)
    return db.scalars(
        select(Event).order_by(Event.id.desc()).offset(offset).limit(100)
    ).all()
