# Rebuilding OpsHub
## 0 · Restore the baseline
Start with Git branches, shell PATH and Docker mount basics. Inspect 688ba7c and compare the environment commit using git log --oneline -- backend/docker-compose.yml. Rebuild in a separate checkout following docs/local-development.md with an isolated Docker context to avoid container name collisions.

The failed database test used SELECT 1. Inspect docker compose ps -a before changing credentials. A stopped service explained the refusal. Compare docker compose port db 5432 with the loopback mapping in backend/docker-compose.yml. Exercise stopping and starting a disposable instance and check /health versus /health/database. Why can liveness pass while readiness fails? The process can answer HTTP while a dependency is unavailable.

Run type -a node npm before and after sourcing scripts/node.sh. Both first matches should share the Linux prefix. Why avoid system upgrades? Project activation fixes mixed executable resolution without disturbing other applications. See docs/architecture-decisions/001-local.md.

## 1 · Transactions and identity
Begin with HTTP cookies, primary keys and SQL transactions. Compare 71c8628 to the commit introducing backend/app/auth.py. Rebuild backend/app/models/operations.py first, import the models in backend/alembic/env.py and inspect the forward revision 16b8fa6f65ae. The old users migration stays intact. Removing a redundant index retains the primary key. Compare alembic check with the model after upgrading a disposable database using docs/local-development.md.

Trace backend/tests/test_operations.py through backend/app/auth.py and backend/app/incidents.py. Why store session state with signed tokens? A valid signature alone cannot tell whether an administrator revoked access. The login nonce permits immediate invalidation at the cost of a database lookup. Why lock on edit? Competing writers must validate transitions against the latest committed status. Exercise adding an invalid transition test and check for 409 and an unchanged timeline. Follow the request ID through backend/app/telemetry.py. Metrics can later become deployment smoke signals and SLO inputs.

Review revealed immediate enrollment exposed incidents. Reproduce pending login rejection before testing operator writes. Use the isolated command in docs/local-development.md and expect 15 passes at 46e6cf1. Inspect docs/security.md before connecting a browser.

## 2 · Browser and API
From df7e391 study JSX, React state and browser cookies. Recreate frontend/package.json and install the locked dependencies with npm ci. Follow docs/frontend.md and trace frontend/src/main.tsx through frontend/vite.config.js to the API. Using one origin avoids credentialed cross-origin configuration. The session lives in HTTP-only cookies instead of localStorage. Compare the viewer controls with the server-side permission check. Why check both? A hidden button cannot prevent direct requests.

Run npm run lint and npm run build from frontend and bash scripts/browser.sh from root. Expect five browser passes at 46e6cf1. A partial label matched the dashboard filter before the editor loaded. Inspect frontend/desk.spec.js for the exact combobox role and name. Exercise extending the test to assign an operator and archive the incident after resolution.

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

## 11 · Rebuild and defend the project

### Practical syllabus
Study the history in a separate clone. Use git show on a commit before reading the implementation. Rebuild the behavior in a scratch repository, without changing the shared branch. Use the current setup instructions for the integrated platform. Early snapshots may have older dependencies. Never run an older migration tree against a newer persistent database.

