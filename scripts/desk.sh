#!/usr/bin/env bash
# Persistent loopback desk. Run only from the trusted source checkout.
set -eo pipefail
. scripts/node.sh
test -x backend/.venv/bin/uvicorn && test -f frontend/node_modules/vite/bin/vite.js || {
  echo 'Install dependencies using docs/local-development.md.' >&2
  exit 1
}
lab=false
case ${1:-} in
  --lab) lab=true ;;
  "") ;;
  *) echo 'Usage: bash scripts/desk.sh [--lab]' >&2; exit 2 ;;
esac
python3 - "$lab" <<'PY'
import socket, sys
ports = [8011, 5173]
if sys.argv[1] == "true":
    ports.extend([13100, 19090, 18082])
for port in ports:
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind(("127.0.0.1",port))
PY
(
  cd backend
  .venv/bin/python - <<'PY'
from app.db.database import engine
from sqlalchemy import text
if engine.url.host not in ("localhost","127.0.0.1"):
    raise SystemExit("Persistent desk requires loopback PostgreSQL.")
with engine.connect() as conn:
    conn.execute(text("SET TRANSACTION READ ONLY"))
    if not conn.scalar(text("SELECT to_regclass('public.operations') IS NOT NULL AND to_regclass('public.artifacts') IS NOT NULL")):
        raise SystemExit("Check the migration guide before starting.")
PY
)
pids=()
stop_desk() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
  wait || true
}
trap stop_desk EXIT
trap 'exit 130' INT TERM
if "$lab"; then
  bash scripts/lab-observe.sh >/dev/null &
  pids+=("$!")
fi
(cd backend && exec env COOKIE_SECURE=false LOCAL_CHECKS=true LAB_OBSERVE="$lab" .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8011 --no-access-log) &
pids+=("$!")
for attempt in {1..60}; do
  if curl -fs http://127.0.0.1:8011/ready >/dev/null; then break; fi
  sleep .25
done
curl -fs http://127.0.0.1:8011/ready >/dev/null
(cd frontend && exec env -i PATH="$PATH" HOME="$HOME" node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 5173 --strictPort) &
pids+=("$!")
wait -n "${pids[@]}"
