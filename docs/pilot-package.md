# V4 pilot candidate

The local Helm package `4.0.0-rc.1` uses the API and web images from [Verify run 52340317205](https://github.com/rae230/opshub-platform/actions/runs/52340317205) at `1355fda`. [The overlay](../deploy/pilot/v4.yaml) records both registry digests. The repository chart and GitOps environments retain their existing defaults. No release tag is required for this rehearsal.

## Prepare and verify locally

Use a clean checkout containing the V3.4.0 history, Docker Compose, the backend development environment and Helm on PATH. Run from the repository root. Set HELM to a local Helm executable if needed.

```sh
. scripts/node.sh
scripts/package-pilot.sh
backend/.venv/bin/python scripts/pilot-upgrade.py --published
```

The packaging script copies the chart into temporary storage, replaces both image references in its development and staging values, excludes the local lab override and checks both renders. It prints a unique directory under `.tools`. From that directory run `sha256sum -c SHA256SUMS` before using the archive. Keep the accompanying staging values together with the archive. The source chart's staging file would override the candidate with older images. Each package build has its own checksums.

The Docker rehearsal pulls the candidate and V3.4.0 application images by digest and uses a locally built database on tmpfs. It needs registry connectivity and loopback port 8080 on 127.0.0.216. It leaves existing teams alone. It follows the [five-stage procedure](company-readiness.md#rehearse-application-rollback) using the published images in place of source builds. A failed check stops the rehearsal and triggers project teardown.

## Promotion limits

The chart needs a separately provisioned database and runtime secrets. Helm rendering does not exercise cluster scheduling, ingress, certificates or persistent storage. Before promotion, rehearse on isolated staging with historical grants and a verified backup. Keep the V3.4.0 chart and matching values available for application rollback. Review the [company readiness gates](company-readiness.md) before enabling corporate integrations.