|Lab and reference|Starting point and files|Rebuild and verify|Question to answer|
|---|---|---|---|
|0 · 71c8628|688ba7c, backend/docker-compose.yml, .nvmrc|Compare git diff 688ba7c 71c8628. Use the WSL setup and inspect the bind address.|What survives container replacement?|
|1 · df7e391|backend/app/auth.py, incidents.py and alembic/versions|Use the isolated database subshell. Trace 401, 403 and 409 examples through tests.|Which writes belong to one transaction?|
|2 · 6b426bf|frontend/src/main.tsx, frontend/desk.spec.js|Run bash scripts/browser.sh. Follow login and incident edits in DevTools without copying cookies.|Why does a browser success still require negative API tests?|
|3 · 0b3a5e4|Both Dockerfiles, backend/stack.yaml and smoke.yaml|Use bash scripts/stack-test.sh. Compare volume mounts and port bindings.|Which environment owns each record?|
|4 · 0874880|.github/workflows/verify.yml|Run actionlint and reproduce each step. Match the SHA to a hosted run.|Why pin actions and withhold write permissions?|
|5 · 8dc070e|infra/main.tf, services.tf and modules/network|Run terraform fmt -recursive -check, init -backend=false and validate from infra. Trace a private route.|What remains unproven without a plan?|
|6 · 8d6a45a|deploy/db.yaml, deploy/chart and scripts/lab-policy.sh|Follow docs/kubernetes.md, inspect kubectl get hpa -n opshub and verify both sides of the policy.|What would fail on a different CNI?|
|7 · 3e29f63 and 335d975|deploy/gitops.yaml and deploy/chart/values.yaml|Compare both commits. Predict the template hash change, then inspect Argo history.|When is sync successful but health still progressing?|
|8 · ec827dd|deploy/sre and scripts/drill.sh|Follow the runbook, observe firing and recovery and correlate a request with a log.|How does service availability differ from replica health?|
|9 · b857e62|backend/app/core/security.py and deploy/policies.yaml|Compare measured Argon2 memory with resource limits. Run the saturation and policy tests.|Where does throttling occur?|
|10 · 435e8a7|opshub.code-workspace|Repeat build and test commands from the editor. Check the working directory.|Which settings should stay machine-local?|
|11 · delivery|docs/validation-report.md and scripts/restore-test.sh|Repeat the fresh-clone procedure below. Rehearse the backup and identify unverified gates.|What evidence would a second engineer need?|

### Fresh-clone capstone
Prerequisites include the Linux Node version in .nvmrc, Docker, Python 3.12 with venv, and a Playwright Chromium runtime with Linux libraries. Work in a new temporary directory on the same machine. Ports 18080 and dynamic PostgreSQL ports must be available. This path never needs the developer's .env.

```bash
work=$(mktemp -d)
git clone --single-branch -b v3.2.0 https://github.com/rae230/opshub-platform.git "$work/repo"
cd "$work/repo"
git clone --depth 1 -b v0.40.3 https://github.com/nvm-sh/nvm.git .tools/nvm
export NVM_DIR="$PWD/.tools/nvm"
. "$NVM_DIR/nvm.sh" --no-use
nvm install
. scripts/node.sh
python3 -m venv backend/.venv
backend/.venv/bin/python -m pip install -r backend/requirements-dev.txt
(
  set -e
  cd backend
  . .venv/bin/activate
  pip check
  ruff check app tests
  ruff check --select S app
  ruff format --check app tests
  mypy app
  . ../scripts/test-db.sh
  alembic upgrade head
  alembic check
  pytest -q --cov=app
)
(cd frontend && npm ci && npm run lint && npm run build && npx playwright install chromium --only-shell)
bash scripts/browser.sh
bash scripts/stack-test.sh
bash scripts/migration-check.sh
bash scripts/restore-test.sh
git status --short
```

Expect 15 backend tests, five browser tests, a retained incident and one restored fixture. A missing Linux library is a browser runtime issue. Use ldd against the shell executable before changing tests. If the application fails at startup, inspect the migration and role creation order before editing the model. Database revision, runtime privileges and image selection must agree.

### Practice interview
Explain the same request at three levels. First describe the HTTP and database transaction. Then trace container networking, probes, policy and deployment ownership. Finally describe what the dashboard would show if the database became unavailable. Use docs/interview-preparation.md to compare your answer. For further study, provide ChatGPT a single public commit diff and its redacted test summary, then ask it to challenge the assumptions behind each check. Never include local credentials or cluster configuration.

## V2 · Incident desk and collaboration
Compare the branch with e8aadf9. In backend/app/incidents.py trace the SQL grouping separately from the paginated queue. Why separate them? Counting ten visible tickets can hide critical workload on other pages. In frontend/src/main.tsx combine assignment and severity filters, then reload an incident after posting a note. Follow the row lock that prevents posting after archival. Exercise the negative tests in backend/tests/test_operations.py and run OPSHUB_DEMO=1 bash scripts/browser.sh from root to recreate the screenshots.

## V2 · SLA and analytics
From ed7ff27 follow backend/app/sla.py through backend/app/incidents.py into frontend/src/main.tsx. Compare an open SEV 1 at 48 minutes and 61 minutes. The first is at risk, the second overdue. Use backend/tests/test_sla.py to inspect exact deadline behavior and a comment that imitates a transition. Why exclude unresolved tickets from compliance? They have no final elapsed time. Show the active backlog separately to avoid hiding exposure. Run the isolated backend suite and OPSHUB_DEMO=1 bash scripts/browser.sh. Compare the selected queue with team-wide analytics.

