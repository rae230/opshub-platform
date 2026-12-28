"""Append-only logical incident archives. Only counts and identifiers leave the API."""

import hashlib
import json
from contextlib import contextmanager
from uuid import UUID

import psycopg
from psycopg.types.json import Jsonb
from sqlalchemy import text

from app.core.config import settings

SOURCE = text("""
SELECT jsonb_build_object(
'incidents', (SELECT coalesce(jsonb_agg(i ORDER BY id),'[]') FROM
(SELECT id,title,description,severity,priority,status,assignee,created_at FROM incidents ORDER BY id LIMIT 5001) i),
'events', (SELECT coalesce(jsonb_agg(e ORDER BY id),'[]') FROM
(SELECT id,incident_id,actor,action,created_at FROM events WHERE incident_id IS NOT NULL ORDER BY id LIMIT 10001) e))
""")
READBACK = """
SELECT jsonb_build_object(
'incidents', (SELECT coalesce(jsonb_agg(to_jsonb(i)-'restore' ORDER BY id),'[]') FROM recovery.incidents i WHERE restore=%s),
'events', (SELECT coalesce(jsonb_agg(to_jsonb(e)-'restore' ORDER BY id),'[]') FROM recovery.events e WHERE restore=%s))
"""


@contextmanager
def archive_db():
    password = settings.RECOVERY_PASSWORD
    if not password or (
        not settings.TEAM_ID and settings.POSTGRES_DB == "opshub_recovery"
    ):
        raise ValueError("Recovery is not configured")
    try:
        with psycopg.connect(
            host="archive" if settings.TEAM_ID else "127.0.0.1",
            port=settings.RECOVERY_PORT,
            dbname="opshub_recovery",
            user="opshub_archiver",
            password=password.get_secret_value(),
            connect_timeout=3,
            options="-c timezone=UTC -c statement_timeout=10000 -c search_path=pg_catalog",
        ) as conn:
            if settings.TEAM_ID and conn.execute(
                "SELECT team FROM recovery.workspace"
            ).fetchall() != [(settings.TEAM_ID,)]:
                raise ValueError("Team archive mismatch")
            yield conn
    except psycopg.Error:
        raise ValueError("Recovery database unavailable") from None


def metadata(document):
    counts = {name: len(document[name]) for name in ("incidents", "events")}
    if counts["incidents"] > 5000 or counts["events"] > 10000:
        raise ValueError("Archive exceeds local limits")
    digest = hashlib.sha256(json.dumps(document, sort_keys=True).encode()).hexdigest()
    return {**counts, "fingerprint": digest}


def capture(db):
    db.execute(text("SET LOCAL TIME ZONE 'UTC'"))
    return db.scalar(SOURCE)


def recent():
    with archive_db() as conn:
        rows = conn.execute("""SELECT id,captured,jsonb_array_length(document->'incidents'),
            jsonb_array_length(document->'events'),
            (SELECT count(*) FROM recovery.restores r WHERE r.archive=a.id)
            FROM recovery.archives a ORDER BY captured DESC LIMIT 25""")
        return [
            {
                "id": row[0],
                "captured": row[1],
                "incidents": row[2],
                "events": row[3],
                "restores": row[4],
            }
            for row in rows
        ]


def fetch(conn, key):
    row = conn.execute(
        "SELECT document FROM recovery.archives WHERE id=%s", (key,)
    ).fetchone()
    return row[0] if row else None


def preview(db, archive: UUID | None):
    with archive_db() as conn:
        if archive is None:
            return {"action": "backup", **metadata(capture(db))}
        doc = fetch(conn, archive)
        if not doc:
            raise ValueError("Archive missing")
        return {"action": "restore", "archive": str(archive), **metadata(doc)}


def execute(db, job):
    # Reconcile a previous remote commit by operation UUID before repeating.
    key = UUID(job.id)
    with archive_db() as conn:
        if job.payload["action"] == "backup":
            document = fetch(conn, key)
            if document is None:
                document = capture(db)
                if job.payload != {"action": "backup", **metadata(document)}:
                    raise ValueError("Source changed")
                conn.execute(
                    "INSERT INTO recovery.archives(id,document) VALUES(%s,%s)",
                    (key, Jsonb(document)),
                )
            if job.payload != {"action": "backup", **metadata(fetch(conn, key))}:
                raise ValueError("Verification failed")
            return "Incident archive verified in recovery database"
        archive = UUID(job.payload["archive"])
        document = fetch(conn, archive)
        if not document or job.payload != {
            "action": "restore",
            "archive": str(archive),
            **metadata(document),
        }:
            raise ValueError("Archive changed")
        row = conn.execute(
            "SELECT archive FROM recovery.restores WHERE id=%s", (key,)
        ).fetchone()
        if row and row[0] != archive:
            raise ValueError("Mismatched restore")
        if not row:
            conn.execute(
                "INSERT INTO recovery.restores(id,archive) VALUES(%s,%s)",
                (key, archive),
            )
            conn.execute(
                """INSERT INTO recovery.incidents
                SELECT %s,id,title,description,severity,priority,status,assignee,created_at
                FROM jsonb_to_recordset(%s) AS x(id integer,title text,description text,severity integer,
                priority integer,status text,assignee integer,created_at timestamptz)""",
                (key, Jsonb(document["incidents"])),
            )
            conn.execute(
                """INSERT INTO recovery.events
                SELECT %s,id,incident_id,actor,action,created_at
                FROM jsonb_to_recordset(%s) AS x(id integer,incident_id integer,actor integer,action text,created_at timestamptz)""",
                (key, Jsonb(document["events"])),
            )
        restored = conn.execute(READBACK, (key, key)).fetchone()
        if not restored or restored[0] != document:
            raise ValueError("Restore mismatch")
        return "Restored and compared every incident and timeline entry in isolation"


def scheduled_archive(db, key: UUID):
    """A pre-approved occurrence always reconciles to the same archive ID."""
    with archive_db() as conn:
        doc = fetch(conn, key)
        if doc is None:
            doc = capture(db)
            metadata(doc)
            conn.execute(
                "INSERT INTO recovery.archives(id,document) VALUES(%s,%s)",
                (key, Jsonb(doc)),
            )
        if fetch(conn, key) != doc:
            raise ValueError("Scheduled archive verification failed")
        return metadata(doc)
