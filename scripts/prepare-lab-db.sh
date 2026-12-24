#!/usr/bin/env bash
# Render a node-specific, digest-pinned manifest for a NEW lab, never apply it here.
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
ctr(){ docker exec -i opshub-lab-control-plane ctr -n k8s.io "$@"; }
image=opshub-postgres:17.12-runtime
docker image save --platform linux/amd64 "$image" | ctr images import --platform linux/amd64 - >/dev/null
digest=$(ctr images ls | awk -v name="docker.io/library/$image" '$1==name {print $3}')
[[ $digest =~ ^sha256:[a-f0-9]{64}$ ]]
ref="localhost/opshub-postgres@$digest"
if ! ctr images ls | awk -v r="$ref" -v d="$digest" '$1==r && $3==d{found=1} END{exit !found}'; then
  ctr images tag "docker.io/library/$image" "$ref" >/dev/null
fi
archive=$(mktemp)
trap 'rm -f "$archive"' EXIT
ctr images export --platform linux/amd64 - "$ref" >"$archive"
.tools/trivy image --input "$archive" --quiet --scanners vuln --severity HIGH,CRITICAL --exit-code 1 >&2
sed "s|image: localhost/opshub-postgres@sha256:.*|image: $ref|" deploy/db.yaml
