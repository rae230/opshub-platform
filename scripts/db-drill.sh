#!/usr/bin/env bash
set -eo pipefail
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
alembic upgrade head
check_status(){
 EXPECTED="$1" python - <<'PY'
from fastapi.testclient import TestClient
from app.main import app
import os
client=TestClient(app)
assert client.get('/live').status_code==200
codes=[client.get('/ready').status_code for _ in range(5)]
print(codes)
assert codes==[int(os.environ['EXPECTED'])]*5
PY
}
check_status 200
trap 'docker unpause "$test_id" >/dev/null; docker stop "$test_id" >/dev/null' EXIT
docker pause "$test_id" >/dev/null
check_status 503
docker unpause "$test_id" >/dev/null
trap 'docker stop "$test_id" >/dev/null' EXIT
check_status 200
