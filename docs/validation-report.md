# Incident investigation · 2026-12-29

Based on e83b91d. Frontend lint and production build passed. Two SLA tests passed on disposable PostgreSQL. Chromium completed the registration, approval, incident and reload scenario in 6.8 seconds. Simulated Kubernetes, GitOps, log and CI results rendered inside a saved incident. The browser verified preservation of a draft comment, hidden change controls and removal of the CI option for a profile without repository access. No live provider, deployment or cloud operation was tested.

# Session administration · 2026-12-27

Based on a84c571. Ruff format, lint and security checks, mypy, frontend lint and build passed. Isolated PostgreSQL passed 36 backend tests with 74% coverage. The new test checked role restrictions, self-protection, session counts, access and refresh rejection, audit recording and unaffected users.

Chromium passed 10 cases with OPSHUB_TEST_RECOVERY=1 including two separate browser contexts, cancellation, sign-out enforcement on reload and a fresh login. Recovery used a separate disposable database. No persistent account sessions were revoked.

# Evidence · 2026-12-23
Phase 0, baseline 688ba7c plus environment commit introducing this file.

|Check|Procedure and observation|Status|
|---|---|---|
|Resources|df -h /mnt/c 282G free, docker info 16 CPUs and 16701575168 bytes|VERIFIED|
|Database|docker inspect before and after compose up -d --wait db showed backend_postgres_data retained, healthy, compose port db 5432 returned 127.0.0.1:5432|VERIFIED|
|Schema|SQLAlchemy read of alembic_version and users on PostgreSQL 17.12 returned 0560b34ef33b and zero users. No pre-start row snapshot. Configured role has superuser.|PARTIALLY VERIFIED|
|Baseline|.venv/bin/python -m pytest -q produced 3 passed, one Starlette HTTPX deprecation warning|VERIFIED|
|Linux tools|nvm checksum matched, node -v 24.24.0 and npm -v 11.21.3 in same Linux bin|VERIFIED|
|History|Gitleaks 8.30.1 git --redact scanned 9 commits, zero detections|VERIFIED|
|Deployment and CI|No runs yet|NOT TESTED|

## API milestone after 71c8628 · 2026-12-23
- VERIFIED Git push and ls-remote agreed on 71c8628. Staged Gitleaks found zero leaks.
- VERIFIED isolated procedure in local-development.md. Six passed in 4.17s, 84% statement coverage including unexercised CLI code, auth and incidents each 94%. Ruff check app tests passed.
- VERIFIED alembic upgrade head and alembic check on isolated and development PostgreSQL. No new operations detected. Development advanced to 16b8fa6f65ae and users remained at zero.
- VERIFIED app.runtime_role on temporary and explicitly approved development databases. SQL privilege checks showed no superuser, no event deletion, user insertion permitted. TestClient GET /ready returned 200 on development.
- PARTIALLY VERIFIED independent agent code review flagged open enrollment, bootstrap, timestamps, Argon2 load and refresh races. First three corrected. See security.md for residual risks. No human security audit.

## UI after df7e391 · 2026-12-23
- VERIFIED backend remote df7e391 by ls-remote after staged Gitleaks reported zero detections.
- VERIFIED npm run lint and npm run build in frontend. Biome clean, strict TypeScript and Vite bundle succeeded. Initial npm install audit reported zero findings.
- VERIFIED bash scripts/browser.sh. Two Chromium tests passed in 3.8s after correcting ambiguous status selector. Short-password validity, registration, administrator bootstrap and approval, operator login, create, investigate and timeline after reload used real FastAPI and temporary PostgreSQL.
- NOT TESTED cross-tab expiry, other browsers, visual accessibility audit.

## Compose after 6b426bf · 2026-12-23
- VERIFIED UI remote 6b426bf by ls-remote, staged Gitleaks zero detections.
- VERIFIED docs/docker.md up and ps returned healthy web, api and db. HTTP GET / 200 and /api/v1/me without cookies 401. Both application image users 10001:10001. Docker stats sample API 66.45 MiB, web 4.602 MiB, DB 53.2 MiB.
- VERIFIED bash scripts/stack-test.sh built isolated stack, both Playwright tests passed in 2.3s and SQL confirmed one investigating incident after API restart. No development data used.
- NOT TESTED isolated database restart, digest reproducibility or image CVEs.

## CI and image remediation after 0b3a5e4 · 2026-12-23
- VERIFIED remote 0b3a5e4, staged Gitleaks zero detections. actionlint 1.7.12 returned zero. Ruff checked 17 formatted files and security rules passed. mypy checked 14 app files with no issues using the Pydantic plugin.
- VERIFIED Trivy 0.77.0 image --scanners vuln --severity HIGH,CRITICAL originally returned 53 API and 9 web package findings. Python Alpine and apk upgrades reduced both to zero on smoke images. CycloneDX generated under ignored .tools. Trivy fs on backend/requirements.txt returned zero high/critical. This threshold excludes lower severities.
- VERIFIED repeat stack-test.sh on Alpine, 2 passed in 2.9s and incident retained after API restart.
- NOT TESTED hosted workflow at authoring time.

## AWS reference after 0874880 · 2026-12-23
- VERIFIED both deployed Compose application scans zero high/critical. Remote 0874880 verified. GitHub run 51426145890 passed Python, history and browser build steps at last check.
- VERIFIED Terraform 1.17.3 fmt -recursive -check, init -backend=false (signed AWS 6.75.0), validate returned configuration valid after allowing local provider socket.
- PARTIALLY VERIFIED Trivy config infra found AWS-0178 medium and AWS-0133 low. Retained as documented gaps in this undeployed reference. No high or critical findings.
- NOT TESTED AWS plan, deployment and recovery.

