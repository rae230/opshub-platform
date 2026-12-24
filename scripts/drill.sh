#!/usr/bin/env bash
set -eo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
kubectl -n monitoring port-forward svc/alertmanager-operated 19093:9093 >/dev/null &
pid=$!
restore(){
 kubectl -n opshub patch service drill -p '{"spec":{"selector":{"app":"api"}}}'
 kill "$pid"
}
trap restore EXIT
sleep 2
for phase in baseline unavailable recovered; do
 case $phase in
 unavailable) kubectl -n opshub patch service drill -p '{"spec":{"selector":{"app":"drill-offline"}}}';;
 recovered) kubectl -n opshub patch service drill -p '{"spec":{"selector":{"app":"api"}}}';;
 esac
 expected=0
 if [[ $phase == unavailable ]]; then expected=1; fi
 for i in {1..36}; do
 count=$(curl -fsS http://127.0.0.1:19093/api/v2/alerts | python3 -c 'import json,sys; print(sum(a["labels"]["alertname"]=="OpsHubDrillUnavailable" for a in json.load(sys.stdin)))')
 if [[ $count == "$expected" ]]; then break; fi
 sleep 5
 done
 echo "$phase active alerts=$count"
 test "$count" = "$expected"
done
