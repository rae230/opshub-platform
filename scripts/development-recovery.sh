#!/usr/bin/env bash
# Read-only sources. Restore only to a disposable, network-isolated PostgreSQL.
set -euo pipefail
umask 077
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
test "$(git check-ignore .tools/recovery-test)" = .tools/recovery-test
backup=$(mktemp -d .tools/recovery.XXXXXXXX)
printf 'Private backup directory %s\n' "$backup"
sql='SELECT version_num,(SELECT count(*) FROM users),(SELECT count(*) FROM incidents),(SELECT count(*) FROM events),(SELECT count(*) FROM logins) FROM alembic_version'
src(){
  if [[ $env == compose ]]; then
    docker exec opshub-postgres sh -ec 'exec "$@" -U "$POSTGRES_USER" -d "$POSTGRES_DB"' sh "$@"
  else
    kubectl -n opshub exec db-0 -- "$@" -U owner -d opshub
  fi
}
image=$(docker image inspect opshub-postgres:hardened --format '{{.Id}}')
for env in compose kind; do
  original=$(src psql -At -v ON_ERROR_STOP=1 -c "$sql")
  [[ $original == '16b8fa6f65ae|'* || $original == '91ac4ea13d02|'* ]]
  src pg_dump -Fc >"$backup/$env.dump"
  test -s "$backup/$env.dump"
  export POSTGRES_PASSWORD="$(openssl rand -hex 32)"
  id=$(docker run --rm -d --network none --tmpfs /var/lib/postgresql/data:uid=70,gid=70,mode=0700 --cap-drop ALL -e POSTGRES_PASSWORD "$image")
  trap 'docker stop "$id" >/dev/null' EXIT
  for i in {1..40}; do
    if docker exec "$id" pg_isready -h 127.0.0.1 -U postgres >/dev/null; then break; fi
    sleep 1
  done
  docker exec -i "$id" pg_restore -U postgres -d postgres --no-owner --no-acl --exit-on-error <"$backup/$env.dump" 2>"$backup/$env-restore.log"
  restored=$(docker exec "$id" psql -U postgres -At -v ON_ERROR_STOP=1 -c "$sql")
  test "$restored" = "$original"
  test "$(src psql -At -v ON_ERROR_STOP=1 -c "$sql")" = "$original"
  printf '%s\n' "$original" >"$backup/$env.counts"
  docker stop "$id" >/dev/null
  trap - EXIT
  echo "$env restored, schema and four table counts matched"
done
(cd "$backup"; sha256sum *.dump > checksums; sha256sum -c checksums)
