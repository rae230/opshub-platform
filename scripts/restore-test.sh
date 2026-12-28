#!/usr/bin/env bash
# Only disposable clusters and synthetic identities. Never read development records.
set -eo pipefail
cd backend
. .venv/bin/activate
umask 077
drill=$(mktemp -d)
vault=$(mktemp -d)
trap 'rm -f "$drill/backup.dump" "$drill/checksum" "$drill/key" "$vault/backup.gpg"; rmdir "$drill" "$vault"' EXIT
openssl rand -hex 32 >"$drill/key"
export DRILL_PASSWORD=$(openssl rand -hex 32)
export PYTHONOPTIMIZE=0
(
  . ../scripts/test-db.sh
  alembic upgrade head
  pytest -q tests/restore_drill.py::test_seed
  docker exec "$test_id" pg_dump -U runner -Fc --exclude-table-data=public.logins opshub_test >"$drill/backup.dump"
  (cd "$drill"; sha256sum backup.dump >checksum)
  bash ../scripts/portable-dump.sh seal "$drill/backup.dump" "$vault/backup.gpg" "$drill/key"
  rm "$drill/backup.dump"
  docker stop "$test_id" >/dev/null
  trap - EXIT
  remaining=$(docker ps -aq --filter "id=$test_id")
  test -z "$remaining"
)
echo "Source stopped. Starting independent recovery."
SECONDS=0
(
  . ../scripts/test-db.sh
  bash ../scripts/portable-dump.sh open "$vault/backup.gpg" "$drill/backup.dump" "$drill/key"
  (cd "$drill"; sha256sum -c checksum)
  docker exec -i "$test_id" pg_restore -U runner -d opshub_test --no-owner --no-acl --single-transaction --exit-on-error <"$drill/backup.dump"
  alembic check
  export RUNTIME_PASSWORD=$(openssl rand -hex 32)
  python -c 'import os; from app.runtime_role import create_role; create_role(os.environ["RUNTIME_PASSWORD"])'
  pytest -q tests/restore_drill.py::test_recovered
)
echo "Independent restore and verification completed in ${SECONDS}s including target setup and cleanup"
