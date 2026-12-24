#!/usr/bin/env bash
set -eo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
kubectl -n opshub exec deploy/api -- python -c "import socket;socket.create_connection(('db',5432),3)"
kubectl -n opshub exec deploy/web -- sh -c 'nc -w 3 -z api 8000 && nslookup db.opshub.svc.cluster.local. >/dev/null && { nc -w 3 -z db.opshub.svc.cluster.local. 5432; test "$?" = 1; }'