## V2.4 • Follow a tested image into delivery

Start with Docker image tags and GitHub job permissions. From root run `. scripts/node.sh` and `EXPORT_CI_IMAGES=1 bash scripts/stack-test.sh` with the local test prerequisites installed. Inspect `docker image inspect opshub-api:ci --format '{{.Id}}'`. Trace the tag from scripts/stack-test.sh through .github/workflows/verify.yml. Rebuild this stage by tagging both Compose images, scanning them and transferring a single Docker archive to a separate publishing job. Compare the checksum before loading. Exercise the disabled path first and expect publish to be skipped on PRs.

Why avoid rebuilding after tests? A rebuild can resolve different dependencies. Why promote a digest? A tag can move. The registry manifest digest identifies the published content and differs from the local image ID. See docs/ci-cd.md for recovery and promotion.

## V2.5 • Separate promotion from deployment

Start at 6409bac with the Helm and Argo CD exercises. Compare deploy/gitops.yaml with deploy/gitops-staging.yaml. Rebuild staging by limiting the project destination, selecting values-staging.yaml and removing automated sync. In deploy/chart/templates/validate.yaml enforce the namespace and both repository-specific digests. In services.yaml compare secure cookies and the configuration checksum. A changed ConfigMap alone leaves existing process environments stale. A changed pod annotation triggers a rollout.

Run `HELM=.tools/linux-amd64/helm bash scripts/check-environments.sh`. Expect two renders and five rejected variants. Read the reject function and try a web reference in the API slot locally. Why require manual sync? It gives an operator time to check image access and database compatibility. It also requires monitoring for drift. Follow docs/gitops.md for promotion and rollback.

## V2.5 practical lab · 6ae2825, c1a8896 and 0fd1c89

Read docs/gitops.md before working in kind. Start with `git show c1a8896 -- deploy/chart scripts/staging-sync.sh`. Compare a registry digest with a node manifest digest. The registry path needs pull permission. The local path uses a matching preloaded manifest and pull policy Never. Neither path guarantees that the publisher is trustworthy. Review the workflow and source revision separately.

Rebuild the namespace, database and policies on an empty lab following the GitOps runbook. On the existing installation use only `bash scripts/staging-browser.sh --smoke`. Trace one request through scripts/staging-tls.mjs, Nginx and FastAPI. Why does HTTP on another port fail to isolate cookies? Cookies follow host and path rules. Use a separate browser context and secure transport. Compare the two PVC volume names. If a sync is Healthy but a request fails, check the precise browser origin and API route.

## V2.6 · 828384c

Learn counter rates and histogram buckets before changing deploy/sre/rules.yaml. Run the Grafana forward in docs/observability.md. Generate two smoke requests at least one scrape interval apart, then run `python3 scripts/monitor-check.py`. Find the dashboard expressions in deploy/sre/dashboard.yaml. Why can a healthy service show a blank burn graph? The ratio deliberately excludes windows with zero business requests. Calculate the budget for 10,000 completed requests at 99.9% availability. Ten failures consume it. Rehearse `bash scripts/drill.sh` and expect the isolated alert count to move from zero to one and back. Do not infer month-long compliance from a six-hour store.

## V2.7 · 46e6cf1

Read backend/tests/test_boundaries.py alongside backend/app/auth.py. Rebuild the logout test first. Copy a session in memory, remove only refresh from the original client, log out and expect both operations on the other client to return 401. Why lock the session? A concurrent rotation must serialize with revocation. Check that an invalid transition adds no event. Run `bash scripts/migration-check.sh` to exercise the first schema with a disabled account and verify the forward migration preserves it.

Compare the PostgreSQL base with database/Dockerfile. Why remove gosu? An entrypoint already running as the database user needs no root-to-user switch. The tmpfs must be writable by UID 70. Follow docs/runbooks/staging-database.md to rehearse recovery separately before maintenance. Treat a scanner finding as a reason to investigate the deployed digest.

