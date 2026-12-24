#!/usr/bin/env bash
set -eo pipefail
if [[ ${OPSHUB_DEMO:-} == 1 ]]; then unset STACK_URL; fi
. scripts/node.sh
export LD_LIBRARY_PATH="$PWD/.tools/browser/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
alembic upgrade head
export TEST_LOGIN=$(openssl rand -hex 24)
python - <<'PY'
import os
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch('builtins.input',side_effect=['Lead','lead@example.org']), patch('app.bootstrap.getpass',return_value=os.environ['TEST_LOGIN']):
 bootstrap()
PY
uvicorn app.main:app --port 18011 --no-access-log &
api_pid=$!
trap 'kill "$api_pid"; docker stop "$test_id" >/dev/null' EXIT
cd ../frontend
OPSHUB_TEST_SERVER=1 npm test
