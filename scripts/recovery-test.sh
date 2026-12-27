# Source only after scripts/test-db.sh in the isolated test harness.
test "$POSTGRES_DB" = opshub_test && test "$POSTGRES_USER" = runner && test -n "$test_id" || exit 1
export RECOVERY_PORT="$POSTGRES_PORT"
export RECOVERY_PASSWORD=$(openssl rand -hex 32)
python - <<'PY'
import os
import psycopg
from psycopg import sql
from pathlib import Path
def connect(name):
    return psycopg.connect(dbname=name, user="runner", password=os.environ["POSTGRES_PASSWORD"],
        host="127.0.0.1",port=os.environ["POSTGRES_PORT"],autocommit=True)
with connect("opshub_test") as conn:
    conn.execute(sql.SQL("CREATE ROLE opshub_archiver LOGIN PASSWORD {}").format(sql.Literal(os.environ["RECOVERY_PASSWORD"])))
    conn.execute("CREATE DATABASE opshub_recovery")
with connect("opshub_recovery") as conn:
    conn.execute(Path("../database/recovery.sql").read_text())
PY