## V2.8 · f087c89 and ab60e9d

Repeat the fresh-clone capstone. Compare `git diff c1a8896 f087c89 -- deploy/chart/values-local-staging.yaml` to identify both image changes. Follow docs/gitops.md to compare release, rollback and re-promotion with retained data. Why keep both pairs? A Git revert alone cannot restore images evicted from the node. Inspect the GitHub run for ab60e9d and explain why successful verification can coexist with skipped publication. Finish by reading docs/implementation-report.md and classifying every claim by evidence type.

## V2.9 · From publication to an actual pull · 59fb5df and be829b0

First compare the two attempts of GitHub Actions run 51632811136. The first skipped publication. After the repository variable was enabled, rerunning all jobs rebuilt, tested and published the pair. The build commit identifies the source. The configuration commit records exactly which two manifest digests Argo should run. Keeping them separate prevents a publish job from changing its own deployment target.

From root inspect the release without changing the cluster.

```bash
git show be829b0:deploy/chart/values-staging.yaml
for part in api web; do
  docker buildx imagetools inspect "ghcr.io/rae230/opshub-$part:$(git rev-parse 59fb5df)"
done
HELM=.tools/linux-amd64/helm bash scripts/check-environments.sh
```

Compare each manifest digest with the values file, then compare both with the running image IDs in docs/gitops.md. A rerun may move a commit tag. Stop if the digests differ until you can identify the release. Why check Kubernetes events as well? A cached image can run without a successful registry request. Look for a successful pull and distinguish that event from an image already present on the machine.

Practice the controlled rollback only in staging with both image pairs available. Confirm HTTPS login and denial of administrator-only audit access to the operator after each switch. If pulls fail, inspect the selected digest and registry read permissions before changing the application. Never print registry credentials or substitute an unreviewed tag.

## V3.0 · Rehearse recovery before replacing a database image · 5e62348

Start with Docker volumes, Kubernetes PVCs and PostgreSQL ownership. Read scripts/development-recovery.sh and docs/runbooks/development-maintenance.md. Why is a dump file alone insufficient? Restoring to disposable storage catches broken archives and schema incompatibilities before maintenance. Compare the revision and four table counts. A matching count cannot prove every value, grant or role is identical. Rehearse the synthetic exercise with `bash scripts/restore-test.sh`. Keep real backups private.

Trace the pinned base in database/Dockerfile through scripts/prepare-lab-db.sh. UID 70 must own the data. Compare a local Docker image ID to a node manifest digest and explain why those identifiers differ. From the root activate `. scripts/node.sh` and run `bash scripts/stack-test.sh --release`. Expect five browser passes and a retained incident across API restart. Compare backend/release.yaml and deploy/chart/values.yaml. Explain why the staging sync can advance before the owner merges the development chart.

Inspect infra/modules/network/flow_logs.tf and infra/services.tf. Follow the role trust, log destination and KMS policy. Run the static checks in docs/terraform.md. Find AWS-0178 and AWS-0133 using Trivy's --include-non-failures option. Passing a static rule cannot establish that IAM permits real delivery. Do not provision AWS infrastructure for this exercise.

## V3.1 · Demonstrate the system

Rehearse [the five-minute walkthrough](docs/demo.md). Start at v3.2.0 (8636334), then trace the selected images to b988179 and staging configuration to 5e62348. Explain why a successful publish does not change an already pinned release. Compare a denied request with a server error in the availability calculation. Finish by explaining which steps of the recovery exercise protect data and which steps test service availability.

### Release exercise · v3.2.0

Compare `git rev-parse HEAD` in the tag clone with 8636334 and the digests in deploy/chart/values.yaml with the release notes. The tag identifies portfolio source. The chart selects images built at b988179. API and chart version 0.1.0 follow independent versioning.

On the follow-up branch run `git diff 8636334 HEAD -- deploy/sre/values.yaml`. In an isolated lab follow [the drill procedure](docs/observability.md#troubleshoot-an-outage-drill-that-stays-green) with the updated values. Explain why removing endpoints may leave a scrape green. New connections lose their route, but an established connection can survive. Observe the target, then the alert, then recovery. Expect 0 → 1 → 0 active drill alerts. Keep the alert rule unchanged so the exercise tests the original detection criteria.
