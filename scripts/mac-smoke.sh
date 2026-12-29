#!/usr/bin/env bash
# Run only in a fresh hosted Mac job. Never use an existing database.
set -euo pipefail
[[ ${GITHUB_ACTIONS:-} == true && ${RUNNER_OS:-} == macOS ]]
umask 077
work=$(mktemp -d "$RUNNER_TEMP/opshub.XXXXXXXX")
if ! brew list --versions postgresql@17 >/dev/null; then
  brew install postgresql@17
fi
export PATH="$(brew --prefix postgresql@17)/bin:$PATH"
python -m venv "$work/venv"
source "$work/venv/bin/activate"
python -m pip install -q -r backend/requirements.txt
(cd frontend; npx playwright install chromium)
export POSTGRES_USER=runner POSTGRES_DB=opshub_test POSTGRES_HOST=127.0.0.1 POSTGRES_PORT=55482
export COOKIE_SECURE=false OPSHUB_TEST_SERVER=1 DELIVERY_ENABLED=false
POSTGRES_PASSWORD=$(openssl rand -hex 32)
JWT_SECRET=$(openssl rand -hex 48)
TEST_LOGIN=$(openssl rand -hex 24)
export POSTGRES_PASSWORD JWT_SECRET TEST_LOGIN
printf '%s\n' "$POSTGRES_PASSWORD" >"$work/password"
initdb -D "$work/db" -U runner --auth=scram-sha-256 --pwfile="$work/password" >/dev/null
pg_ctl -D "$work/db" -l "$work/postgres.log" -o "-k /tmp -h 127.0.0.1 -p $POSTGRES_PORT" -w start
cleanup() {
  if [[ -n ${api_pid:-} ]]; then kill "$api_pid" 2>/dev/null || true; fi
  pg_ctl -D "$work/db" -m fast -w stop
}
trap cleanup EXIT
PGPASSWORD="$POSTGRES_PASSWORD" createdb -h 127.0.0.1 -p "$POSTGRES_PORT" -U runner opshub_test
cd backend
alembic upgrade head
python - <<'PY'
import os
from app.auth import Registration
from app.bootstrap import create_admin

create_admin(Registration(full_name="Lead", email="lead@example.org", password=os.environ["TEST_LOGIN"]))
PY
uvicorn app.main:app --host 127.0.0.1 --port 18011 --no-access-log &
api_pid=$!
curl --fail --silent --retry 15 --retry-connrefused --retry-delay 1 http://127.0.0.1:18011/ready >/dev/null
cd ../frontend
npm test -- --grep 'registration, admin approval, incident and reload'
