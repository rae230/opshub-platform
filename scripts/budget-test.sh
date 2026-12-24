#!/usr/bin/env bash
# Test the PrometheusRule spec with synthetic series, without a cluster or live faults.
set -euo pipefail
dir=$(mktemp -d)
trap 'rm -f "$dir/rules.yaml" "$dir/test.yaml"; rmdir "$dir"' EXIT
sed -n '/^spec:$/,$ { /^spec:$/d; s/^  //p; }' deploy/sre/rules.yaml > "$dir/rules.yaml"
grep -qx 'groups:' "$dir/rules.yaml"
cp scripts/budget-test.yaml "$dir/test.yaml"
chmod 755 "$dir"
chmod 644 "$dir/rules.yaml" "$dir/test.yaml"
docker run --rm --read-only --network none --tmpfs /tmp --cap-drop ALL \
  --security-opt no-new-privileges:true -v "$dir:/rules:ro" --entrypoint /bin/promtool \
  quay.io/prometheus/prometheus@sha256:733d21052814f68f8d65a336342f7f6e946a9c0575cf5a61da8a5f81dec9dba7 \
  test rules /rules/test.yaml
