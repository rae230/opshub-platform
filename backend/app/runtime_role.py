"""Provision a fresh local runtime role after migrations, refusing name collisions."""

import secrets
from pathlib import Path
from typing import cast

from psycopg import Connection, sql
from sqlalchemy import create_engine

from app.db.database import DATABASE_URL


def provision():
    secret = secrets.token_hex(32)
    env = Path(".env")
    if env.stat().st_mode & 0o077 or "RUNTIME_PASSWORD=" in env.read_text():
        raise SystemExit("Need private .env without prior runtime credentials")
    with (
        create_engine(DATABASE_URL).begin() as conn,
        cast(Connection, conn.connection.driver_connection).cursor() as cur,
    ):
        cur.execute(
            sql.SQL("CREATE ROLE opshub_runtime LOGIN PASSWORD {}").format(
                sql.Literal(secret)
            )
        )
        cur.execute("GRANT USAGE ON SCHEMA public TO opshub_runtime")
        cur.execute("GRANT SELECT,INSERT,UPDATE ON users,incidents TO opshub_runtime")
        cur.execute("GRANT SELECT,INSERT ON events TO opshub_runtime")
        cur.execute(
            "GRANT SELECT, INSERT, UPDATE(state, reviewer, history, updated_at) ON operations TO opshub_runtime"
        )
        cur.execute("GRANT SELECT, INSERT ON artifacts TO opshub_runtime")
        cur.execute("GRANT SELECT,INSERT,UPDATE,DELETE ON logins TO opshub_runtime")
        cur.execute(
            "GRANT USAGE ON SEQUENCE users_id_seq, incidents_id_seq, events_id_seq TO opshub_runtime"
        )
        with env.open("a") as file:
            file.write("\nRUNTIME_PASSWORD=" + secret + "\n")


if __name__ == "__main__":
    provision()
