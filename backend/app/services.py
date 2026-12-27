"""Read-only diagnostics scoped to the authenticated request's worker."""

from fastapi import APIRouter
from sqlalchemy import text

from app.auth import DB, Actor
from app.telemetry import duration

router = APIRouter(prefix="/api/v1")


@router.get("/services")
def services(actor: Actor, db: DB):
    major = db.scalar(text("SELECT current_setting('server_version_num')::int / 10000"))
    requests = errors = 0
    seconds = 0.0
    for metric in duration.collect():
        for sample in metric.samples:
            if not sample.labels.get("route", "").startswith("/api/v1/"):
                continue
            if sample.name == "opshub_http_seconds_count":
                requests += int(sample.value)
                if sample.labels["status"].startswith("5"):
                    errors += int(sample.value)
            elif sample.name == "opshub_http_seconds_sum":
                seconds += sample.value
    return {
        "postgres_major": major,
        "requests": requests,
        "server_errors": errors,
        "mean_ms": round(1000 * seconds / requests, 2) if requests else None,
    }