## Kubernetes after 8dc070e · 2026-12-23
- VERIFIED hosted [0874880](https://github.com/rae230/opshub-platform/actions/runs/51426145890) and [8dc070e](https://github.com/rae230/opshub-platform/actions/runs/51426656161) completed success via public GitHub API. Remote 8dc070e verified.
- VERIFIED kind v0.33.0 node v1.37.0 Ready, Helm v4.3.3 lint and render passed. Single-platform import recovered from missing multi-arch digest. DB PVC 1 GiB Bound, migration completed, api and web ready. Port-forward GET / 200, anonymous /api/v1/me 401.
- VERIFIED kindnet web to db initially connected then denied after policy propagation. scripts/lab-policy.sh passed, API to db and web to API allowed. Service account cannot get secrets. Two API pods Ready after manual scale. Helm revision 2 upgrade, revision 3 rollback to 1, revision 4 HPA. Pinned kubelet DNS and certificate fixed missing IP SAN. kubectl top nodes 341m CPU, 1066 MiB, HPA read 3% / 70%. Automatic scale-out under load NOT TESTED.
- VERIFIED scripts/lab-browser.sh both tests passed in 3.0s. StatefulSet rollout restart followed by SQL count 1 incident on retained PVC.

## GitOps after 8d6a45a · 2026-12-23
- VERIFIED remote 8d6a45a and Argo CD v3.6.7 on kind. Seven controller and supporting pods Ready. Application reported Synced Healthy 8d6a45a Succeeded. Patching the web release annotation produced OutOfSync Progressing then Synced Healthy with initial restored. Helm lint and render produced gitops-v1 on both Deployments.

- VERIFIED GitOps commit 3e29f63 produced gitops-v1 on both deployments, Progressing followed by Synced Healthy Succeeded at exactly that revision. Returning the value to initial via a new commit to exercise Git rollback.

## Operations · 2026-12-23 after 335d975
- VERIFIED Git rollback at 335d975 Synced Healthy and initial on both deployments. Hosted workflows 51427914141, 51428119114 and 51428366137 completed success. Latest branch reference checked with ls-remote.
- VERIFIED Traefik chart 43.3.1 ClusterIP, corrected ingress class edge-traefik. Loopback Host opshub.localhost returned 200 for root, 401 for anonymous /api/v1/me.
- VERIFIED kube-prometheus-stack 96.9.4. Prometheus API returned up=1 for three API replicas. Grafana 13.4.1 monitor-check.py returned nonempty data for all six panels and a Loki stream after warm-up. Loki 3.7.11, Alloy 1.23.0. Node sample 827m CPU and 4444 MiB.
- VERIFIED fixed chart default null receiver conflict. scripts/drill.sh observed Alertmanager active count 0 to 1 to 0. Job failure-probe-j2v6l restarted once and reached /live 200. db-drill.sh yielded five 200, five 503, five 200.
- NOT TESTED external notifications, long-window SLO and backup restoration.

## Hardening after ec827dd · 2026-12-23
- VERIFIED Gitleaks git --redact 18 commits before operations commit, zero leaks. Remote ec827dd matched. Independent agent source review identified Argon2 concurrency, first-visit errors, cookie scope, probe ambiguity and DB health shell quoting. The review did not include a stress test or human security audit.
- VERIFIED pytest --cov=app 7 passed, 84% statements, security helper 100%. Ruff, mypy, npm lint and build passed. NetworkPolicy and six dashboard queries rechecked. Trivy config --severity HIGH,CRITICAL found two KSV-0014 and one DS-0011 initially. Read-only mounts and explicit COPY destination corrected them. Repeated deploy, rendered chart and both Dockerfiles returned zero high/critical.
- FAILED one isolated persistence run after changing the Compose DB digest during the run caused a new port. Added no-recreate after API restart.
- VERIFIED clean rerun of scripts/stack-test.sh, pinned images, two passed in 2.5s and incident retained after API restart.

## Workspace and image promotion after b857e62 · 2026-12-23
- VERIFIED Git remote b857e62. Docker rebuilt API and web without replacing development PostgreSQL. Both healthy, Trivy high/critical exit code zero, CycloneDX regenerated and single-platform import successful. Helm lint and render selected b857e62.
- PARTIALLY VERIFIED VS Code CLI 1.151.1. Parsed opshub.code-workspace JSON, bash -n validated all four task commands and executed frontend build task successfully. Interactive debugger and extensions NOT TESTED.

## Final review and reproduction
- VERIFIED 2026-12-23 remote 435e8a7. A temporary fresh GitHub clone at that revision installed a new venv, passed pip check, Ruff, mypy, Alembic, 7 backend tests (84% coverage), npm ci, audit, lint, build and 2 packaged Playwright tests in 2.4s. SQL confirmed persistence after API restart. No clone changes reported.
- VERIFIED 2026-12-23 synthetic scripts/restore-test.sh recovered one fixture and revision 16b8fa6f65ae into a second disposable database. HPA scaled from one to three Ready API replicas at 190%/70% under a bounded liveness workload. Chromium through Traefik successfully signed in and out with the synthetic operator. Dashboard overflow at 375px was zero. Argo reported Synced Healthy 435e8a7.
- VERIFIED 2026-12-24 GitHub Actions runs [ec827dd](https://github.com/rae230/opshub-platform/actions/runs/51429680070), [b857e62](https://github.com/rae230/opshub-platform/actions/runs/51430331209) and [435e8a7](https://github.com/rae230/opshub-platform/actions/runs/51430515234) completed successfully.
- VERIFIED 2026-12-24 existing Compose containers restarted on retained backend_postgres_data. All healthy. scripts/browser.sh passed 2 tests in 4.1s with the navigation changes.
- BLOCKED authenticated pull request creation. GitHub CLI and API authentication unavailable. GHCR publishing NOT TESTED. No AWS deployment authorized.
- VERIFIED 2026-12-24 delivery revision after 435e8a7. Ruff and mypy clean, Alembic no drift, pytest 7 passed in 4.79s with 84% coverage. Biome and tsc/Vite passed. Packaged Playwright 2 passed in 2.9s including authenticated deep link reload and signed-out protection. SQL confirmed retained incident. Web ui-cb24d68804 built, scanned zero high/critical and imported. Helm lint, rendered Trivy, actionlint, Terraform validate and policy tests passed. Gitleaks full history 21 commits zero detections before commit.

## Main migration · 2026-12-24
- VERIFIED on chore/post-merge-main-migration based on 7c38747. actionlint and Helm lint passed. Kubernetes server dry run accepted deploy/gitops.yaml. Git diff showed identical chart contents at 77f3a0e and 7c38747.
- VERIFIED live kind-opshub-lab Application target changed to main. Hard refresh reported Synced Healthy at 7c387479a6c1d7c0322b93c55e4a0fd64549d440. Pod and PVC UIDs matched before and after. API, web and DB each Ready 1/1. Loopback web root returned 200 and anonymous /api/v1/me returned 401.
- NOT TESTED hosted pull request and post-merge push runs for this change. Check both jobs on the PR and compare the merged main SHA with Argo after owner approval.

## Portfolio demonstration · 2026-12-24
- VERIFIED main push [run 51570745125](https://github.com/rae230/opshub-platform/actions/runs/51570745125) succeeded for e8aadf9. Only main remained after the two previous branches were removed.
- VERIFIED OPSHUB_DEMO=1 bash scripts/browser.sh on docs/portfolio-demonstration passed both tests in 4.7s. The first attempt showed a stale single row after the API inserted fixtures. Reloading the dashboard before assertions produced five rows. Reviewed both Chromium captures for synthetic content. The detail view fit at 375px.
- NOT TESTED hosted checks for this branch until a pull request opens. GitHub reported main unprotected. No protection settings changed.

## V2 incident desk · 2026-12-24
- VERIFIED feature/v2-incident-desk from e8aadf9 with the portfolio work at ab63724. Temporary PostgreSQL upgraded to head. Seven pytest tests passed in 2.93s including roles, trimmed comments, archive restrictions, summary and assignment filtering. Ruff and mypy clean.
- VERIFIED isolated demo Chromium run passed two tests in 5.5s including comment persistence after reload. Vite initially rejected another dev process. Separate test cache and ports fixed it. Reviewed dashboard screenshot. The development API returned ready and the anonymous summary request returned 401.
- VERIFIED npm run lint and npm run build passed. bash scripts/stack-test.sh passed both Chromium tests in 3.2s and retained the incident after API restart. Hosted PR checks pending.

## Resolution analytics after ed7ff27 · 2026-12-24
- VERIFIED isolated PostgreSQL suite 9 passed in 4.53s. Coverage 86% overall, 100% statements in app/sla.py. Ruff security, mypy, Biome lint and TypeScript/Vite build passed.
- VERIFIED browser demo 2 passed in 5.6s after narrowing a selector that matched a hidden filter option. Packaged smoke run 2 passed in 2.6s, incident retained after API restart. Helm lint and Compose configuration passed.
- VERIFIED final API 3c968314c3b2 and web 0aa25ccfe40c images passed Trivy high/critical vulnerability gates, imported into kind. Helm server dry run passed. Live rollout and hosted CI pending PR.

### 2026-12-24 • V2.4 delivery (base be866d9, commit subject “Publish tested Compose images through an opt-in GHCR job”)

- VERIFIED locally — `. scripts/node.sh` then `EXPORT_CI_IMAGES=1 bash scripts/stack-test.sh` passed 2 Chromium tests and retained the incident after API restart in isolated Compose.
- VERIFIED locally — `docker save -o images.tar opshub-api:ci opshub-web:ci`, SHA-256 creation and verification, then `docker load -i images.tar` restored both tags. Trivy image scans with `--scanners vuln --severity HIGH,CRITICAL --exit-code 1` passed for both.
- PARTIALLY VERIFIED — `.tools/actionlint` passed. Hosted artifact transfer, registry permissions, GHCR pushes and cluster pulls NOT TESTED. No promotion performed.

### 2026-12-24 • Separate staging promotion, based on 6409bac

- VERIFIED PR #3 merged d100f48 into 6409bac. GitHub runs 51575130819 and 51575540938 passed verify and infrastructure, publish skipped. kubectl -n argocd get applications showed Synced and Healthy at 6409bac. kubectl top nodes reported 593m CPU and 3347Mi memory at one sample.
- VERIFIED development Alembic current 16b8fa6f65ae at head, backend/.env mode 600. Isolated scripts/test-db.sh, alembic upgrade head, alembic check and pytest -q --cov=app passed 9 tests with 86% coverage. Node 24.24.0 and npm 11.21.3 lint/build passed. bash scripts/stack-test.sh exited 0. Compose web root and internal API /ready returned HTTP 200. Web /ready returned 404 because nginx proxies only /api/.
- VERIFIED local actionlint, Terraform recursive fmt check and validate, Trivy config HIGH/CRITICAL gate on deploy, Helm lint and scripts/check-environments.sh. Both environment renders passed with synthetic staging digests. Empty staging and five unsafe variants rejected.
- PARTIALLY VERIFIED kubectl apply --dry-run=server accepted rendered development resources and deploy/gitops-staging.yaml. No live staging sync, HTTPS login, registry publication or staging rollback tested. Hosted checks for this branch update pending.

### 2026-12-24 • Local staging from e9e4724
- VERIFIED GitHub REST runs 51577851441 and 51578360925 succeeded for 6ae2825 and e9e4724 respectively, both publish jobs skipped. GHCR publication BLOCKED without repository API access.
- VERIFIED scripts/staging-db.sh created a restricted namespace, separate Bound PVC and secrets. Migration completed. scripts/staging-images.sh matched containerd manifests to local digest references. scripts/check-environments.sh and Kubernetes staging server dry run passed. Live sync pending.

- VERIFIED c1a8896 staging synced through Argo CD. scripts/staging-browser.sh passed two Chromium tests in 4.5s over loopback HTTPS including Secure, HttpOnly, Strict and path checks on both cookies. Staging API connected to its own database while TCP to db.opshub.svc was denied. Distinct bound PVs verified.
- VERIFIED scripts/staging-sync.sh c1a8896 lab-v2 then lab-v1 completed both rollouts, each Synced Healthy Succeeded and each with one incident retained. Release annotation rollback only. GHCR image rollback NOT TESTED.

### 2026-12-24 • Monitoring after 0fd1c89
- VERIFIED applied deploy/sre/staging.yaml, dashboard.yaml and rules.yaml. Grafana API via python3 scripts/monitor-check.py returned data for 10/10 panel queries and one Loki log stream after warm-up and synthetic staging requests. Prometheus targets included both jobs. Dashboard pixels NOT TESTED.
- VERIFIED bash scripts/drill.sh observed 0 → 1 → 0 matching Alertmanager alerts on the separate drill service. At this stage the new burn alert itself was NOT TESTED. Six-hour monitoring retention cannot establish monthly compliance. Distributed tracing deferred for the single API.

### 2026-12-24 • Security after 828384c
- VERIFIED isolated pytest --cov=app 15 passed in 6.62s, 87% statement coverage. Ruff lint, security selection, mypy, frontend lint and build passed. scripts/browser.sh passed five Chromium checks in 7.6s. scripts/migration-check.sh preserved the original disabled viewer through upgrade. Earlier scripts/stack-test.sh passed two browser tests and retained the incident after restart with hardened PostgreSQL.
- FAILED local postgres:17-alpine (image f9cf3e1f0066) Trivy HIGH,CRITICAL gate, 51 high and one critical. VERIFIED database/Dockerfile review build zero at that threshold. The running databases were not upgraded. Existing image risk remains open.
- VERIFIED npm audit reported zero. Trivy checks for backend requirements, lab API/web, Terraform, deployment manifests and application Dockerfiles passed at HIGH,CRITICAL. Gitleaks scanned 29 commits with no leaks. Actionlint passed. No AWS changes.

### 2026-12-24 • Reproduction and staging recovery from 46e6cf1
- VERIFIED temporary HTTPS GitHub clone, fresh venv and pip install -r backend/requirements-dev.txt, pip check, npm ci, lint, build, Ruff format/lint/security, mypy, Alembic and 15 pytest passes (6.69s). Reused local NVM, Chromium and OS libraries. No development .env copied.
- VERIFIED scripts/browser.sh 5 passed (6.5s), scripts/stack-test.sh 5 passed (4.6s), retained incident across API restart. Helm environment script and actionlint passed, clone clean. Packaged API and web Trivy high/critical gates passed and generated local CycloneDX reports.
- VERIFIED scripts/db-drill.sh returned five 200, five 503 then five 200 readiness responses. scripts/restore-test.sh restored one incident and revision 16b8fa6f65ae. Terraform fmt -recursive -check, init -backend=false -input=false -lockfile=readonly and validate passed. AWS-0178 medium and AWS-0133 low remain open.
- FAILED original kind PostgreSQL export had the same 51 high and one critical findings. VERIFIED staging-only pg_dump restored into a network-isolated hardened PostgreSQL 17.12 container with two users, one incident and matching revision. scripts/staging-postgres.sh checked matching PostgreSQL versions and rescanned the imported image (zero high/critical), then rolled staging to sha256:21cd58bf5ea61aa3279b5e876681bc5482bbbd74ba1b5d98ba88f4368e5a661e. PVC unchanged, scripts/staging-browser.sh --smoke passed. Development image remains unchanged.

### 2026-12-24 • Hosted verification from f087c89
- VERIFIED local actionlint after adding the implementation branch to push verification. No PR, fork or branch publish permission added. Hosted result pending.

### 2026-12-24 • Final review through ab60e9d

These results supersede the earlier pending staging and monitoring checks.

- VERIFIED GitHub Actions [51580580619](https://github.com/rae230/opshub-platform/actions/runs/51580580619) on ab60e9d. REST jobs showed verify and infrastructure successful and publish skipped. Main [51578360925](https://github.com/rae230/opshub-platform/actions/runs/51578360925) on e9e4724 succeeded. GHCR BLOCKED. No authenticated repository API available for the owner variable, package permissions or PR creation.
- VERIFIED scripts/staging-sync.sh with f087c89 lab-v3, c1a8896 lab-v1 and ab60e9d lab-v3. Each returned Synced Healthy Succeeded. kubectl get deploy confirmed API/web digest prefixes fd5e5771/c75dc3c9 → 742a9dcb/f449bf63 → fd5e5771/c75dc3c9. scripts/staging-browser.sh --smoke passed operator login, cookie flags, forbidden audit, incident presence and post-logout rejection on all three. Both Argo applications remained Synced and Healthy on recheck. Development stayed on e9e4724.
- VERIFIED network policy retest with scripts/lab-policy.sh and equivalent staging checks. An initial combined command exited 1. Separate checks using fully qualified service names confirmed DNS, web to API allowed, web to database denied and staging API to development database denied. The development script passed on rerun.
- VERIFIED Grafana browser review with a loopback forward, authenticated ephemeral Chromium session and a 15-minute view. Initial basic-auth navigation timed out. Session login rendered nine graphs during idle traffic. After two staging smokes, 10 visible graph canvases and zero No data messages. scripts/monitor-check.py returned all ten panel series and one Loki stream. kubectl top nodes sampled 773m CPU and 4019 MiB memory.
- VERIFIED Trivy deploy config gate HIGH,CRITICAL and Gitleaks history through ab60e9d (34 commits, no leaks). PARTIALLY VERIFIED final self-review covered authentication, migrations, Docker, GitOps, metrics, permissions and documentation. No independent human security audit. Interactive VS Code debugging, live burn-alert delivery and AWS deployment NOT TESTED.

### 2026-12-24 • Prometheus rule regression from 4812ee8
- VERIFIED Prometheus 3.17.0 reported the live rule group healthy. The in-pod test could not create temporary storage on its read-only filesystem. Kept that protection intact. Used an isolated container with the same image digest and a temporary writable /tmp. Both the live generated rules and bash scripts/budget-test.sh against the repository spec passed promtool evaluation. No firing alert at 1 minute, one matching warning at 4 minutes and none at 11 minutes. Live delivery of OpsHubBudgetBurn remains NOT TESTED.

### 2026-12-24 · V2.9 registry release from 59fb5df
- VERIFIED [main run 51632811136, attempt 2](https://github.com/rae230/opshub-platform/actions/runs/51632811136/attempts/2) completed verify, infrastructure and publish successfully. Anonymous GHCR requests for the full commit tag and each digest returned matching SHA-256 manifest bytes and Docker-Content-Digest headers. Exact digests are in deploy/chart/values-staging.yaml. Both manifests are publicly readable. No visibility changes made.
- VERIFIED initial staging smoke on ab60e9d, Helm lint and render of the actual published pair, registry selection refusal on the old empty pair, Kubernetes server dry run and Trivy deploy HIGH/CRITICAL gate. Neither GHCR image was present in the node image list before promotion.
- VERIFIED live staging sequence with scripts/staging-sync.sh and scripts/staging-browser.sh --smoke after every sync. be829b0 registry → ab60e9d lab-v3 → be829b0 registry returned Synced Healthy Succeeded three times. Both GHCR pods reported successful pull events and running image IDs matching the published digests. Rollback used the previous preloaded localhost pair fd5e5771 / c75dc3c9. This was not a rollback between two GHCR versions.
- VERIFIED all three HTTPS smoke checks covered operator authentication, cookie flags, forbidden admin audit, retained incident, logout and session rejection. The same data-db-0 volume remained Bound. Temporary HPA metric warnings cleared after rollout. Both deployments were 1/1 available and both Argo applications were Synced and Healthy. Development remained at 59fb5df.
- VERIFIED Trivy image --image-src remote --scanners vuln --severity HIGH,CRITICAL --exit-code 1 passed for both pinned GHCR references. Private registry authentication NOT TESTED. Anonymous read access is confirmed.

### 2026-12-24 · V3.0 from b988179
- VERIFIED scripts/development-recovery.sh restored two independent pg_dump archives in network-isolated disposable PostgreSQL. Checksums passed. Schema 16b8fa6f65ae and users, incidents, events and logins counts matched each source before and after the image switch. No data restore into the originals.
- VERIFIED Compose and kind development stayed on PostgreSQL 17.12. API /ready returned 200 for each. backend_postgres_data and the original opshub/data-db-0 backing volume were retained. Compose image 5b1619db2104 and exported kind manifest 21cd58bf5ea6 passed Trivy HIGH,CRITICAL. scripts/prepare-lab-db.sh rendered the exact checked-in manifest.
- VERIFIED Terraform fmt -recursive -check, init -backend=false -input=false -lockfile=readonly and validate passed. Trivy config infra reported zero misconfigurations after adding flow logs and RDS monitoring. AWS plan, apply and runtime log delivery NOT TESTED.
- VERIFIED registry manifests for b988179 matched their content digests. Both remote Trivy HIGH,CRITICAL scans passed. scripts/stack-test.sh --release passed 5 Chromium checks in 8.7s and retained the incident over API restart. Live Compose API and web healthy with internal readiness 200, UI 200 and anonymous /api/v1/me 401. Helm environment tests, lint, development server dry run and Trivy deploy checks passed.
- VERIFIED Python dependency check, Ruff format/lint/security, mypy, isolated Alembic upgrade/check and 15 pytest cases in 6.15s. Frontend lint/build/audit, 5 Vite browser cases in 5.7s, legacy migration and promtool regression and actionlint passed.
- VERIFIED 5e62348 staging promotion via scripts/staging-sync.sh 5e62348 registry. Argo CD reported Synced Healthy Succeeded. Both successful pull events and ready container image IDs matched 1b3cfcea0366 and 8847278f6651. HTTPS operator login, forbidden audit access, incident presence and session revocation passed via scripts/staging-browser.sh --smoke. scripts/lab-policy.sh passed. Gitleaks history through 5e62348 scanned 39 commits with zero leaks.
- VERIFIED Trivy config --include-non-failures reported AWS-0133 and AWS-0178 as PASS among 90 check results. GHCR manifest checks succeeded anonymously. Registry settings were left unchanged. Development Kubernetes application rollout is BLOCKED pending owner merge. The database and Compose changes have been verified locally.

### 2026-12-24 · Compose follow-up
- FAILED hosted runs 51650843634 and 51651037453. First failure was in Compose and Chromium after three seconds. GitHub returned 403 for detailed job logs. Local source image smoke passed five cases and restart persistence. Removed duplicate security declarations in the disposable image override and added phase annotations to identify future failures without printing environment values.
- VERIFIED both resolved Compose modes still dropped all capabilities, used no-new-privileges, selected the hardened test image and omitted persistent mounts. EXPORT_CI_IMAGES=1 bash scripts/stack-test.sh passed five tests in 3.8s and retained the incident after API restart.

### 2026-12-24 · V3.1 portfolio review from a885737

- VERIFIED PR #7 is in main. [Main workflow 51652769813](https://github.com/rae230/opshub-platform/actions/runs/51652769813) succeeded. Both obsolete branch tips ab63724 and be866d9 were ancestors of main before removal. Local main fast-forwarded to a885737.
- VERIFIED `OPSHUB_DEMO=1 bash scripts/browser.sh` ran five passing Chromium tests in 8.9s with disposable PostgreSQL and synthetic incidents. The dashboard capture remained identical and the timeline was refreshed.
- VERIFIED Argo CD showed both applications Synced and Healthy at a885737 and 5e62348. The read-only checks in docs/demo.md confirmed matching running GHCR digests in both namespaces and distinct bound volumes.
- VERIFIED 32 anonymous staging profile requests returned 401. After warm-up, scripts/monitor-check.py returned all ten Grafana panel queries and one Loki stream. The initial idle budget query had no data. An authenticated Chromium capture confirmed ten visible charts with no empty panels. Reviewed the application and operational screenshots before inclusion.

## Portfolio release validation · 2026-12-24

Source 86363340c4efc46248f5ce1ac753339116b5ea37 (PR #8). Fresh HTTPS checkout on the existing Linux host with a new virtual environment and npm ci. Node tooling and Chromium libraries reused. The API and web sources match the promoted b988179 pair.

| Component | Procedure and result | Status |
|---|---|---|
| Delivery | [Main run 51679080269](https://github.com/rae230/opshub-platform/actions/runs/51679080269) passed verification, infrastructure and publication. Publication did not change the deployment pins. | VERIFIED |
| Isolated application | pip check, Ruff, mypy and pytest passed, 15 tests with 87% statement coverage. Legacy migration check passed. npm lint, build and audit passed. Playwright passed 5 cases on Vite and the same 5 on registry Compose via bash scripts/stack-test.sh --release. Incident retained after API restart. | VERIFIED |
| Recovery | bash scripts/restore-test.sh restored one incident and revision 16b8fa6f65ae in isolation. | VERIFIED |
| Configuration | bash scripts/check-environments.sh linted the chart, rendered both environments and rejected five invalid cases. actionlint and bash scripts/budget-test.sh passed. Terraform fmt, backend-disabled init with read-only lock and validate passed. No AWS execution. | VERIFIED |
| Local delivery | Argo CD applications Synced and Healthy at 8636334 and staging 5e62348. Separate bound database claims, both readiness checks HTTP 200, network policy check passed. Two staging HTTPS smoke passes including login, role checks, retained incident and logout. | VERIFIED |
| Security | Gitleaks history scan clean over 42 commits. Trivy HIGH and CRITICAL gates passed for runtime dependencies, infrastructure, deployment definitions, Dockerfiles, local DB and both promoted and newly published API/web pairs. Limited to scanned inputs and available vulnerability data. | PARTIALLY VERIFIED |
| Telemetry | scripts/monitor-check.py returned data for ten queries and one Loki stream. No long-term availability or external paging test. | PARTIALLY VERIFIED |
| Tagged drill | bash scripts/drill.sh saw zero alerts throughout the outage. EndpointSlice empty but Prometheus still reported up at five-second cadence. Connection reuse is a possible cause. Cleanup restored the api selector. | FAILED |
| Follow-up drill | Patched only the live drill scrape interval to 10s. Compared the additional scrape jobs from helm template monitor with chart 96.9.4 and deploy/sre/values.yaml against the live configuration. Matched. Prometheus reloaded and reported down during the exercise. bash scripts/drill.sh returned 0 → 1 → 0, selector restored. Helm release metadata awaits the next upgrade. | VERIFIED |
| Public release | gh release view, git ls-remote and a fresh HTTPS tag clone confirmed [v3.2.0](https://github.com/rae230/opshub-platform/releases/tag/v3.2.0) published at 22:44 UTC on 8636334. The 10s correction follows this tag. | VERIFIED |

## Documentation review · 2026-12-24

VERIFIED — Reviewed the staged public documentation against main 8af33c9. Checked local Markdown file targets in the edited documents and confirmed operational runbooks and screenshots remain tracked. No runtime changes.

## GUI prerequisite review · 2026-12-27 · base 7b8fa54

- VERIFIED — bash scripts/migration-check.sh retained the inactive legacy viewer. On a separate scripts/test-db.sh instance, alembic upgrade head and pytest -q passed 15 tests. bash scripts/browser.sh passed 5 Playwright cases. Existing PostgreSQL container healthy.
- VERIFIED — bash scripts/check-environments.sh with local Helm passed both renders and rejected five unsafe cases. kubectl get applications -A showed both applications Synced and Healthy. kubectl top nodes reported 1636m CPU and 2961Mi memory. Terraform fmt -check -recursive infra, terraform -chdir=infra validate and actionlint passed.
- VERIFIED — bash scripts/drill.sh observed 0 → 1 → 0 in Alertmanager and restored the selector. bash scripts/budget-test.sh passed synthetic firing, recovery and the additional low-volume and excluded traffic case. This does not establish sustained compliance or external paging.
- VERIFIED — scripts/monitor-check.py initially returned 8/10 nonempty panels. After 50 anonymous development GET /api/v1/me requests (401), rerunning with the Grafana loopback port changed to 13000 returned 10/10 and one Loki stream.

## Browser workspace · 2026-12-27 · based on 90ddecb

- VERIFIED — [run 52107729161](https://github.com/rae230/opshub-platform/actions/runs/52107729161) passed for 90ddecb, covering the prerequisite changes only.
- VERIFIED — Ruff format and lint, mypy app, isolated Alembic upgrade and pytest -q --cov=app passed. 15 tests, 88% aggregate statement coverage. Anonymous service access returned 401 and the viewer received the four-field snapshot.
- VERIFIED — Linux Node 24.24.0, npm 11.21.3, React 19.3.1, Tailwind 4.3.5 and Vite 8.4.5. npm run lint and npm run build passed with nonfatal Lucide client directive bundler warnings. npm audit reported zero vulnerabilities.
- PARTIALLY VERIFIED — bash scripts/stack-test.sh built both images, passed six checks and retained the incident after API restart. The build began before the final access confirmation change. The pinned release lacks workspace routes and keeps the original five checks.
- VERIFIED — OPSHUB_DEMO=1 bash scripts/browser.sh passed six cases after scoping the status selector to the card group. First run matched both a badge and a card. The retest covered access confirmation, catalogue, navigation, filters and 375px layout. Screenshots use five synthetic incidents.

## Public delivery adapters · 2026-12-27 · based on 8fda74a

- VERIFIED — [run 52108185508](https://github.com/rae230/opshub-platform/actions/runs/52108185508) passed for the workspace commit. This precedes the new adapters.
- VERIFIED — Ruff, mypy, isolated Alembic upgrade and pytest -q --cov=app passed 18 tests with 87% coverage. Trivy 0.77.0 fs --scanners vuln --severity HIGH,CRITICAL backend/requirements.txt found zero at these severities. npm run lint and npm run build passed.
- VERIFIED — OPSHUB_PUBLIC_CHECKS=1 bash scripts/browser.sh passed 7 cases. The live provider test observed a numbered Verify link and two SHA-256 manifests. Direct HEAD checks for main 7b8fa54 returned API 6cfd36d91ba2 and web 433422f01010 (digest prefixes). No publication or deployment performed.
- VERIFIED — OPSHUB_PUBLIC_CHECKS=1 bash scripts/stack-test.sh passed all seven cases on source images including a second successful run-list fetch, then retained the incident across an API restart.

## Lab snapshots · 2026-12-27 · based on 210f57f · PR #11

- VERIFIED — bash scripts/lab-observe.sh bound three loopback forwards. Direct Prometheus queries returned one available replica each for api and web in both namespaces. Both API scrape jobs reported up. Argo CD metrics returned Synced and Healthy for both applications. Loki returned structured API records.
- VERIFIED — OPSHUB_DEMO=1 LAB_OBSERVE=true OPSHUB_PUBLIC_CHECKS=1 bash scripts/browser.sh passed eight Chromium cases, including development replicas, both GitOps applications, staging log refusal and development log filtering. The incident screenshots use disposable fixtures. No lab writes or image promotions were made by these views.
- VERIFIED — isolated scripts/test-db.sh, alembic upgrade head and pytest -q --cov=app passed 21 tests with 86% aggregate coverage. Includes anonymous and viewer denial, missing data, namespace separation and log projection. Ruff format, lint, security checks, mypy, npm run lint and npm run build passed.
- PARTIALLY VERIFIED — self-review covered route permissions, read-only queries, outgoing destinations and field filtering. No independent security audit. Monitoring is local and opt-in. Long-term SLO compliance, off-host notification, private registry pulls, GUI deployment, job approvals, cloud delivery and recovery via browser remain unverified.

## Security and database views · 2026-12-27 · based on 02f1271

- VERIFIED — [delivery push 52108657994](https://github.com/rae230/opshub-platform/actions/runs/52108657994), [lab push 52108964294](https://github.com/rae230/opshub-platform/actions/runs/52108964294) and [lab PR 52108971085](https://github.com/rae230/opshub-platform/actions/runs/52108971085) succeeded.
- VERIFIED — isolated pytest -q --cov=app passed 22 tests at 86% coverage. Ruff, mypy, frontend lint and build passed. The new tests preserve a failed step and distinguish missing results. The real projection returned five successful steps from main run 51684591983.
- VERIFIED — the first security browser assertion matched explanatory prose as well as statuses. After requiring five fields and matching the exact status, the combined live lab, provider and demo suite passed eight tests. Administrator access displayed PostgreSQL recovery state. Viewer access was rejected by the API test.

## Configuration previews · 2026-12-27 · based on 49ab72f

- VERIFIED — corrected security status checks also passed on source Compose (7 Playwright cases, retained incident after restart). Isolated PostgreSQL tests for the preview revision passed 22 cases at 87% coverage with Ruff lint, format, security and mypy checks. npm run lint and npm run build passed.
- VERIFIED — OPSHUB_DEMO=1 LAB_OBSERVE=true OPSHUB_PUBLIC_CHECKS=1 bash scripts/browser.sh passed nine cases. The preview exercise covered invalid bounds (422), valid input (200), JSON download, clearing stale results when switching environment, and staging Terraform variable generation.
- VERIFIED — HELM=.tools/linux-amd64/helm bash scripts/check-environments.sh passed both environments, a replica override and three new invalid limit cases. Piping the Helm adapter's JSON into helm template with staging values rendered minimum 2, maximum 3 and SLA hours [2,5,25,73]. Terraform fmt and validate passed on infra. These are separate local checks. The preview API performs input validation only. No cloud plan, apply, GitOps sync or cluster change.
- PARTIALLY VERIFIED — Trivy config deploy returned zero exit status but reported a parsing error for raw chart/templates/services.yaml. Rendered both environments separately with Helm and ran Trivy config --severity HIGH,CRITICAL --exit-code 1 on the output directory. Both reported zero findings. Added a separate rendered workload gate and retained existing scans. actionlint passed.

## Operation engine · 2026-12-27 · base c3f51eb

- VERIFIED — bash scripts/migration-check.sh preserved the inactive legacy viewer. bash scripts/restore-test.sh restored the fixture and new Alembic head 91ac4ea13d02. The initial test run found the old expected revision. Updated that assertion and added checks for both new foreign keys.
- VERIFIED — isolated scripts/test-db.sh with alembic upgrade head and pytest -q --cov=app passed 24 tests with 88% statement coverage. Cases included conflicting submissions, concurrent worker claims, stale claim recovery, cancellation, rejection, self-approval denial, revoked approval and failed verification. Ruff format, lint, security, mypy, npm lint and frontend build passed.
- VERIFIED — bash scripts/stack-test.sh built the source images and passed eight Chromium tests using the restricted runtime role. A separate operator requested review and the administrator approved it. The result persisted through reload and the browser downloaded the approved artifact. Incident retained across API restart.
- VERIFIED — bash scripts/development-recovery.sh restored Compose and kind dumps in network-isolated temporary PostgreSQL instances. Checksums, revision and four original table counts matched. Compared the local database system identity with the Compose container before applying alembic upgrade 91ac4ea13d02 locally. Alembic check returned no pending changes. Counts of users, incidents, events and logins were unchanged and both new tables were readable. No cluster upgrade.
- PARTIALLY VERIFIED — transaction recovery is tested with a stale claim fixture. No live process crash, external deployment or protected provider write is claimed.

## Local pipeline and progress stream · 2026-12-27 · base 47092ec

- VERIFIED — engine [branch run 52116838565](https://github.com/rae230/opshub-platform/actions/runs/52116838565) and [PR run 52116842955](https://github.com/rae230/opshub-platform/actions/runs/52116842955) passed.
- VERIFIED — isolated PostgreSQL pytest -q --cov=app passed 25 tests at 86% statement coverage, including viewer stream denial and completed snapshot delivery. Failure and cancellation tests use an injected step result. Ruff, mypy, frontend lint and build passed.
- VERIFIED — LOCAL_CHECKS=true bash scripts/browser.sh passed nine Chromium cases. The browser submitted and observed a successful local run, including staging rendering. Both active workflow tests reached the stream endpoint with HTTP 200. Direct checks of all five real stages passed. No hosted workflow dispatch or image publication from this control.

## Incident recovery · 2026-12-27 · base 82c1311

- VERIFIED — [pipeline push 52117262754](https://github.com/rae230/opshub-platform/actions/runs/52117262754) and [PR 52117268083](https://github.com/rae230/opshub-platform/actions/runs/52117268083) passed.
- VERIFIED — bash scripts/check-recovery.sh passed one isolated integration case covering stale snapshot rejection, a verified archive, separate restore, replay reconciliation, one retained source incident, one restored incident, two timeline events and denial of DELETE privileges. Added the test to hosted Verify.
- VERIFIED — standard isolated pytest -q --cov=app passed 26 tests at 82% aggregate statement coverage. Ruff, mypy, npm lint and build passed. OPSHUB_TEST_RECOVERY=1 LOCAL_CHECKS=true bash scripts/browser.sh passed ten Chromium cases including the local pipeline and a two-account archive and restore.
- PARTIALLY VERIFIED — recovery targets a separate test database on the same disposable PostgreSQL instance. No live recovery or off-host failover. Only incident and timeline content is included. No real recovery login was provisioned.

## Isolated GUI release · 2026-12-27 · base b1ac9dd

- VERIFIED — [recovery branch](https://github.com/rae230/opshub-platform/actions/runs/52117705092) and [PR](https://github.com/rae230/opshub-platform/actions/runs/52117710812) runs passed. Local pytest -q --cov=app passed 28 tests at 77% statement coverage excluding the explicit recovery and real lab browser runs. Ruff, mypy, frontend build and lint passed.
- VERIFIED — scripts/rehearsal-init.sh created two new namespaces in kind-opshub-lab. Initial database policy denied the migration job. Added that job selector and the retry completed. Trivy flagged KSV-0108 on a temporary ExternalName alias. Removed that rehearsal alias and used a Pod DNS search suffix. Trivy config deploy/rehearsal reported zero HIGH or CRITICAL findings on both revised files. Trivy image with the local vulnerability database passed on API 1b3cfcea and both web digests 8847278f and ad5883eb.
- VERIFIED — the short-lived service account read the rehearsal web Deployment. Direct reads of the development and staging web Deployments and both rehearsal namespaces' Secrets each returned 403.
- VERIFIED — with scripts/lab-observe.sh running, LAB_OBSERVE=true OPSHUB_PUBLIC_CHECKS=1 OPSHUB_TEST_RECOVERY=1 LOCAL_CHECKS=true OPSHUB_ROLLOUT_TEST=1 REHEARSAL_ENABLED=true OPSHUB_DEMO=1 bash scripts/browser.sh passed 13 Chromium cases after the DNS fix. The operator and administrator exercised deployment from zero, scale to two, restart, rollback to ad5883eb, promotion to 8847278f and scale to one. Six reviewed operations completed. Generation 14, one available replica. A loopback forward to the web Service returned HTTP 200 for / and 401 for /api/v1/me. Both Argo CD applications remained Synced and Healthy. Node sample 1108m CPU and 4221Mi memory.
- PARTIALLY VERIFIED — bootstrap fixes were applied during the exercise. The complete corrected bootstrap has not been rerun from empty namespaces. The controlled target is the rehearsal web Deployment only. The backend and database stayed on the reviewed old release. This is not a production or GitOps promotion.

## 27 December 2026 · GUI review and local startup

- Isolated PostgreSQL upgraded to 91ac4ea13d02. All 30 pytest tests passed with 77% aggregate coverage. Ruff formatting, lint, security rules, mypy, actionlint, frontend lint and production build passed.
- Chromium passed 12 source scenarios, including administrator integration checks, live public delivery data, local lab reads, a real local verification run, two-person Helm approval, patch download and isolated incident recovery. The separate Compose browser run passed eight cases including the missing-chart response. The earlier Kubernetes write drill is recorded separately.
- Generated a patch for each environment in separate temporary Git workspaces. Both passed git apply --check and applied successfully. Compared Helm output before and after each change. Only the requested environment changed. The environment validation script passed.
- Launched scripts/workspace.sh --checks twice in succession with disposable identities. Each run returned 200 for readiness and the UI, and 401 for the anonymous profile request. Both temporary database containers exited. The existing Compose database and lab remained running.
- GitHub dispatch used mock HTTP responses for revision changes, workflow integrity and run identity. The browser confirmed the missing-credential state. No manual hosted dispatch occurred. GitHub push and pull request checks are separate evidence.

## 27 December 2026 · Configuration builders

The isolated backend suite passed 31 tests with 78% aggregate coverage. The chart-only worker test used a recording runner to verify the exact selected stages and rejection of an unknown preset. Chromium ran the real full preset. All 12 enabled source browser scenarios passed, including monitoring input changes clearing the preview and a daily calendar recurrence preview. Promtool checked the generated development and staging rule groups in an offline container and accepted one rule in each. No rule was deployed and no calendar import or automatic backup execution was tested. The earlier Compose run also retained its incident after API restart.

## 27 December 2026 · GUI promotion from 2e1a077

- [Main run 52147180142](https://github.com/rae230/opshub-platform/actions/runs/52147180142) passed verification, infrastructure and publication. Docker pulls by full source SHA matched the publish output. The kind node successfully pulled both pinned references. The API digest is `sha256:4c286fa93d86b59e62c4796bbd517978a50868920fb64022e23a75c29e579dbf` and the web digest is `sha256:ef446bf012a768ff9faad0c7bb32e9080040e9538e6eebfefc1ea1440fde23c3`.
- Isolated Compose against the published pair passed all eight Chromium cases with the workspace tests enabled. The incident survived API restart. The isolated backend suite passed 31 tests. Both approved Git patches applied in scratch workspaces and changed only their selected render.
- Before upgrading, private dumps of Compose and both kind databases passed checksum and isolated restore tests. Staging and development advanced from 16b8fa6f65ae to 91ac4ea13d02. Both Jobs completed. PVC identities and counts for users, incidents, events and logins matched. The runtime role could update operation state and insert artifacts but could not update payloads or artifacts. Both temporary network policies were removed. A fresh backup and isolated restore of each database then matched revision and all six counts including operations and artifacts.
- Trivy reported zero high or critical findings on deploy/migrate.yaml. Helm environment checks passed. Comparing renders against development 2e1a077 and staging 5e62348 showed only the release annotations and image references changing. Both existing applications remained Synced and Healthy. The previous staging images passed the HTTPS role, retained incident and logout checks after migration.
- The public workflow integrity check resolved 2e1a077. No dedicated dispatch credential was configured. Live manual dispatch, the new Argo application rollouts and publication of the proposed v3.3.0 tag remain unverified. See the [release gates](gui-release.md).

## 27 December 2026 · GUI rollout acceptance

The owner merged [PR #12](https://github.com/rae230/opshub-platform/pull/12) at `54942dd4d726d4b03459e8ce656dd597a5b56ae0`. The deployed application source remains `2e1a077fe434304577e6f67c9fa4540320fae3fb`. The [merge workflow](https://github.com/rae230/opshub-platform/actions/runs/52155268796) is separate from the earlier image build.

- Development reconciled through Argo CD. After verifying both development rollouts and the pinned images, staging synced to the same configuration commit with pruning disabled. Both applications reported Synced and Healthy. All four Deployments completed rollout. The running container image IDs matched the full registry digests below.
- API `sha256:4c286fa93d86b59e62c4796bbd517978a50868920fb64022e23a75c29e579dbf`
- Web `sha256:ef446bf012a768ff9faad0c7bb32e9080040e9538e6eebfefc1ea1440fde23c3`
- Both database revisions were 91ac4ea13d02. The autoscalers obtained CPU metrics after startup. No database migration or storage replacement was needed during promotion.
- `OPSHUB_GUI_SMOKE=1 bash scripts/staging-browser.sh --smoke` passed over loopback HTTPS using the existing synthetic operator. The API confirmed the role, denied audit access, returned a retained incident and revoked the session on logout. Chromium opened Operations, received an authenticated history array and signed out. This did not submit an operation.
- The dedicated dispatch credential was absent. No manual GitHub workflow was dispatched. The release target is the promotion commit above. Tag publication and public hosting are outside this verification.

## 27 December 2026 · V3.4 GUI workflows from b7ebdcd

- Isolated PostgreSQL with Alembic through 91ac4ea13d02 passed 35 backend tests with 73% aggregate coverage. Ruff formatting, lint, security rules, mypy, frontend lint and the production build passed.
- The separate archive integration suite passed two tests. An injected due time exercised real PostgreSQL archive creation, duplicate suppression and cancellation before the next slot. The test did not wait a calendar week or delete archives.
- Chromium passed all 13 enabled scenarios with local lab reads, public provider checks, local verification, recovery, monitoring proposals and mock planning enabled. Live public responses supplied workflow steps, reviews, release v3.3.0 and registry digests. The first development run lost the registration alert during edits. Clean reruns passed.
- The browser submitted and cancelled a monitoring proposal. A separate backend test approved and regenerated a monitoring artifact. Branch and pull request creation used HTTP test doubles. The missing credential state was verified. No live repository change or workflow dispatch was submitted through the application.
- The Terraform test returned 36 proposed resources using a mock AWS provider. This establishes local template behavior only. It neither read real cloud state nor applied changes.
- Persistent desk startup on loopback returned 200 for the frontend and readiness and 401 for anonymous review history and review status. Three monitoring forwards listened on loopback. The restricted runtime role cannot read Alembic metadata, so the launcher checks for the required application tables. It does not migrate a database.

## 27 December 2026 · V3.4 image promotion candidate

The [main workflow for b8fb540](https://github.com/rae230/opshub-platform/actions/runs/52162282965) passed verification, infrastructure and publication. Full source SHA pulls matched both published digests. The kind node successfully pulled both immutable references.

| Image | Manifest digest |
|---|---|
| API | `sha256:6bddd5967706c0b328ba3c433442995d9af3f9000bcf21d688839ff958476250` |
| Web | `sha256:73a0a167395b3244c6fde7a270dbbf80a75110aab6bb7393c7ac745a08ddbb70` |

- Compose, development and staging backups passed checksums and isolated PostgreSQL restores. Each matched schema 91ac4ea13d02 and six table counts. This promotion requires no new migration.
- The published pair passed ten isolated Compose browser cases with public checks and monitoring proposals enabled, including live Verify jobs, reviews, release history and registry reads. The incident persisted after API restart.
- All 35 isolated backend tests passed. Helm environment checks passed. Both scratch Git patches applied and changed only their selected environment. Render comparisons against b8fb540 changed only the API and web images and release annotations.
- The [release guide](gui-release.md) covers the checkout required for matching Helm baselines and post-merge acceptance. Neither cluster rollout is claimed here. No provider credentials were provisioned or cloud resources changed.

## 27 December 2026 · V3.4 rollout acceptance

[PR #15](https://github.com/rae230/opshub-platform/pull/15) merged at `bb80e95a9f0ceb9a7a44568301f86e071f5c89ea`. Its [main workflow](https://github.com/rae230/opshub-platform/actions/runs/52181474102) passed verification, infrastructure and publication. The deployed images are the reviewed b8fb540 pair listed above.

- Development reconciled first. After its ready pod image IDs matched the chart, staging synced manually to the same commit with pruning disabled. Both Argo CD applications reported Synced and Healthy. All four Deployments rolled out. A repeat check matched the actual running image IDs to the selected manifests, including both staging API replicas at the time of inspection.
- Both databases remained at 91ac4ea13d02. No migration or storage replacement was needed.
- The staging HTTPS smoke check verified login, role boundaries, incident retention and revocation. Chromium verified operator access to Operations history and sign-out. Repeating with `OPSHUB_GUI_SMOKE=1 OPSHUB_PUBLIC_CHECKS=1 bash scripts/staging-browser.sh --smoke` also loaded public reviews, releases and Verify job details inside OpsHub.
- No dedicated workflow dispatch, repository write or persistent recovery integration was configured on the local source API. This acceptance covers a single-node lab. See [company pilot readiness](company-readiness.md) for outstanding production requirements.

## 2026-12-27 · V3.4 release and V4 workspace pilot

Published [v3.4.0](https://github.com/rae230/opshub-platform/releases/tag/v3.4.0) at bb80e95 after the owner merged the acceptance documentation. The V4 branch starts at a84c571. No schema changes.

- Ruff formatting and lint, mypy, 45 pytest cases with 74% coverage on isolated PostgreSQL, frontend lint and build passed.
- Chromium passed 13 lab cases including local verification, approval, monitoring and isolated incident recovery. A duplicate Vite startup encountered the active desk on port 5173. The separate OPSHUB_COMPANY_TEST=1 run passed the company policy case with an administrator and operator.
- Docker Compose validated the company overlay with the sample file and disposable inputs using config --quiet. This checks configuration only. The browser used the development API and web server.
- Synthetic HTTP requests checked credential scoping. No live private repository, corporate identity provider or production failover was tested.

## 2026-12-27 · Microsoft Entra ID pilot

Verified owner merges 8aa7046 and 62ed0b8. A fresh clone of 62ed0b8 passed 46 backend tests, Alembic drift check, frontend build and lint, workflow and chart checks. Both main workflows succeeded. On that revision the company and recovery browser runs passed 11 cases in total.

On the Entra branch, Ruff, security lint, mypy, pip check, frontend lint and build passed. Isolated PostgreSQL passed 48 tests at 76% coverage. Signed synthetic ID tokens and a mocked Microsoft endpoint exercised state, nonce, tenant, audience, issuer, account mapping, role retention, refresh and mapping removal. Chromium passed 11 cases with OPSHUB_TEST_RECOVERY=1 and one separate company case. The Microsoft screen test mocked mode, redirect and denial. The local desk retained local authentication. No tenant credentials, live Microsoft sign-in or MFA policy were tested.

## 2026-12-28 · Team workspace pilot

Confirmed PR #19 merged at 4c8507b and main workflow 52271704371 succeeded. This branch preserves the migration history.

- Ruff formatting, lint, security lint, mypy, frontend lint and build passed. Isolated PostgreSQL passed 57 tests with 76% coverage. Changing only the team audience invalidated an existing session and refresh in a backend test.
- Chromium passed 11 cases with OPSHUB_TEST_RECOVERY=1 and one separate company policy case. A separate team switch case passed against two real Compose projects.
- Ran scripts/team-test.py twice on separate disposable PostgreSQL instances using tmpfs. Two administrators had identical emails and different passwords. Both created incident 1 with different titles. Each list and detail returned its own title. The second API rejected the first password, foreign session reads, refresh and session deletion. Switching from red to blue in Chromium required authentication. Both temporary projects stopped and were removed.
- Ran the add command with a temporary home. Two valid entries succeeded with private file permissions. Duplicate addresses, malformed team names and a URL in place of a repository were rejected. The two-stack test used synthetic bootstrap input. Interactive production onboarding, host isolation, cross-team recovery and live Entra sign-in remain unverified.

## 2026-12-28 · Team recovery and outage drill

PR #20 merged at 1470d5a and hosted main workflow 52273566927 succeeded. No migration changes.

- Isolated PostgreSQL passed 60 backend tests at 75% coverage, including rejection of missing, wrong and ambiguous team bindings. Ruff formatting, lint and security checks, mypy, frontend lint and build passed.
- scripts/check-recovery.sh passed two integration cases covering snapshot consistency, readback, slot reconciliation and cancellation. OPSHUB_TEST_RECOVERY=1 passed 11 Chromium cases including restore counts, next window and refresh.
- scripts/team-test.py passed against two disposable Compose projects with separate source and archive PostgreSQL containers. The red team requested a backup and an isolated restore with a separate approver. The blue team could neither list that archive nor preview it by ID. Retrying setup retained the archive.
- Stopping an initial tmpfs archive container discarded the test fixture. The revised availability drill paused that service. The red API reported archive unavailability while retaining incident access. The blue archive remained accessible. Resuming restored access to the same archive ID. Chromium passed the team switch check. Temporary projects were removed.
- This measured a service interruption on one host. It did not test recovery from disk or host loss, off-host replication, persistent-volume restart or a live production cutover.

## 2026-12-28 · Independent database restore drill

Confirmed PR #21 merged at 1470d5a. Ran scripts/restore-test.sh twice with disposable PostgreSQL clusters. Both runs completed the target phase in 9 seconds including setup and teardown. The repeat explicitly confirmed Docker removed the source container before starting the target. The dump checksum and Alembic drift check passed.

Verified zero restored login sessions, fresh viewer and operator logins under a newly provisioned runtime role, denial of viewer writes and operations access, denial of runtime event deletion, API readiness, assigned incident fields, ordered timeline, pending request and next incident ID. No application worker ran. This is a small same-host synthetic drill. Off-host transfer, full host recovery and production downtime remain untested.

## 2026-12-28 · Encrypted recovery rehearsal

Confirmed owner merge of PR #22 at b8a6ffb. Ran scripts/restore-test.sh with GnuPG 2.4.4 and disposable PostgreSQL clusters. Removed the source plaintext and original container, recovered from the encrypted copy, verified the original checksum and passed both application phases and Alembic drift checks. The target phase took 10 seconds locally. The key and encrypted file were in different temporary directories on one host.

scripts/check-portable-dump.sh passed round-trip, output permissions, wrong key, existing file, key permissions and temporary output cleanup checks. No production records, remote storage transfer, independent key custody or off-host recovery were tested.

The mounted-share adapter passed three local tests via scripts/test_share_backup.py. A real local directory was rejected as unmounted. Fixtures substituted nfs4 and cifs filesystem labels while exercising actual GnuPG and file operations. They checked retrieval, wrong team prefix, plaintext destination rejection and incomplete file rejection. No NFS or SMB mount was available. Server identity, ACLs, network interruption and recovery from another host remain open.

## 2026-12-28 · GUI network share transfers

Verified PR #23 at b680b25 and successful main workflow 52285914184. No database migration changes.

- Backend Ruff, security lint, mypy, 61 tests with 75% coverage on isolated PostgreSQL, frontend lint and build passed. A synthetic transfer test exercised viewer denial, invalid input, missing mount, stale approval, independent review, receipt creation and retrieval. It substituted the filesystem label for the positive cases.
- Chromium passed 12 cases with OPSHUB_TEST_RECOVERY=1. The transfer UI used simulated responses to check preview, cancellation, retrieval and submission. The three standalone share adapter tests also passed.
- Docker Compose config --quiet passed for the optional team share overlay with and without team incident recovery. Built the optional image and exercised the adapter with GnuPG 2.5.22 inside an unprivileged container with networking disabled, a read-only root and a temporary directory labeled as SMB in the test. Retrieved bytes matched the input.
- No real NFS or SMB destination was mounted. The GUI transfers an administrator-staged dump. Automatic full database export, live share access, server permissions and second-host recovery remain unverified.

## 2026-12-28 · Team API failover

Verified owner merge of PR #24 at 5d6d379 and successful main run 52294370001. The new overlay is opt-in. No schema or deployed cluster changes.

- Ruff format, lint, security lint, mypy, 68 tests on isolated PostgreSQL, frontend lint and build passed. Tests distinguish a zero ready count from an invalid or unavailable response. Compose validated all four team variants with the router and optional recovery and share features.
- Trivy initially reported three high findings in the base router image. Rebuilt the pinned image with updated Alpine packages. Trivy reported zero high or critical findings in the rebuilt image and router Dockerfile. HAProxy configuration validation passed.
- Ran scripts/api-failover.py twice against disposable Compose projects. On the patched build the count went from two to one after 3.7 and 3.6 seconds when each API was paused separately. After unpause, two ready instances were observed after 1.4 and 1.6 seconds. Chromium signed in and verified the one-replica warning. The original API session made 10 successful identity reads and one distinct incident write after each failover. Both incident titles were present after recovery.
- Timings include polling and are local observations. Requests during detection can time out. No guarantee of uninterrupted writes, peak capacity, database failover or host recovery was tested. The test removed its temporary containers and network.

## 2026-12-28 · PostgreSQL writer failover

Confirmed owner merge of PR #25 at 0d09237 and successful main workflow 52298227640. The default remains a single database endpoint. No persistent database, migration or cluster changes.

- Backend formatting, lint, security checks, mypy, 71 tests on isolated PostgreSQL, frontend lint and build passed. Chromium passed 13 cases with OPSHUB_TEST_RECOVERY=1. The endpoint label refresh case used simulated routing metadata.
- The initial replication drill found a post-promotion commit waiting for a nonexistent synchronous peer. The corrected harness waits for streaming before setting the source replication policy and explicitly runs its single surviving server without another synchronous standby. Checks accept sequence gaps after promotion and read the new row back by its actual ID.
- Two corrected runs of scripts/postgres-failover.sh used real PostgreSQL streaming replication and FastAPI TestClient. Verified synchronous standby readback, removal of the former writer, liveness 200 and readiness 503 before promotion, then readiness 200, alternate connection, authenticated history and a committed new incident. Primary removal through verified readback took 1.32 and 1.37 seconds on this host. The test containers and temporary networks were removed.
- These timings exclude external failure detection and election. The test harness controlled promotion. No live multi-host availability, network partition handling, automatic rejoin or production performance claim.

## V4 pilot workload and browser controls

On the branch based on dd0e0a7, the isolated backend suite passed 72 tests with 75% coverage. Frontend lint and production build passed. Trivy detected no HIGH or CRITICAL vulnerabilities in the first run's local API, router, web and hardened PostgreSQL images.

Four concurrent authenticated sessions exercised isolated Compose projects on one host. Both runs verified each distinct incident and its timeline. The first used 25 cycles per session. The final script uses 250.

| Incidents | Requests | Seconds | Requests/s | GET p50 / p95 / p99 (ms) | POST p50 / p95 / p99 (ms) |
| ---: | ---: | ---: | ---: | --- | --- |
| 100 | 500 | 3.13 | 159.8 | 20.0 / 33.1 / 55.8 | 26.4 / 47.8 / 58.0 |
| 1,000 | 5,000 | 36.61 | 136.6 | 23.8 / 40.7 / 55.1 | 32.0 / 54.2 / 69.5 |

The larger run completed 3,000 reads and 2,000 writes. See the [pilot procedure and limits](company-readiness.md) for the synthetic workload, tmpfs storage and exclusions. These results do not establish production capacity.

## Application upgrade and rollback rehearsal

Ran `backend/.venv/bin/python scripts/pilot-upgrade.py` against candidate application source 66970d3 and V3.4.0 source bb80e95. The initial test expected a zero count for an absent group. After correcting the empty summary assertion, a fresh run passed all five stages and Compose teardown.

1. The candidate initialized an empty team and returned an empty incident summary.
2. V3.4.0 created a synthetic incident.
3. The candidate read the incident and added a comment.
4. V3.4.0 added another comment and returned both comments in order.
5. The candidate returned the original title, creation event and all three comments after a final write.

Every stage checked the web policy and signed in and out. This was a local source build using current runtime grants, unchanged Alembic history and one continuous tmpfs PostgreSQL instance. It did not test a database downgrade, published artifacts, historical grants or durable restore. See the [rehearsal instructions](company-readiness.md#rehearse-application-rollback).

## Published V4 candidate and local Helm package

[Main run 52340317205](https://github.com/rae230/opshub-platform/actions/runs/52340317205) passed verification, infrastructure and publication for 1355fda36c171a04b0a5913f4356223d77439373. The downloaded images.tar passed the supplied checksum (SHA-256 acf07a2e51ac6b1664311cb2eb27c5f5612837a2be3ea2d655eda9062eadefad). Both GHCR manifest digests matched the publish output. Both registry configuration digests matched the corresponding image configurations in the archive.

The [published rehearsal](pilot-package.md) passed all five stages and teardown with the registry pair and V3.4.0 pinned images. Login, web policy, incident identity and ordered comments survived the application switches on one disposable database. Ruff checks passed. No persistent data was used.

The local 4.0.0-rc.1 chart passed Helm lint and development and staging renders with both candidate references. The archive (SHA-256 715b6c6be8be2c9f99feade3f8de0c63e1acadce6e4943d43cbfcd32e47e2642) and accompanying staging values passed checksum verification. Existing environment checks passed. Deployment testing used Compose. No cluster upgrade, release tag or live corporate integration was performed.

## V4 single-node Kubernetes rehearsal

On 1795f9b, generated a fresh local 4.0.0-rc.1 package and verified its checksums. Two independent kind v0.33.0 clusters (Kubernetes v1.37.0) completed the [pilot procedure](pilot-package.md#exercise-the-package-on-local-kubernetes). Both used a new 1 GiB local PostgreSQL claim and the migration job with V3.4 API image and runtime grants.

- Helm installed V3.4 from bb80e95, upgraded to the candidate with images from 1355fda, rolled back to revision 1 and upgraded again. The API and web deployments matched the expected digest references after all four rollouts.
- The second run also replaced the PostgreSQL pod after the first upgrade. The pod UID changed, the claim UID stayed fixed and the original incident remained accessible.
- Chromium ran same-origin requests through the web service on each revision. Each run checked sign-in, incident creation, three ordered comments across subsequent revisions and HTTP 401 after logout. Both temporary clusters were removed. Ruff, formatting and Node syntax checks passed.

The test used a loopback port forward and synthetic credentials. It did not exercise ingress TLS, external identity, cross-node storage, backup restore or production availability.

## V4 HTTPS ingress and encrypted recovery

On the branch based on e1f452f, two independent [extended kind runs](pilot-package.md#https-ingress-and-encrypted-restore) completed all five stages using the V4 pilot package, Traefik chart 43.3.1 and a fresh certificate per cluster. Each exercised V3.4 installation, upgrade with PostgreSQL restart, rollback, re-upgrade and recovery over HTTPS. Node validated the certificate and hostname. Chromium verified Secure, HttpOnly and SameSite Strict on both cookies and HTTP 401 after logout.

Each run restored an encrypted PostgreSQL archive into a separate StatefulSet with a distinct volume claim. The source pod was offline before the restored API check. The final run explicitly required a nonempty source login table and an empty restored login table before sign-in. Chromium added a fourth comment after recovery and verified the incident title and all five timeline events. Both clusters were removed. Portable dump checks, Ruff, formatting and Node syntax checks passed.

This single-host drill used synthetic records, temporary keys and a local backup file. Corporate ingress, Entra MFA, NFS or SMB storage and host-loss recovery remain unverified.

## 29 December 2026 · V4 RC1 pilot review

[Main verification and publication](https://github.com/rae230/opshub-platform/actions/runs/52509005889) passed at 7c90500. Compared with 1355fda, the backend, frontend, database and deploy/chart trees were unchanged. The [pilot review](v4-pilot.md) retains the previously tested image pair and records the limits of the synthetic exercises.

Ran `OPSHUB_COMPANY_TEST=1 bash scripts/browser.sh` with STACK_URL unset on isolated PostgreSQL. The expanded Chromium case passed domain rejection, operator repository restrictions including direct navigation, incident creation, a status change, comment persistence after reload and administrator session revocation. An initial test missed the return to the list on save. Reopening the incident before commenting corrected the exercise. No real identity provider or private repository was required.

Verified 108 local links across the release notes, readiness, package, GUI, README and roadmap documents. Chromium rendered the staff handout without horizontal overflow at 320, 390 and 1024 pixels and produced a single A4 page. Biome passed on the browser test file.

## 29 December 2026 · Company onboarding panel

Based on a5a5e9b after [main verification](https://github.com/rae230/opshub-platform/actions/runs/52510976974). Ran `OPSHUB_COMPANY_TEST=1 bash scripts/browser.sh` with OPSHUB_TEST_RECOVERY set to 0 and 1 in separate isolated PostgreSQL runs. Both passed. Chromium confirmed that a restricted operator could not open the panel, the administrator could rerun checks and the downloaded JSON matched the expected six labels and timestamp. The first read exercised real disabled and empty recovery database states. Fixtures simulated repository data, provider failure and the configured share response. The company incident handover and end-session checks also passed in each run.

Frontend lint, production build and Biome checks passed. [Onboarding checks](company-setup.md#run-onboarding-checks) are a post-RC1 source change. No live tenant, private repository, NFS or SMB share or external recovery host was verified.

## V4 RC2 local acceptance

29 December 2026. Application source 356d3b8c47b0157fa032a82015b2110671ec95fc from [Verify run 52515092219](https://github.com/rae230/opshub-platform/actions/runs/52515092219). The local release branch selects those images for the pilot chart. No changes to the application, database, workflow or GitOps chart were required. See the [release decision](v4-release.md) for the production evidence still needed.

| Check | Local result |
|---|---|
| Image provenance | The CI archive passed its supplied SHA-256 check. Both GHCR digests matched publish output. Both registry configuration digests matched configuration bytes in the archive. Trivy found no HIGH or CRITICAL vulnerabilities in either application image at scan time. |
| Application checks | Ruff, mypy, frontend lint and production build passed. 72 backend tests passed with 75% coverage. Two recovery integration tests, three simulated share tests and portable dump checks passed. |
| Chromium | 13 browser cases and two company runs passed with isolated PostgreSQL. Entra and share responses used fixtures. A separate Chromium smoke test used the published web and API images, verified the onboarding JSON and signed out. Repository responses in that test were simulated. |
| Published Compose pair | Empty installation, V3.4 incident creation, RC2 upgrade, V3.4 rollback and RC2 re-upgrade passed with ordered comments intact. |
| Kubernetes | Helm lint and both environment renders passed. A fresh kind cluster completed all five HTTPS stages, including replacement of the database pod, rollback, re-upgrade and encrypted restore to another claim. The source pod was offline for the final browser check. Restored sessions were absent. The temporary cluster was deleted. |
| Single-host failover | Both API replica outages preserved the session, reads and distinct writes. After controlled removal of the database writer, the synchronous standby drill verified session, history and a new write in 2.42 seconds. |
| Bounded workload | Four concurrent authenticated sessions completed 5,000 requests in 40.32 seconds (124.0 requests/s). Verified 1,000 distinct incidents and timelines. Read p95 was 47.9 ms across 3,000 GETs. Write p95 was 65.7 ms across 2,000 POSTs. This source-built tmpfs workload is not a production limit. |

SHA-256 values for this run follow. Repackaging the chart may change its archive checksum.

| File | SHA-256 |
|---|---|
| images.tar | `7f784edcd7cb9ac4c582d43448563d6e6450e2b19c9b238933d0499d00c7310d` |
| opshub-4.0.0-rc.2.tgz | `d231fe2e08db0c16a064d5195b75eb2e3bc8f13230738c0eef4a9a79110ee6c7` |
| values-staging.yaml | `ca118cd314cbbc7bad17bd191eb9da8cd000f87fb8f18dd3c421723eb2627297` |
| api.cdx.json | `d290fd1e2eb250251c0961475aa753bb447114672365ff3a23cb2ab8756d57ac` |
| web.cdx.json | `bcfaadd1ffb86aec44fd00e052f0566be408a7cad9965aadec3f48fb9e9ccae4` |

## Native platform checks

On 29 December 2026, extracted the public 8fc613a source ZIP under a Windows directory containing a space. Windows Python 3.15.3 passed all three launcher unit tests. Ran the installer with Windows Python and Docker Desktop (Linux engine 29.10.2, Compose 5.8.1). Interactive administrator setup succeeded. Windows Edge verified sign-in, an incident write and readback, onboarding checks without repository traffic and a direct delivery denial. PowerShell stopped the project and started it with a different port, name and registration policy. Edge verified that the same account and incident persisted. Stopped the isolated test instance and retained the volume.

The [Windows 2025 runner](https://github.com/rae230/opshub-platform/actions/runs/52576562518) also passed the launcher tests and web production build. On [macOS 26.7.3 ARM64](https://github.com/rae230/opshub-platform/actions/runs/52577374899/job/162685020001), three native launcher unit tests, frontend build and Compose configuration validation passed. On the same Mac, the API ran against a fresh PostgreSQL 17 cluster. Chromium completed registration, administrator approval, operator incident creation, status change, comment and reload. The hosted Mac reported no running Docker engine. This covers the native application and configuration. A full Docker Desktop install on a Mac still needs verification.

On [Intel macOS 26](https://github.com/rae230/opshub-platform/actions/runs/52580949708/job/162697406291), the three launcher tests, production web build, native API and Chromium workflow described above, and Compose configuration check passed. The test used a checksum-verified PostgreSQL 17 package after a Homebrew source build timed out. This runner also had no running Docker engine.

## Self-hosted source quick start

On 29 December 2026, the community launcher was tested on Linux with Python 3.12 and Docker Compose 5.8.1. The application changes follow RC2. V3.4 and the existing RC2 image pair do not include them.

- Extracted a ZIP generated from the staged Git tree into a clean directory. With an isolated home directory, `python3 opshub.py` built the three images and prompted for the first administrator. Chromium signed in on port 8080, created and reopened an incident, checked the onboarding report and signed out. No repository calls were made by onboarding. Direct review access returned HTTP 403.
- A second isolated project used a custom name, port and resolution targets. Only the web port was published, on loopback. After stopping, changing name, port and registration policy and starting again, the same administrator reopened the same incident. The record survived a source rebuild. Enabling a sample repository selected administrator-only access and disconnecting restored the repository-free profile. No live integration was asserted.
- Both test stacks were stopped. Their database volumes were retained. The persistent development database and lab were separate from these exercises.
- Three standard-library launcher tests, 73 backend tests, the company Chromium test, frontend lint and build, Ruff and mypy passed. Checked 70 local documentation links. Native Windows, macOS and public network deployment remain untested.

See [self-hosting](self-hosting.md) for setup, isolation and upgrades.

## V4.0.0 Community Edition distribution

The release draft targets [8fc613a5644751d3cf9f1ce2ba78a85de9dd34e5](https://github.com/rae230/opshub-platform/commit/8fc613a5644751d3cf9f1ce2ba78a85de9dd34e5), the merge of PR #34. [Main run 52563698088](https://github.com/rae230/opshub-platform/actions/runs/52563698088) passed verification, infrastructure and publication. A clean checkout passed 73 backend tests, Alembic checks, frontend lint and build, actionlint and chart environment checks.

Downloaded the public source ZIP without repository authentication. All 244 tracked files matched the release revision. Ran the launcher from that archive with a temporary home and a new database volume. Chromium signed in, created and reopened an incident, checked the disconnected repository view and verified HTTP 403 on direct review access. After stopping, rebuilding, renaming, changing port and opening registration, the same administrator reopened the incident. The test project was stopped and the volume retained.

The CI image archive passed its supplied SHA-256 check. The two registry digests matched publication output and both image configurations matched the CI archive. CycloneDX inventories list 81 API components and 72 web components. The launcher builds locally, so these inventories describe the published images only.

| Artifact | SHA-256 |
|---|---|
| OpsHub-4.0.0-source.zip | `324ea7906b0aec809d594b64f5ca2d2a8e788a1c69b9aee7026a2aa5f7e574de` |
| CI images.tar | `336dc940f7bf9ea210e0f5ef54c844addfef6d3d519d52aed7c53efcf26fed06` |
| API manifest | `0e18d5f294830068fc9d772049004ed2db35d1190f98e6328bfa385384a82b5b` |
| Web manifest | `ea2edf65c2bb12ed8010bc92162ac9c7eb1ad7cb8737f14682fcc949be5c5d84` |

Downloaded all six draft attachments and compared them byte for byte with their local originals. All five entries in SHA256SUMS verified. Gitleaks reported no findings on the asset directory. At verification time the release was a draft with no public V4 tag. These results cover the Linux local installer. They do not certify native Windows, macOS or a production deployment. The Helm pilot retains the separate RC2 image pair.

## Service review by severity · 2026-12-29

Based on 881d012. Ruff checks on the changed Python files, frontend lint and production build passed with existing frontend warnings. Two SLA tests passed on a fresh temporary PostgreSQL instance after migrations, covering authentication, deadline states, aggregate totals and assigned versus unassigned work across severities. Chromium passed the registration, operator approval, incident and reload scenario in 6.7 seconds, including opening the severity table and checking the downloaded CSV header, S1 row and omission of the incident title. This is local functional evidence only. After correcting a missing type annotation reported by CI, local mypy passed all 31 app files.

## Workspace help and repository cleanup · 2026-12-29

Based on 6f0f9ed with both service review and investigation merged. Frontend lint and production build passed. All 12 Chromium cases passed in 18.8 seconds against the isolated browser harness with disposable PostgreSQL. Operator and administrator navigation passed. The viewer bookmark test used a simulated read-only profile and empty incident data. Local Markdown targets in README, ROADMAP and the frontend guide resolved.

The [last native matrix on PR 36](https://github.com/rae230/opshub-platform/actions/runs/52582085456) passed Windows, macOS Intel and macOS Apple silicon. This is earlier platform evidence. No Docker Desktop on Mac or live provider acceptance was performed for this cleanup.

## V4.0.0 operations overview and package · 2026-12-29

On the cleanup branch based on 6f0f9ed, frontend lint and the production build passed. All 12 default Chromium tests passed on disposable PostgreSQL, including overview refresh, health readback, service reporting and incident investigation. The separate company access and registration scenario passed. Lab and provider fixtures do not establish live connectivity.

Built a source ZIP from the staged application, extracted it into a new directory and launched a separate loopback instance on port 18351. Interactive administrator setup succeeded. Chromium verified the overview and PostgreSQL 17 response, wrote and reopened an incident, ran onboarding checks with zero repository reads and confirmed direct repository access returned 403. Stopped the instance, changed the display name, opened account requests and restarted on port 18352. The same administrator and incident persisted. Repeated the repository isolation checks, stopped the test instance and retained its volume. Generated CycloneDX inventories from the three local images. This run used Linux containers and does not extend the earlier native platform results to a new Mac Docker Desktop test.
