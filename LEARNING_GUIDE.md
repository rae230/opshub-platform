# Rebuilding OpsHub
## 0 · Restore the baseline
Start with Git branches, shell PATH and Docker mount basics. Inspect 688ba7c and compare the environment commit using git log --oneline -- backend/docker-compose.yml. Rebuild in a separate checkout following docs/local-development.md with an isolated Docker context to avoid container name collisions.

The failed database test used SELECT 1. Inspect docker compose ps -a before changing credentials. A stopped service explained the refusal. Compare docker compose port db 5432 with the loopback mapping in backend/docker-compose.yml. Exercise stopping and starting a disposable instance and check /health versus /health/database. Why can liveness pass while readiness fails? The process can answer HTTP while a dependency is unavailable.

Run type -a node npm before and after sourcing scripts/node.sh. Both first matches should share the Linux prefix. Why avoid system upgrades? Project activation fixes mixed executable resolution without disturbing other applications. See docs/architecture-decisions/001-local.md.

## 1 · Transactions and identity
Begin with HTTP cookies, primary keys and SQL transactions. Compare 71c8628 to the commit introducing backend/app/auth.py. Rebuild backend/app/models/operations.py first, import the models in backend/alembic/env.py and inspect the forward revision 16b8fa6f65ae. The old users migration stays intact. Removing a redundant index retains the primary key. Compare alembic check with the model after upgrading a disposable database using docs/local-development.md.

Trace backend/tests/test_operations.py through backend/app/auth.py and backend/app/incidents.py. Why store session state with signed tokens? A valid signature alone cannot tell whether an administrator revoked access. The login nonce permits immediate invalidation at the cost of a database lookup. Why lock on edit? Competing writers must validate transitions against the latest committed status. Exercise adding an invalid transition test and check for 409 and an unchanged timeline. Follow the request ID through backend/app/telemetry.py. Metrics can later become deployment smoke signals and SLO inputs.

Review revealed immediate enrollment exposed incidents. Reproduce pending login rejection before testing operator writes. Use the isolated command in docs/local-development.md and expect six passes. Inspect docs/security.md before connecting a browser.

## 2 · Browser and API
From df7e391 study JSX, React state and browser cookies. Recreate frontend/package.json and install the locked dependencies with npm ci. Follow docs/frontend.md and trace frontend/src/main.tsx through frontend/vite.config.js to the API. Using one origin avoids credentialed cross-origin configuration. The session lives in HTTP-only cookies instead of localStorage. Compare the viewer controls with the server-side permission check. Why check both? A hidden button cannot prevent direct requests.

Run npm run lint and npm run build from frontend and bash scripts/browser.sh from root. Expect two browser passes. A partial label matched the dashboard filter before the editor loaded. Inspect frontend/desk.spec.js for the exact combobox role and name. Exercise extending the test to assign an operator and archive the incident after resolution.

## 3 · Packaging
Start from 6b426bf. Understand build context, layers, namespaces and mounts. Compare backend/Dockerfile and frontend/Dockerfile. Build dependencies stay in earlier stages. The runtime needs only Python wheels or static assets. Inspect backend/stack.yaml and frontend/nginx.conf to trace /api from port 8080 to api:8000. Why preserve the Compose project name? Named storage is project scoped.

Use docs/docker.md and bash scripts/stack-test.sh. Expect two passes and a retained incident. Inspect backend/smoke.yaml for mount overrides before testing. Exercise restarting only the proxy in a disposable stack. If a 502 appears, inspect API health and proxy DNS resolution first. A successful image build alone cannot prove networking or persistence.

## 4 · Quality gates
Start from 0b3a5e4 and learn exit codes and workflow permissions. Follow docs/ci-cd.md. Resolve the Python environment using backend/requirements-dev.txt. The Pydantic plugin in backend/mypy.ini models environment-loaded fields. Compare the Trivy findings in docs/validation-report.md before and after changing base distributions. Why retest the browser? Alpine changes the C library and binary wheel selection. A clean scan gives no functional assurance. Exercise comparing both CycloneDX component inventories. Check GitHub Actions for each SHA before trusting a release.

## 5 · Infrastructure
From 0874880 study CIDR allocation and IAM trust. Rebuild infra/modules/network before infra/services.tf. Compare public internet routes with private NAT egress. Why is validation insufficient? Only a real provider plan would resolve availability zones and permissions. Run docs/terraform.md static checks, inspect the two scan findings and calculate the cost change for a second NAT. Never use apply for this exercise.

## 6 · Scheduling
From 8dc070e follow docs/kubernetes.md. Compare deploy/db.yaml stable identity with the replaceable API pods in deploy/chart/templates/services.yaml. Why keep storage outside the Helm rollout? Rolling back stateless code should preserve data. Trace scripts/lab-metrics.sh for the certificate name mismatch solution. Compare the negative web-to-db test with the successful API connection. Exercise reading kubectl describe hpa and predicting the desired replica count under 140% CPU utilization at a 70% target.

## 7 · Reconciliation
Starting at 8d6a45a, inspect deploy/gitops.yaml and follow docs/gitops.md. Compare an ephemeral kubectl patch with a change to chart values committed to Git. Why exempt API replicas? HPA and GitOps would otherwise compete. Exercise tracing a release label from Git through Application revision to Pod template. Look for Synced plus Healthy, since a correct spec can still have failing probes.

## 8 · Reliability
Start at 335d975. Understand counters, rates, histogram buckets and the distinction between process and dependency health. Follow docs/observability.md and docs/runbooks/incidents.md. Compare deploy/sre/drill.yaml with values.yaml. Why scrape pods separately? Load balancing mixes unrelated cumulative counters. Why monitor the service too? Healthy pods alone cannot establish working routing. The initial Alertmanager receiver conflicted with inherited routing. Inspect the rendered config and explicit routes list. Reproduce the three drills, match request IDs in Loki, and calculate remaining budget after 450 failures in one million requests.

## 9 · Threat modelling
From ec827dd read docs/security.md. Review backend/app/core/security.py before running the saturation test in backend/tests/test_operations.py. Two slots reserve room for the server under a 512 MiB cap. Why combine ingress throttling with a semaphore? Requests per minute cannot bound simultaneous expensive work. Compare the history and staged Gitleaks scans. Inspect a Trivy report and distinguish vulnerable packages from unique CVEs. Rebuild and run the same browser suite after every image change.

## 10 · Reproducible editing
From b857e62 compare shell commands in docs/local-development.md with opshub.code-workspace. Why keep a relative interpreter path? WSL homes differ. Rebuild one task using the terminal command, run it and compare outputs. Exercise debugging a forbidden viewer write and tracing the error back to require in backend/app/auth.py.
