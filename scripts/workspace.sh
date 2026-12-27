#!/usr/bin/env bash
# Run a disposable local GUI with isolated incident and recovery databases.
set -eo pipefail
. scripts/node.sh
test -x backend/.venv/bin/uvicorn && test -f frontend/node_modules/vite/bin/vite.js || {
  echo 'Install the prerequisites in docs/local-review.md first.' >&2
  exit 1
}
unset OPSHUB_TEST_SERVER
export ACTIONS_DISPATCH_TOKEN="" LOCAL_CHECKS=false REHEARSAL_ENABLED=false LAB_OBSERVE=false
export REVIEW_TOKEN=""
case "${1:-}" in
  --checks) export LOCAL_CHECKS=true ;;
  "") ;;
  *) echo 'Usage: bash scripts/workspace.sh [--checks]' >&2; exit 2 ;;
esac
python3 - <<'PY'
import socket
for port in (5173,8011):
    with socket.socket() as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("127.0.0.1",port))
PY
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
. ../scripts/recovery-test.sh
alembic upgrade head
echo 'Create a disposable administrator. Use a unique password of at least 12 characters.'
python - <<'PY'
from pydantic import ValidationError
from app.bootstrap import bootstrap
import sys
sys.stdin = open("/dev/tty")
try:
    bootstrap()
except ValidationError:
    raise SystemExit("Invalid name, email or password. Restart the sandbox to try again.") from None
PY
uvicorn app.main:app --host 127.0.0.1 --port 8011 --no-access-log &
api_pid=$!
cleanup_workspace() {
  kill "$api_pid" ${ui_pid:+"$ui_pid"} 2>/dev/null || true
  wait "$api_pid" ${ui_pid:+"$ui_pid"} 2>/dev/null || true
  docker stop "$test_id" >/dev/null
}
trap cleanup_workspace EXIT
trap 'exit 130' INT TERM
for attempt in {1..40}; do
  kill -0 "$api_pid"
  if curl -fs http://127.0.0.1:8011/ready >/dev/null; then break; fi
  sleep .25
done
curl -fs http://127.0.0.1:8011/ready >/dev/null
cd ../frontend
env -i PATH="$PATH" HOME="$HOME" node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort &
ui_pid=$!
wait -n "$api_pid" "$ui_pid"
