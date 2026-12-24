# OpsHub Platform

[![Verify](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml)

OpsHub is an incident desk for a single operations team. An administrator approves access, operators triage incidents, and viewers follow each status change. The same application runs in Docker Compose and a local Kubernetes lab. The Terraform AWS design has passed static validation only.

![Incident dashboard showing five synthetic incidents across four statuses](docs/images/desk.png)

[View the incident timeline](docs/images/timeline.png) · [Reproduce these screenshots](docs/frontend.md#portfolio-demo)

## Engineering walkthrough

| Question | Demonstration | Evidence |
|---|---|---|
| How does a change reach the cluster? | GitHub Actions tests the PR. Argo CD reconciles the chart from main after merge. Lab images are loaded separately. | [Main workflow run](https://github.com/rae230/opshub-platform/actions/runs/51578360925) · [GitOps procedure](docs/gitops.md) |
| What happens under load? | A bounded workload increased API replicas from one to three. | [Kubernetes lab](docs/kubernetes.md) · [Validation report](docs/validation-report.md) |
| How does the team detect an outage? | A dedicated drill endpoint triggered and resolved an Alertmanager alert. | [Runbook](docs/runbooks/incidents.md) |
| Can the team recover data? | An isolated restore recovered a synthetic incident and the schema revision. | [Recovery test](scripts/restore-test.sh) |

## Architecture

[Learning guide](LEARNING_GUIDE.md) · [Evidence register](docs/validation-report.md) · [Architecture](docs/architecture.md) · [Actions](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml)

```mermaid
flowchart LR
  Browser --> Web[Nginx and React]
  Web --> API[FastAPI]
  API --> DB[(PostgreSQL)]
  Repo[GitHub main] --> CI[Checks and smoke tests]
  Repo --> Argo[Argo CD]
  Argo --> Helm[Helm workloads]
  Helm --> Web
  Helm --> API
  Prom[Prometheus] --> API
  Prom --> Alerts[Alertmanager]
  Dash[Grafana] --> Prom
  Dash --> Loki
  Alloy --> Loki
```

## Run locally
Use Ubuntu WSL2, Docker with Compose supporting !override, Python 3.12 with venv, Git, curl and OpenSSL. The preconfigured workspace already has a migrated database and restricted application login. For a **fresh clone**, follow [local setup](docs/local-development.md) through the one-time role and administrator steps first.

From this workspace run

```bash
cd backend
docker compose -f docker-compose.yml -f stack.yaml ps
docker compose -f docker-compose.yml -f stack.yaml -f release.yaml up -d --no-build --wait
```

Open [the incident desk](http://127.0.0.1:8080). On an initialized database with no administrator run `.venv/bin/python -m app.bootstrap` once in backend. This creates a new identity interactively. Keep an existing administrator if already configured. Never reuse lab credentials. Public registrations await an administrator's approval under People.

## Demonstration
1. Open a separate browser profile, request access and return to the admin session to activate the new operator.
2. Sign in as the operator, create an incident, assign it, move it through investigating and resolved, then inspect the timeline after reload.
3. Compare a viewer session and an operator session. Review the authorization tests under backend/tests.
4. Follow [Kubernetes access](docs/kubernetes.md), [GitOps reconciliation](docs/gitops.md), [observability](docs/observability.md) and the [failure exercises](docs/runbooks/incidents.md). Compose, kind development and kind staging have independent data.

See the [implementation report](docs/implementation-report.md) for the verified staging revision, development database recovery evidence and release boundaries.

## Engineering references
- [Backend](docs/backend.md), [frontend](docs/frontend.md), [containers](docs/docker.md) and [CI](docs/ci-cd.md)
- [Security boundaries](docs/security.md), [AWS and cost assumptions](docs/terraform.md), [decisions](docs/architecture-decisions/)
- [Troubleshooting](docs/troubleshooting.md), [interview questions](docs/interview-preparation.md), [remaining work](PROGRESS.md)

Keep services local. The staging images are publicly readable on GHCR. The running services remain local. See [registry delivery and rollback](docs/gitops.md#verified-release-and-recovery). No paid cloud deployment or production certification is implied.
