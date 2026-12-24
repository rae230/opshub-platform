#!/usr/bin/env bash
# Exercise pg_dump and recovery in a single temporary cluster without reading development records.
set -eo pipefail
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
alembic upgrade head
docker exec "$test_id" sh -ec '
  umask 077
  psql -v ON_ERROR_STOP=1 -U runner -d opshub_test -c "INSERT INTO incidents(title,description,severity,priority,status) VALUES (\$\$Fixture\$\$,\$\$Restore check\$\$,1,2,\$\$open\$\$)"
  pg_dump -U runner -Fc opshub_test > /tmp/drill.dump
  createdb -U runner recovered
  pg_restore --no-owner --no-acl --exit-on-error -U runner -d recovered /tmp/drill.dump
  test "$(psql -U runner -d recovered -Atc "select count(*) from incidents where severity=1")" = 1
  test "$(psql -U runner -d recovered -Atc "select version_num from alembic_version")" = 16b8fa6f65ae
  echo "Restored one incident and schema revision 16b8fa6f65ae"
'
