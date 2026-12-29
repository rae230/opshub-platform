# V4 pilot candidate

The local Helm package `4.0.0-rc.2` uses the API and web images from [Verify run 52515092219](https://github.com/rae230/opshub-platform/actions/runs/52515092219) at `356d3b8`. [The overlay](../deploy/pilot/v4.yaml) records both registry digests. The repository chart and GitOps environments retain their existing defaults. No release tag is required for this rehearsal.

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

The chart needs a separately provisioned database and runtime secrets. Helm rendering does not exercise cluster scheduling, ingress, certificates or persistent storage. The [local HTTPS rehearsal](validation-report.md#v4-https-ingress-and-encrypted-recovery) covered isolated staging and recovery. Before promotion, repeat it with the target environment’s grants and a verified backup. Keep the V3.4.0 chart and matching values available for application rollback. Review the [company readiness gates](company-readiness.md) before enabling corporate integrations.

## Exercise the package on local Kubernetes

Use the package directory printed above. The example assumes kind, Helm, kubectl and Docker are available, frontend dependencies are installed and Playwright Chromium is ready. Set KIND and HELM to executable paths if needed. Use the checkout's backend development environment. Run from the repository root.

```sh
. scripts/node.sh
backend/.venv/bin/python scripts/pilot-kind.py .tools/pilot-rc.REPLACE_ME
```

This test creates a randomly named single-node kind cluster and a temporary kubeconfig. The staging namespace, PostgreSQL volume, database roles and synthetic administrator exist only in this cluster. It builds PostgreSQL locally, loads it into kind and runs the migration job with the V3.4 API image. The node needs access to the pinned public images. Only use the trusted local package generated above.

The script installs the V3.4 chart from bb80e95, upgrades to the packaged candidate, rolls back to Helm revision 1 and upgrades again. It checks the API and web deployment image references and the identity of the database volume claim at each stage. After the first upgrade it restarts the test database StatefulSet and verifies that the replacement pod has a new identity and the claim is unchanged. A fresh Chromium session sends same-origin requests through a loopback port forward to the web service. It signs in, creates or updates one synthetic incident, verifies its ordered history, signs out and checks access is revoked.

The script deletes its temporary cluster on exit. An interrupted host may leave a cluster behind. Match the random name in the run output before cleaning up any abandoned test cluster. Never target the persistent lab for teardown.

This checks local Kubernetes rollout and application compatibility. Loopback traffic bypasses external TLS and ingress. Node loss, production storage recovery, corporate sign-in and company network access need separate exercises.

## HTTPS ingress and encrypted restore

For an extended run, provide the Traefik 43.3.1 chart used by the lab. The script checks its SHA-256 digest before installation. OpenSSL, GnuPG and the Chromium prerequisites above are required. Run with a trusted package from the same checkout.

```sh
. scripts/node.sh
helm pull traefik --repo https://traefik.github.io/charts --version 43.3.1 --destination .tools
backend/.venv/bin/python scripts/pilot-kind.py .tools/pilot-rc.REPLACE_ME \
  --edge-chart .tools/traefik-43.3.1.tgz
```

The extended run installs Traefik inside the disposable cluster. A loopback port forward reaches its HTTPS service. Node checks the certificate and hostname for opshub.localhost against a temporary trust anchor. Chromium pins the temporary public key for this run and checks both session cookies for Secure, HttpOnly and SameSite Strict. No host trust store changes are needed.

After the re-upgrade, a synthetic session stays active. The script checks for source login rows and takes a PostgreSQL custom dump excluding session data. It uses the existing portable backup wrapper to seal the archive, removes the original dump and opens the encrypted copy. It restores into a new PostgreSQL StatefulSet with its own volume claim, stops the source pod and routes the test database service to the restored pod. The migration job reapplies runtime grants. Before a new sign-in, the script requires zero restored login rows. The browser then adds a fourth comment and verifies the complete incident timeline.

The key and backup live in a temporary directory on the same machine. This tests application recovery within one cluster. It does not verify company file shares, external certificate issuance, off-site key custody or recovery after host loss. Do not use the disposable procedure on a persistent installation.
