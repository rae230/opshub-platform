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
# Both published digests must render without test overrides.
published=$("$helm" template opshub "$chart" "${stage[@]}")
test "$(grep -c 'image: "ghcr.io/rae230/opshub-' <<< "$published")" = 2
reject "${stage[@]}" --set-string images.api=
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
scaled=$("$helm" template opshub "$chart" -n opshub --set autoscaling.minimum=2)
grep -Fq 'minReplicas: 2' <<< "$scaled"
for limits in 'minimum=3,autoscaling.maximum=2' 'minimum=0' 'maximum=4'; do
  if "$helm" template opshub "$chart" -n opshub --set "autoscaling.$limits" >/dev/null 2>&1; then
    echo "Unsafe autoscaling range accepted" >&2
    exit 1
  fi
done
echo 'Replica override rendered and three unsafe limits rejected'
