"""Resolution service levels, derived without rewriting existing incident history."""

from datetime import timedelta

from sqlalchemy import case, func, select

from app.core.config import settings
from app.models.operations import Event, Incident

targets = dict(enumerate(settings.SLA_HOURS, start=1))
# The transition is the last field emitted by Edit. Never trust user comments.
transition = "status: investigating -> resolved"
resolutions = (
    select(Event.incident_id, func.max(Event.created_at).label("resolved"))
    .where(
        ~Event.action.startswith("Comment:"),
        (Event.action == transition) | Event.action.endswith(", " + transition),
    )
    .group_by(Event.incident_id)
    .subquery()
)

active = Incident.status.in_(["open", "investigating"])
ended = case((active, func.now()), else_=resolutions.c.resolved)
hours = case(targets, value=Incident.severity)
elapsed = func.extract("epoch", ended - Incident.created_at)
duration = hours * 3600
state = case(
    (elapsed.is_(None), "unknown"),
    (elapsed > duration, case((active, "overdue"), else_="missed")),
    (~active, "met"),
    (elapsed >= duration * 0.8, "at_risk"),
    else_="on_track",
)
records = select(Incident, state.label("sla")).outerjoin(
    resolutions, Incident.id == resolutions.c.incident_id
)


def present(item, level):
    return {
        **{
            column.name: getattr(item, column.name)
            for column in Incident.__table__.columns
        },
        "sla": level,
        "due_at": item.created_at + timedelta(hours=targets[item.severity]),
    }


def report(db):
    rows = db.execute(
        select(
            state,
            func.count(),
            func.avg(elapsed),
            Incident.severity,
            func.count().filter(active, Incident.assignee.is_(None)),
        )
        .select_from(Incident)
        .outerjoin(resolutions, Incident.id == resolutions.c.incident_id)
        .group_by(state, Incident.severity)
    )
    counts: dict[str, int] = {}
    seconds = 0.0
    breakdown = {severity: {"unassigned": 0} for severity in targets}
    for level, count, average, severity, unassigned in rows:
        counts[level] = counts.get(level, 0) + count
        breakdown[severity][level] = count
        breakdown[severity]["unassigned"] += unassigned
        if level in ("met", "missed"):
            seconds += float(average) * count
    completed = counts.get("met", 0) + counts.get("missed", 0)
    return {
        "counts": counts,
        "by_severity": breakdown,
        "targets": targets,
        "completed": completed,
        "compliance": round(100 * counts.get("met", 0) / completed, 1)
        if completed
        else None,
        "mean_seconds": round(seconds / completed) if completed else None,
    }
