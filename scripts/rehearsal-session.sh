#!/usr/bin/env bash
set -euo pipefail
umask 077
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
dir=.tools/rehearsal-session
git check-ignore -q "$dir/credential"
install -d -m 700 "$dir"
kubectl config view --minify -o jsonpath='{.clusters[0].cluster.server}' >"$dir/server"
grep -Eq '^https://127\.0\.0\.1:[0-9]+$' "$dir/server"
kubectl config view --minify --raw -o jsonpath='{.clusters[0].cluster.certificate-authority-data}' | base64 -d >"$dir/ca.crt"
kubectl -n opshub-rehearsal create token rollout --duration=30m >"$dir/new"
mv "$dir/new" "$dir/credential"
echo 'Requested a 30-minute rehearsal session'
