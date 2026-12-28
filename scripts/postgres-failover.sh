#!/usr/bin/env bash
# Two disposable PostgreSQL containers only. The source is removed before promotion.
set -eo pipefail
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
network="opshub-drill-$(openssl rand -hex 8)"
standby=""
cleanup_drill() {
  if [[ -n $standby ]]; then docker stop "$standby" >/dev/null 2>&1 || true; fi
  docker stop "$test_id" >/dev/null 2>&1 || true
  docker network rm "$network" >/dev/null
}
docker network create "$network" >/dev/null
trap cleanup_drill EXIT
docker network connect --alias writer "$network" "$test_id"
alembic upgrade head
export DRILL_PASSWORD=$(openssl rand -hex 32)
export ROLE_SECRET=$(openssl rand -hex 32)
export PGPASSWORD=$(openssl rand -hex 32)
python - <<'PY'
import os
from psycopg import sql
from app.db.database import engine
from app.runtime_role import create_role
from app.core.security import hash_password
from sqlalchemy import text
if (engine.url.host, engine.url.database,engine.url.username)!=("127.0.0.1","opshub_test","runner"):
    raise SystemExit("Expected disposable database")
create_role(os.environ["ROLE_SECRET"])
with engine.begin() as conn:
    with conn.connection.driver_connection.cursor() as cur:
        cur.execute(sql.SQL("CREATE ROLE stream REPLICATION LOGIN PASSWORD {}").format(sql.Literal(os.environ["PGPASSWORD"])))
    conn.execute(text("INSERT INTO users(full_name,email,hashed_password,role,is_active) VALUES ('Drill','lead@example.org',:password,'admin',true)"),{"password":hash_password(os.environ["DRILL_PASSWORD"])})
PY
subnet=$(docker network inspect "$network" --format '{{(index .IPAM.Config 0).Subnet}}')
docker exec "$test_id" sh -ec 'printf "\nhost replication stream %s scram-sha-256\n" "$1" >> "$PGDATA/pg_hba.conf"; pg_ctl reload' sh "$subnet"
standby=$(docker run -d --rm --network "$network" --tmpfs /var/lib/postgresql/data:uid=70,gid=70,mode=0700 \
  --cap-drop ALL --security-opt no-new-privileges:true -e PGPASSWORD -p 127.0.0.1::5432 \
  --entrypoint sh opshub-postgres:hardened -ec '
    pg_basebackup -h writer -U stream -D "$PGDATA" -X stream -R -w
    exec postgres -D "$PGDATA" -c listen_addresses="*" -c synchronous_standby_names=""')
unset PGPASSWORD
export POSTGRES_ALTERNATE_HOST=127.0.0.1
POSTGRES_ALTERNATE_PORT=$(docker port "$standby" 5432/tcp | cut -d: -f2)
export POSTGRES_ALTERNATE_PORT
export RUNTIME_PASSWORD="$ROLE_SECRET"
export SOURCE_CONTAINER="$test_id" STANDBY_CONTAINER="$standby"
timeout 135s python -m tests.postgres_drill
