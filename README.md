# OpsHub Platform

**[V4 RC2 pilot release notes](docs/v4-pilot.md)** · [V4.0.0 release decision](docs/v4-release.md) · [Printable staff handover exercise](docs/pilot-handout.html) · [Package and recovery rehearsal](docs/pilot-package.md)

**[Team workspaces](docs/team-workspaces.md)** · **[Microsoft Entra ID pilot](docs/entra.md)** · **[V4 company setup](docs/company-setup.md)** · **[Company pilot readiness](docs/company-readiness.md)** · **[Use OpsHub without a repository account](docs/gui-operations.md)** · **[Test the GUI locally](docs/local-review.md)** · [Feature status](ROADMAP.md#gui-programme) · [Operations and approvals](docs/architecture-decisions/005-operations.md)

For existing accounts, use [the persistent source workspace](docs/frontend.md) or [the Compose release](#run-locally). For a separate test database, stop the source workspace first. From this prepared workspace, run `bash scripts/workspace.sh --checks` and open [the sandbox](http://127.0.0.1:5173). Create a disposable administrator at the prompt. Ctrl+C discards the sandbox. The [GUI release guide](docs/gui-release.md) covers the pinned images, migration and rollout.

[Stable release v3.4.0](https://github.com/rae230/opshub-platform/releases/tag/v3.4.0) · [Validation evidence](docs/validation-report.md) · [Monitoring drill correction](docs/observability.md#troubleshoot-an-outage-drill-that-stays-green)

[![Verify](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml)

OpsHub is a self-hosted incident desk for one operations team. Operators can assign incidents, track resolution deadlines and leave a timeline for the next shift. Administrators approve access. Viewers can follow an incident without changing it.

**[Platform walkthrough](docs/demo.md)** · [Architecture](docs/architecture.md) · [Validation results](docs/validation-report.md) · [Run locally](#run-locally)

The platform runs on Docker Compose and in two namespaces on a single-node kind cluster. GitHub Actions tests and publishes the application images. Argo CD deploys the exact image digests selected in Git. The AWS design has been validated statically only.

![Incident dashboard showing five synthetic incidents across four statuses](docs/images/desk.png)

[View the incident timeline](docs/images/timeline.png) · [Reproduce these screenshots](docs/frontend.md#portfolio-demo)

## Engineering walkthrough

| Question | Demonstration | Evidence |
|---|---|---|
| How does a change reach the cluster? | GitHub Actions tests the PR. Argo CD reconciles the chart from main after merge. A reviewed chart change selects the published GHCR digests. | [Main workflow run](https://github.com/rae230/opshub-platform/actions/runs/51652769813) · [GitOps procedure](docs/gitops.md) |
| What happens under load? | A bounded workload increased API replicas from one to three. | [Kubernetes lab](docs/kubernetes.md) · [Validation report](docs/validation-report.md) |
| How does the team detect an outage? | A dedicated drill endpoint triggered and resolved an Alertmanager alert. | [Runbook](docs/runbooks/incidents.md) |
| Can the team recover data? | An isolated restore recovered a synthetic incident and the schema revision. | [Recovery test](scripts/restore-test.sh) |
| Can the API follow a promoted standby? | A disposable two-server drill checks session continuity, history and new writes. | [Database failover](docs/runbooks/database-failover.md) |

## From pull request to running pods

```mermaid
flowchart TD
  PR[Pull request] --> Checks[Tests, security scans and infrastructure checks]
  Checks --> Review[Owner review and merge]
  Review --> Main[main]
  Main --> Build[Verify merged revision]
  Build -->|Publish tested images| Registry[GitHub Container Registry]
  Registry -->|Select manifest digests| Change[Reviewed Helm values change]
  Change -->|Manual sync at pinned revision| Stage[Staging]
  Change -->|After merge to main| Dev[Development]
  Registry -->|Pull by digest| Stage
  Registry -->|Pull by digest| Dev
```

Publishing an image does not deploy it. The [release walkthrough](docs/demo.md#2-trace-the-release) shows why the application source commit, chart commit and running image digest can all differ.

## Inside the lab

Development tracks main. Staging stays at a reviewed revision until a manual sync.

![Argo CD showing the development and staging applications synced and healthy](docs/images/argocd.png)

[View all ten Grafana panels](docs/images/grafana.png) · [Read the traffic and error budget signals](docs/demo.md#3-read-the-signals)

[Inspect network boundaries](docs/architecture.md#network-boundaries) · [Rehearse a rollback](docs/gitops.md) · [Follow an alert](docs/observability.md) · [Set up locally](docs/local-development.md)

## Run locally
Use Ubuntu WSL2, Docker with Compose supporting !override, Python 3.12 with venv, Git, curl and OpenSSL. The preconfigured workspace already has a migrated database and restricted application login. For a **fresh clone**, follow [local setup](docs/local-development.md) through the one-time role and administrator steps first.

From the repository root on an initialized workspace run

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
- [Troubleshooting](docs/troubleshooting.md), [operational limits](docs/implementation-report.md), [roadmap](ROADMAP.md)

Keep services local. The staging images are publicly readable on GHCR. The running services remain local. See [registry delivery and rollback](docs/gitops.md#verified-release-and-recovery). No paid cloud deployment or production certification is implied.
