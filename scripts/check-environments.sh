#!/usr/bin/env bash
set -euo pipefail
helm=${HELM:-helm}
chart=deploy/chart
stage=(-n opshub-staging -f "$chart/values-staging.yaml")
# Synthetic digests are only for rendering. Never publish or deploy them.
pair=(--set-string "images.api=ghcr.io/rae230/opshub-api@sha256:$(printf 'a%.0s' {1..64})"
      --set-string "images.web=ghcr.io/rae230/opshub-web@sha256:$(printf 'b%.0s' {1..64})")
reject() {
  local output
  if output=$("$helm" template opshub "$chart" "$@" 2>&1); then
    echo "Unsafe render accepted" >&2
    exit 1
  fi
  grep -Eq 'staging requires|invalid environment' <<< "$output"
}
# Allow only the initial empty pair or an independently valid real promotion.
if grep -qx '  api: ""' "$chart/values-staging.yaml" && grep -qx '  web: ""' "$chart/values-staging.yaml"; then
  reject "${stage[@]}"
else
  "$helm" template opshub "$chart" "${stage[@]}" >/dev/null
fi
dev=$("$helm" template opshub "$chart" -n opshub)
grep -Fq 'COOKIE_SECURE: "false"' <<< "$dev"
"$helm" lint "$chart" "${stage[@]}" "${pair[@]}"
render=$("$helm" template opshub "$chart" "${stage[@]}" "${pair[@]}")
grep -Fq 'COOKIE_SECURE: "true"' <<< "$render"
for ref in "${pair[1]}" "${pair[3]}"; do
  grep -Fq "image: \"${ref#*=}\"" <<< "$render"
done
reject -n opshub-staging
reject -n opshub -f "$chart/values-staging.yaml" "${pair[@]}"
reject "${stage[@]}" "${pair[@]}" --set-string images.api=opshub-api:latest
reject "${stage[@]}" "${pair[@]}" --set-string "images.web=${pair[1]#*=}"
reject "${stage[@]}" "${pair[@]}" --set-string images.extra=untrusted
echo 'Development and staging renders passed, five invalid configurations rejected'
local_render=$("$helm" template opshub "$chart" -n opshub-staging -f "$chart/values-local-staging.yaml")
test "$(grep -c 'imagePullPolicy: Never' <<< "$local_render")" = 2
reject -n opshub-staging -f "$chart/values-local-staging.yaml" "${pair[@]}"
