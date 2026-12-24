#!/usr/bin/env bash
# Use after a successful restore rehearsal on the same PostgreSQL major version.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
stage(){ kubectl -n opshub-staging "$@"; }
ctr(){ docker exec -i opshub-lab-control-plane ctr -n k8s.io "$@"; }
volume=$(stage get pvc data-db-0 -o jsonpath='{.spec.volumeName}')
test -n "$volume"
before=$(stage exec db-0 -- postgres -V)
test "$before" = "$(docker run --rm opshub-postgres:hardened postgres -V)"
docker image save --platform linux/amd64 opshub-postgres:hardened |
  ctr images import --platform linux/amd64 - >/dev/null
digest=$(ctr images ls | awk '$1=="docker.io/library/opshub-postgres:hardened"{print $3}')
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
target=localhost/opshub-postgres@$digest
if ! ctr images ls | awk -v t="$target" -v d="$digest" '$1==t && $3==d{ok=1}END{exit !ok}'; then
  ctr images tag docker.io/library/opshub-postgres:hardened "$target"
fi
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
ctr images export --platform linux/amd64 - "$target" > "$archive"
.tools/trivy image --input "$archive" --quiet --scanners vuln --severity HIGH,CRITICAL --exit-code 1
stage patch statefulset db --type strategic -p "{\"spec\":{\"template\":{\"spec\":{\"containers\":[{\"name\":\"postgres\",\"image\":\"$target\",\"imagePullPolicy\":\"Never\"}]}}}}"
stage rollout status statefulset/db --timeout=180s
test "$volume" = "$(stage get pvc data-db-0 -o jsonpath='{.spec.volumeName}')"
test "$target" = "$(stage get pod db-0 -o jsonpath='{.status.containerStatuses[0].imageID}')"
stage exec db-0 -- psql -U owner -d opshub -Atc 'select count(*) from incidents;select version_num from alembic_version;'
