#!/usr/bin/env bash
set -eo pipefail
export ACTIONS_DISPATCH_TOKEN=""
export REVIEW_TOKEN=""
if [[ ${OPSHUB_DEMO:-} == 1 || ${OPSHUB_COMPANY_TEST:-} == 1 ]]; then unset STACK_URL; fi
# The optional isolated recovery fixture supplies its own credentials below.
export RECOVERY_PASSWORD=""
. scripts/node.sh
export LD_LIBRARY_PATH="$PWD/.tools/browser/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
if [[ ${OPSHUB_TEST_RECOVERY:-} == 1 ]]; then . ../scripts/recovery-test.sh; fi
alembic upgrade head
export TEST_LOGIN=$(openssl rand -hex 24)
python - <<'PY'
import os
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch('builtins.input',side_effect=['Lead','lead@example.org']), patch('app.bootstrap.getpass',return_value=os.environ['TEST_LOGIN']):
 bootstrap()
if os.getenv("OPSHUB_COMPANY_TEST")=="1" or os.getenv("OPSHUB_TEST_RECOVERY")=="1" or os.getenv("OPSHUB_ROLLOUT_TEST")=="1":
 from app.db.database import SessionLocal,engine
 from app.models import User
 from app.core.security import hash_password
 assert engine.url.database=="opshub_test" and engine.url.username=="runner"
 with SessionLocal.begin() as db:
  db.add(User(full_name="Archive operator",email="archive@example.org",is_active=True,role="operator",hashed_password=hash_password(os.environ["TEST_LOGIN"])))
PY
if [[ ${OPSHUB_COMPANY_TEST:-} == 1 ]]; then
  export COMPANY_MODE=true COMPANY_NAME="Example Operations" DELIVERY_REPOSITORY=example-org/service DELIVERY_ACCESS=admin REGISTRATION_DOMAIN=example.org
fi
uvicorn app.main:app --port 18011 --no-access-log &
api_pid=$!
trap 'kill "$api_pid"; docker stop "$test_id" >/dev/null' EXIT
cd ../frontend
if [[ ${OPSHUB_COMPANY_TEST:-} == 1 ]]; then
  OPSHUB_TEST_SERVER=1 npm test -- --grep "company workspace"
else
  OPSHUB_TEST_SERVER=1 npm test
fi
