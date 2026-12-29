# OpsHub

OpsHub is a self-hosted operations workspace for incident response, service health and software delivery. Start locally, track deadlines and investigate incidents from one interface. Connect a repository for read-only delivery results. Kubernetes, GitOps and log views require configured lab services. [MIT licensed](LICENSE).

## Quick start

Install Python 3.9+ and Docker with the Compose plugin supporting `!override`. Start Docker. [Download the source ZIP](https://github.com/rae230/opshub-platform/archive/refs/heads/main.zip), extract it and open a terminal in the folder containing `opshub.py`. On Windows you can use PowerShell with Docker Desktop in Linux container mode. Run `py -3 opshub.py` instead of the command below. See the [platform notes](docs/self-hosting.md#platforms).

```sh
python3 opshub.py
```

The first start downloads build dependencies, prepares PostgreSQL and asks you to create your administrator. Choose a password of 12–128 characters. Open **[http://127.0.0.1:8080](http://127.0.0.1:8080)** and sign in. No GitHub account, cloud subscription, Python packages on the host or Kubernetes cluster are required.

**Workspace help** opens task shortcuts for your role from the sidebar.

**Try it:** Select **New incident**, enter a title and save. Reopen the incident from the list to assign it or add a comment. Use **People** to review account requests if you enable registration.

### Make it yours

```sh
python3 opshub.py start --name "Orbit Support" --port 8088 --sla 2 6 18 48
```

The new address is [http://127.0.0.1:8088](http://127.0.0.1:8088). Preferences persist. Use `python3 opshub.py stop` to stop it, `python3 opshub.py` to resume and `python3 opshub.py --help` for options.

The launcher creates a separate workspace on this computer. Existing lab accounts stay with their original database. Registration and repository integration start disabled. Keep local HTTP on loopback. See the **[self-hosting guide](docs/self-hosting.md)** for customization, upgrades, backups and deployment boundaries.

[Latest published release](https://github.com/rae230/opshub-platform/releases/latest) · [V4 release status](docs/v4-release.md) · [Contributor guide](CONTRIBUTING.md) · [License](LICENSE)

For a fixed version, use the **OpsHub-4.0.0-source.zip** asset when available on the [releases page](https://github.com/rae230/opshub-platform/releases). The main branch changes over time. V3.4 predates the launcher.

[![Verify](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/rae230/opshub-platform/actions/workflows/verify.yml)

## Optional deployments and development

**[Operator guide](docs/gui-operations.md)** · [Architecture](docs/architecture.md) · [Validation results](docs/validation-report.md) · [Local launcher](#quick-start) · [Existing developer stack](#run-locally)

The platform runs on Docker Compose and in two namespaces on a single-node kind cluster. GitHub Actions tests and publishes the application images. Argo CD deploys the exact image digests selected in Git. The AWS design has been validated statically only.

![Incident dashboard showing five synthetic incidents across four statuses](docs/images/desk.png)

[View the incident timeline](docs/images/timeline.png) · [Reproduce these screenshots](docs/frontend.md#product-screenshots)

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

Publishing an image does not deploy it. The [GitOps guide](docs/gitops.md) shows why the application source commit, chart commit and running image digest can all differ.

## Inside the lab

Development tracks main. Staging stays at a reviewed revision until a manual sync.

![Argo CD showing the development and staging applications synced and healthy](docs/images/argocd.png)

[View all ten Grafana panels](docs/images/grafana.png) · [Read the traffic and error budget signals](docs/observability.md)

[Inspect network boundaries](docs/architecture.md#network-boundaries) · [Rehearse a rollback](docs/gitops.md) · [Follow an alert](docs/observability.md) · [Set up locally](docs/local-development.md)

## Run locally

For a new personal workspace, use the [quick start](#quick-start). The following instructions are for an existing developer stack. [Persistent source workspace](docs/frontend.md) · [Disposable GUI sandbox](docs/local-review.md) · [Team workspaces](docs/team-workspaces.md) · [Company setup](docs/company-setup.md) · [Entra pilot](docs/entra.md) · [GUI guide](docs/gui-operations.md) · [V4 pilot](docs/v4-pilot.md)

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
