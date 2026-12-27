#!/usr/bin/env bash
# Forward-only upgrade for the two existing local kind databases.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
case ${1:-} in
  opshub) source_name=kind ;;
  opshub-staging) source_name=staging ;;
  *) echo 'Expected opshub or opshub-staging and a verified backup directory' >&2; exit 2 ;;
esac
namespace=$1
backup=${2:?Supply the private recovery directory}
[[ $backup =~ ^\.tools/recovery\.[a-zA-Z0-9]+$ ]]
(cd "$backup"; sha256sum -c checksums)
lab_kubectl(){ kubectl -n "$namespace" "$@"; }
read_database(){ lab_kubectl exec db-0 -- psql -At -v ON_ERROR_STOP=1 -U owner -d opshub -c "$1"; }
counts='SELECT version_num,(SELECT count(*) FROM users),(SELECT count(*) FROM incidents),(SELECT count(*) FROM events),(SELECT count(*) FROM logins) FROM alembic_version'
before=$(read_database "$counts")
[[ $before == '16b8fa6f65ae|'* ]]
test "$before" = "$(cat "$backup/$source_name.counts")"
test "$(read_database "SELECT count(*) FROM pg_roles WHERE rolname='opshub_runtime' AND NOT rolsuper")" = 1
volume=$(lab_kubectl get pvc -o jsonpath='{.items[*].metadata.uid}')
test -n "$volume"
lab_kubectl create --dry-run=server -f deploy/migrate.yaml
lab_kubectl create -f deploy/migration-access.yaml
trap 'lab_kubectl delete -f deploy/migration-access.yaml --ignore-not-found' EXIT
lab_kubectl create -f deploy/migrate.yaml
lab_kubectl wait --for=condition=complete job/migrate-91ac4ea13d02 --timeout=180s
test "$(read_database "$counts")" = "91ac4ea13d02|${before#*|}"
test "$(lab_kubectl get pvc -o jsonpath='{.items[*].metadata.uid}')" = "$volume"
test "$(read_database "SELECT has_column_privilege('opshub_runtime','operations','state','UPDATE') AND NOT has_column_privilege('opshub_runtime','operations','payload','UPDATE') AND has_table_privilege('opshub_runtime','artifacts','INSERT') AND NOT has_table_privilege('opshub_runtime','artifacts','UPDATE')")" = t
echo "$namespace migrated, PVC identities and counts preserved, operation grants verified"
