#!/usr/bin/env bash
# One-time exercise for an approved, empty local lab.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
set +u
. scripts/node.sh
umask 077
set -C
openssl rand -hex 24 > .tools/lab-admin
openssl rand -hex 24 > .tools/lab-member
set +C
kubectl -n opshub exec -i deploy/api -- python -c '
import sys
from unittest.mock import patch
from app.bootstrap import bootstrap
with patch("builtins.input",side_effect=["Lead","lead@example.org"]),patch("app.bootstrap.getpass",return_value=sys.stdin.readline().strip()):
 bootstrap()
' < .tools/lab-admin
kubectl -n opshub port-forward svc/web 18081:8080 >/dev/null &
fwd=$!
trap 'kill "$fwd"' EXIT
export LD_LIBRARY_PATH="$PWD/.tools/browser/usr/lib/x86_64-linux-gnu:${LD_LIBRARY_PATH:-}"
export TEST_LOGIN=$(cat .tools/lab-admin)
export TEST_MEMBER=$(cat .tools/lab-member)
sleep 2
cd frontend
STACK_URL=http://127.0.0.1:18081 npm test
