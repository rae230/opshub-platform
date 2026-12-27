#!/usr/bin/env bash
# Keep the local API separate from the user's cluster credentials.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
pids=()
cleanup() {
  for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done
}
trap cleanup EXIT
trap 'exit 0' INT TERM
forward() {
  kubectl -n "$1" port-forward --address 127.0.0.1 "svc/$2" "$3" &
  pids+=("$!")
}
forward monitoring prometheus-operated 19090:9090
forward monitoring logs 13100:3100
forward argocd argocd-metrics 18082:8082
wait -n
