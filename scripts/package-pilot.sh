#!/usr/bin/env bash
# Package locally. Never modify the chart watched by GitOps.
set -euo pipefail
helm=${HELM:-helm}
version=4.0.0-rc.2
mkdir -p .tools
work=$(mktemp -d .tools/package.XXXXXXXX)
trap 'rm -rf "$work"' EXIT
cp -R deploy/chart "$work/chart"
rm "$work/chart/values-local-staging.yaml"
backend/.venv/bin/python - "$work/chart" <<'PY'
import re
import sys
from pathlib import Path
import yaml

pair = yaml.safe_load(Path("deploy/pilot/v4.yaml").read_text())
for name in ("api", "web"):
    if not re.fullmatch(rf"ghcr.io/rae230/opshub-{name}@sha256:[0-9a-f]{{64}}", pair["images"][name]):
        raise SystemExit("Invalid image reference")
for filename in ("values.yaml", "values-staging.yaml"):
    path = Path(sys.argv[1], filename)
    values = yaml.safe_load(path.read_text())
    values.update(pair)
    path.write_text(yaml.safe_dump(values))
PY
"$helm" package "$work/chart" --version "$version" --app-version 356d3b8 --destination "$work"
archive="opshub-$version.tgz"
check_render() {
  "$helm" template opshub "$work/$archive" "$@" > "$work/render"
  test "$(grep -c 'image: "ghcr.io/rae230/opshub-' "$work/render")" = 2
  for ref in $(awk '/ghcr.io/{print $2}' deploy/pilot/v4.yaml); do
    grep -Fq "image: \"$ref\"" "$work/render"
  done
}
check_render -n opshub
check_render -n opshub-staging -f "$work/chart/values-staging.yaml"
cp "$work/chart/values-staging.yaml" "$work/values-staging.yaml"
(cd "$work" && sha256sum "$archive" values-staging.yaml > SHA256SUMS)
out=$(mktemp -d .tools/pilot-rc.XXXXXXXX)
mv "$work/$archive" "$work/values-staging.yaml" "$work/SHA256SUMS" "$out/"
echo "Validated package in $out"
