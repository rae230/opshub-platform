#!/usr/bin/env bash
set -euo pipefail
node=opshub-lab-control-plane
ctr(){ docker exec "$node" ctr -n k8s.io "$@"; }
for part in api web; do
  ref=$(awk -v k="$part:" '$1==k{print $2}' deploy/chart/values-local-staging.yaml)
  digest=${ref##*@}
  [[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
  src=$(ctr images ls | awk -v d="$digest" -v p="docker.io/library/opshub-$part:" 'index($1,p)==1 && $3==d{if (!found++) print $1}')
  test -n "$src"
  if ! ctr images ls | awk -v r="$ref" -v d="$digest" '$1==r && $3==d {found=1} END{exit !found}'; then
    ctr images tag "$src" "$ref"
  fi
done
