#!/usr/bin/env bash
set -Eeo pipefail
phase=setup
trap 'echo "::error::Compose smoke failed during $phase at line $LINENO" >&2' ERR
if [[ $(node -v) != "v$(cat .nvmrc)" ]]; then . scripts/node.sh; fi
export LD_LIBRARY_PATH="$PWD/.tools/browser/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
cd backend
. .venv/bin/activate
export COMPOSE_PROJECT_NAME=opshubsmoke$(openssl rand -hex 5)
export POSTGRES_USER=runner POSTGRES_DB=opshub_test POSTGRES_HOST=127.0.0.1
export POSTGRES_PASSWORD=$(openssl rand -hex 32) JWT_SECRET=$(openssl rand -hex 48) TEST_LOGIN=$(openssl rand -hex 24)
export RUNTIME_PASSWORD=pending
overrides=()
mode=--build
if [[ ${1:-} == --release ]]; then
  test "${EXPORT_CI_IMAGES:-0}" != 1
  overrides=(-f release.yaml)
  mode=--no-build
  export LEGACY_RELEASE=1
elif [[ $# != 0 ]]; then
  exit 2
fi
compose(){ docker compose -f docker-compose.yml -f stack.yaml -f hardened-db.yaml -f smoke.yaml "${overrides[@]}" "$@"; }
phase=configuration
docker compose version
compose config --quiet
compose config --images | grep -Fx opshub-postgres:hardened
phase=database-build
trap 'compose down' EXIT
docker build -q -t opshub-postgres:hardened ../database
phase=database-start
compose up -d --wait db
phase=migration
export POSTGRES_PORT=$(compose port db 5432 | cut -d: -f2)
export RUNTIME_PASSWORD=""
alembic upgrade head
export PYTHONPATH=$PWD
temp=$(mktemp -d)
trap 'rm -f "$temp/.env"; rmdir "$temp"; compose down' EXIT
(cd "$temp"; install -m 600 /dev/null .env; python -m app.runtime_role)
export RUNTIME_PASSWORD=$(cut -d= -f2 "$temp/.env" | tail -1)
python - <<'PY'
import os
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch('builtins.input',side_effect=['Lead','lead@example.org']), patch('app.bootstrap.getpass',return_value=os.environ['TEST_LOGIN']):
 bootstrap()
PY
phase=application-start
compose up "$mode" --wait -d
phase=browser
(cd ../frontend; STACK_URL=http://127.0.0.1:18080 npm test)
phase=image-export
if [[ ${EXPORT_CI_IMAGES:-} == 1 ]]; then
  for part in api web; do
    docker tag "$(compose images -q "$part")" "opshub-$part:ci"
  done
fi
phase=persistence
compose restart api
compose up --no-recreate --wait -d
python - <<'PY'
from app.db.database import engine
with engine.connect() as conn:
 assert conn.exec_driver_sql("select count(*) from incidents where status='investigating'").scalar_one()==1
 print('Incident retained after API restart')
PY
