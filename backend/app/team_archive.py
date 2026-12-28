"""One-time owner setup inside the team's private Compose network."""

import os
import sys

import psycopg
from psycopg import sql

from app.core.config import settings


def provision():
    password = settings.RECOVERY_PASSWORD
    if not settings.TEAM_ID or not password:
        raise SystemExit("Team recovery credentials required")
    with psycopg.connect(
        host="archive",
        dbname="opshub_recovery",
        user="archive_owner",
        password=os.environ["ARCHIVE_OWNER"],
        connect_timeout=5,
    ) as conn:
        if conn.execute(
            "SELECT 1 WHERE to_regnamespace('recovery') IS NOT NULL"
        ).fetchone():
            if conn.execute("SELECT team FROM recovery.workspace").fetchall() != [
                (settings.TEAM_ID,)
            ]:
                raise SystemExit("Unexpected team archive")
            return
        schema = sys.stdin.read()
        if "CREATE TABLE recovery.restores" not in schema:
            raise SystemExit("Missing recovery schema")
        conn.execute(
            sql.SQL("CREATE ROLE opshub_archiver LOGIN PASSWORD {}").format(
                sql.Literal(password.get_secret_value())
            )
        )
        # Keep role, schema and immutable workspace binding in one transaction.
        conn.execute(schema.split("BEGIN;", 1)[1].rsplit("COMMIT;", 1)[0])
        conn.execute("CREATE TABLE recovery.workspace(team text PRIMARY KEY)")
        conn.execute("INSERT INTO recovery.workspace VALUES (%s)", (settings.TEAM_ID,))
        conn.execute("GRANT SELECT ON recovery.workspace TO opshub_archiver")


if __name__ == "__main__":
    provision()
