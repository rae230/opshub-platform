#!/usr/bin/env bash
set -eo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
bash scripts/prepare-lab-db.sh >.tools/bootstrap-db.yaml
kubectl create ns opshub
kubectl label ns opshub pod-security.kubernetes.io/enforce=restricted
printf 'POSTGRES_USER=owner\nPOSTGRES_DB=opshub\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" | kubectl -n opshub create secret generic owner --from-env-file=/dev/stdin
printf 'JWT_SECRET=%s\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 48)" "$(openssl rand -hex 32)" | kubectl -n opshub create secret generic runtime --from-env-file=/dev/stdin
kubectl -n opshub apply -f .tools/bootstrap-db.yaml
kubectl -n opshub rollout status statefulset/db --timeout=120s
