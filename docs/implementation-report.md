# OpsHub implementation report · 24 December 2026

**PARTIALLY VERIFIED** — A production-style portfolio lab. The application, isolated recovery, local GitOps delivery, browser workflows and telemetry have executable evidence. Production certification, public hosting and AWS deployment are outside the verified scope.

## Architecture and release inventory

React and TypeScript run behind Nginx. The same-origin FastAPI API uses SQLAlchemy, Alembic and PostgreSQL. Registration requires approval, access and refresh cookies are HttpOnly, and the server enforces administrator, operator and viewer permissions. Incident workflows include assignment, priority, severity, timeline comments, search, status transitions, archive, audit and SLA reporting. See [architecture](architecture.md) and [security](security.md).

| Area | Observed versions or revision |
|---|---|
| Backend | Python 3.12.3, FastAPI 0.165.0, SQLAlchemy 2.1.9, Alembic 1.20.1, PyJWT 2.15.1 |
| Browser | Node 24.24.0, npm 11.21.3, React 19.3.1, TypeScript 7.1.2, Vite 8.4.5, Playwright 1.66.1 |
| Containers | Docker 29.10.2, Compose 5.8.1, staging PostgreSQL 17.12 |
| Kubernetes | kind 0.33.0, Kubernetes 1.37.0, kubectl 1.36.1, Helm 4.3.3 |
| Infrastructure | Terraform 1.17.3, provider lock in infra/.terraform.lock.hcl |
| Development | Compose and Kubernetes run the b988179 registry pair. At release validation development followed main at 8636334. |
| Staging | Argo CD pinned to 5e62348, images published from b988179, exact GHCR digests in deploy/chart/values-staging.yaml |

## Validation summary

| Requirement | Status | Evidence and limits |
|---|---|---|
| Backend and persistence | VERIFIED | Fresh clone with 15 passing pytest tests and 87% statement coverage. Forward migration retained the original disabled account. Temporary restore recovered the expected revision and incident. |
| UI and containers | VERIFIED | Lint, type check and production build passed. Five Playwright cases passed against Vite and the same five against Compose. Two cases simulate proxy errors. The full registration and incident flow uses PostgreSQL. The packaged workflow retained data over an API restart. |
| Local Kubernetes | VERIFIED | Separate namespaces, secrets and PVCs. API and web rollouts succeeded. Staging HPA scaled from one to three replicas. Policy checks confirmed permitted and denied connections. |
| GitOps | VERIFIED | Argo synced both applications. A real staging image-pair rollback and re-promotion passed HTTPS checks after each sync. TLS was temporary and loopback-only. |
| Monitoring | PARTIALLY VERIFIED | Ten Grafana panels rendered. Prometheus, Loki and Alertmanager returned real data. Drill counts were 0 → 1 → 0. Isolated DB interruption produced 200 → 503 → 200. Synthetic burn firing and recovery passed. Live burn notification and 30-day attainment remain untested. |
| CI | VERIFIED | [Feature verification](https://github.com/rae230/opshub-platform/actions/runs/51580580619) passed on ab60e9d. [Main verification](https://github.com/rae230/opshub-platform/actions/runs/51679080269) verified infrastructure and published both application images on 8636334. |
| Registry | VERIFIED | [Attempt 2](https://github.com/rae230/opshub-platform/actions/runs/51632811136/attempts/2) published both images. Anonymous manifest verification and Kubernetes pulls passed. Private pulls remain untested. Follow [owner setup](ci-cd.md#owner-actions-for-ghcr). |
| Security | PARTIALLY VERIFIED | No high or critical findings on the tested application pair or hardened staging database image. npm audit reported zero. Gitleaks history and staged gates passed. Both development database images passed the HIGH,CRITICAL gate after replacement. |
| AWS | PARTIALLY VERIFIED | Formatting, backend-disabled initialization and validation passed. Flow logs and performance monitoring pass static checks. Runtime delivery is unverified. No plan, apply, paid resources or deployment claim. |
| Editor and review | PARTIALLY VERIFIED | Portable workspace and tasks reviewed. Interactive debugging not tested. Separate self-review and clean clone, no independent human security assessment. |

## Risks and decisions

The original PostgreSQL image scans returned 51 high and one critical finding. The critical package finding was in gosu. Staging now runs as the PostgreSQL user with updated Alpine packages and no gosu. Both development database images were replaced after isolated restore rehearsals. Original volumes and row counts were preserved. See [maintenance procedure](runbooks/development-maintenance.md). Never delete existing volumes. A scan does not establish exploitability or production safety.

Keep the lab private. Single-node availability, ephemeral metrics and logs, manual account verification, concurrent refresh races across browser tabs and stale full-form edits are documented limitations. Distributed tracing was deferred because the application has one service and no downstream RPC chain. Use correlation IDs and structured logs. External paging and long-term monitoring are absent. The local node sampled 773m CPU and 4019 MiB memory. These point samples are not capacity guarantees.

## Run and reproduce

For the running installation open [Compose](http://127.0.0.1:8080). The API root returns JSON. Use a separate browser profile for development. New installations need [local prerequisites and setup](local-development.md) followed by [Compose](docker.md). Use these read-only checks and the authenticated staging smoke from the repository root on the existing lab.

```bash
docker compose -f backend/docker-compose.yml -f backend/stack.yaml ps
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl config current-context
kubectl -n argocd get applications
kubectl -n opshub-staging get pods,pvc
bash scripts/staging-browser.sh --smoke
```

The smoke starts and closes its own TLS listener, creates a login audit event and logs out. It requires the existing ignored staging operator credential. Do not rerun bootstrap. For an independent build use the [learning guide](../LEARNING_GUIDE.md) and [local staging procedure](gitops.md). Study identity and transactions first, then the browser, containers, CI, infrastructure, orchestration, promotion, observability and recovery.

## Handoff

Review [the branch comparison and create a PR](https://github.com/rae230/opshub-platform/compare/main...feature/opshub-full-platform?expand=1). The owner retains merge authority. The workflow has no automatic Git write-back. PR #7 promoted the tested image pair. The [main workflow](https://github.com/rae230/opshub-platform/actions/runs/51652769813) subsequently published a885737. Publication alone does not change the selected digests. See [evidence register](validation-report.md) for commands, individual results and historical failures.
