#!/usr/bin/env bash
# One-time exercise for an approved, empty local lab.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
set +u
. scripts/node.sh
umask 077
set -C
openssl rand -hex 24 > .tools/stage-admin
openssl rand -hex 24 > .tools/stage-member
set +C
kubectl -n opshub-staging exec -i deploy/api -- python -c '
import sys
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch("builtins.input",side_effect=["Lead","lead@example.org"]),patch("app.bootstrap.getpass",return_value=sys.stdin.readline().strip()):
 bootstrap()
' < .tools/stage-admin
kubectl -n opshub-staging port-forward svc/web 18083:8080 >/dev/null &
fwd=$!
dir=$(mktemp -d)
trap 'kill "$fwd" ${proxy:-} 2>/dev/null || true; rm -f "$dir/key" "$dir/cert"; rmdir "$dir"' EXIT
openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 1 -subj /CN=127.0.0.1 -addext subjectAltName=IP:127.0.0.1 -keyout "$dir/key" -out "$dir/cert"
STAGING_PIN=$(openssl x509 -in "$dir/cert" -pubkey -noout | openssl pkey -pubin -outform der | openssl dgst -sha256 -binary | openssl base64)
export STAGING_PIN
node scripts/staging-tls.mjs "$dir/key" "$dir/cert" &
proxy=$!
sleep 2
kill -0 "$proxy" "$fwd"
curl --cacert "$dir/cert" -fsS https://127.0.0.1:18443/ >/dev/null
export LD_LIBRARY_PATH="$PWD/.tools/browser/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
export TEST_LOGIN=$(cat .tools/stage-admin)
export TEST_MEMBER=$(cat .tools/stage-member)
(cd frontend && STACK_URL=https://127.0.0.1:18443 npm test)
