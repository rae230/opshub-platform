"""Read-only diagnostics scoped to the authenticated request's worker."""

import httpx
from fastapi import APIRouter
from sqlalchemy import text

from app.auth import DB, Actor, require
from app.core.config import settings
from app.telemetry import duration

router = APIRouter(prefix="/api/v1")


def ready_replicas():
    try:
        with httpx.Client(trust_env=False, timeout=1, follow_redirects=False) as client:
            result = (
                client.get("http://router:8404/ready-count")
                .raise_for_status()
                .text.strip()
            )
        return int(result) if result in {"0", "1", "2"} else None
    except httpx.HTTPError:
        return None


@router.get("/services")
def services(actor: Actor, db: DB):
    major = db.scalar(text("SELECT current_setting('server_version_num')::int / 10000"))
    db.close()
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
        **({"ready_replicas": ready_replicas()} if settings.TEAM_ROUTER else {}),
        "postgres_major": major,
        "requests": requests,
        "server_errors": errors,
        "mean_ms": round(1000 * seconds / requests, 2) if requests else None,
    }


@router.get("/database")
def database(actor: Actor, db: DB):
    require(actor)
    row = (
        db.execute(
            text("""
        SELECT pg_database_size(current_database()) AS bytes,
               pg_is_in_recovery() AS recovering,
               current_setting('transaction_read_only') = 'on' AS read_only,
               numbackends AS connections,
               deadlocks,
               stats_reset
        FROM pg_stat_database WHERE datname = current_database()
    """)
        )
        .mappings()
        .one()
    )
    result = dict(row)
    if settings.POSTGRES_ALTERNATE_HOST:
        driver = db.connection().connection.driver_connection
        if driver is None:
            return {**result, "endpoint": "unknown"}
        info = driver.info
        endpoint = (info.host.lower(), int(info.port))
        if endpoint == (
            settings.POSTGRES_ALTERNATE_HOST.lower(),
            settings.POSTGRES_ALTERNATE_PORT,
        ):
            result["endpoint"] = "alternate"
        elif endpoint == (settings.POSTGRES_HOST.lower(), settings.POSTGRES_PORT):
            result["endpoint"] = "preferred"
        else:
            result["endpoint"] = "unknown"
    return result
