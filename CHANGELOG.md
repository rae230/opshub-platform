# Changes

## V4.0.0 Community Edition · release preparation

[Quick start](docs/self-hosting.md) · [Publication status](https://github.com/rae230/opshub-platform/releases)

- Open the operations overview for API and database health, incident workload and role-specific links to delivery, infrastructure and recovery.
- Review service targets by severity and export aggregate CSV data. Inspect configured CI runs and lab telemetry inside saved incidents.
- Start a separate operations workspace with `python3 opshub.py`. The launcher prepares PostgreSQL, migrations, private credentials and interactive administrator setup.
- Customize the name, port, registration and SLA targets. Repository access is optional and starts disabled.
- Manage sessions and team workspaces. The administrator can run onboarding checks and download a status summary.
- Optional deployments support Entra sign-in, approved incident archives, encrypted share transfers, redundant APIs and controlled PostgreSQL writer promotion.

The local launcher does not migrate existing V3.4 or developer installations. Keep matching database and workspace backups. The pilot Helm configuration targets RC2. Hosting on a network requires a separate security and recovery review.

## Portfolio v3.2.0 and follow-up
Published 8636334. The subsequent monitoring correction increases only the drill scrape interval to ten seconds. Live alert firing and recovery passed.
## Local environment
Bind PostgreSQL to loopback, protect configuration, pin Linux Node and bootstrap npm reproducibly.
## API
Forward migration, pending enrollment, role enforcement, cookie sessions, incident timeline, telemetry and isolated tests.
## Browser
React workspace with session refresh, incident forms, timeline, administration and Playwright tests.
## Packaging
Non-root application builds, loopback Compose overlay, reverse proxy and isolated stack smoke test.
## CI
Replaced vulnerable base packages and added read-only verification workflow, mypy and security gates.
## AWS reference
Static Terraform validation, private EKS, RDS, ECR and VPC baseline.
## Kubernetes
Single-node Helm workload, dedicated database, policy probe, verified metrics, HPA and rollback.
## GitOps
Restricted AppProject and self-healing Helm application. Promote release annotation to gitops-v1.
### Git rollback
Restore the initial template annotation after verifying the promotion.
## SRE
Add ClusterIP Traefik, Prometheus rules, Grafana dashboard, Loki and Alloy, scoped failure and recovery exercises.
## Review
Bound password memory use, restrict API ingress, pin images, harden read-only workloads and fix first-visit session handling.
## Workspace
Add portable WSL tasks and debug profiles. Promote reviewed b857e62 application builds to kind.
## Delivery
Add authenticated incident deep links, pagination boundary handling, isolated backup rehearsal, architecture, troubleshooting and rebuild guide.

## Main migration
Verify pull requests and main pushes. Reconcile the local Argo CD application from main. Keep topic branches isolated until merge.

## Portfolio
Add a reproducible Chromium walkthrough with synthetic incident data and links to deployment evidence.

## V2 incident desk
Responsive navigation, team status totals, assignment and severity filters, attributed timeline comments and separate development and browser test ports.
## V2 resolution analytics
Configurable continuous-hour resolution targets, queue indicators and SLA filters, team compliance and mean resolution time. Existing event data supplies completion timestamps without migrations.
V2.5 — Added a staging Argo CD project, Helm promotion guards and configuration-driven API rollouts.

## 2026-12-24 · V2.5 through V2.8

- Deployed isolated staging with digest rollback, pinned loopback TLS checks and a hardened PostgreSQL image.
- Added monitoring for staging targets, latency and budget burn.
- Hardened logout and request validation. Expanded negative tests and checked legacy account migration.
- Verified a fresh clone, recovery drills and feature-branch GitHub Actions. Documented residual risks and registry prerequisites.

## 2026-12-24 · V2.9

- Promoted the GHCR API and web manifests for 59fb5df through pinned staging GitOps. Retained the previous offline release for controlled rollback.

## 2026-12-24 · V3.0

- Rehearsed both development database restores and upgraded their images in place on existing storage.
- Pinned the b988179 application release for Compose and Helm. Added an isolated registry-pair browser test.
- Added encrypted VPC flow logging and RDS Database Insights to the static AWS reference.

## 2026-12-24 · V3.1

- Added the five-minute portfolio demonstration, live Grafana and Argo CD captures, delivery and network diagrams, and the verified V3.0 merge result.

## Unreleased
- Test the error budget alert against low traffic, readiness failures and unrelated jobs.
- Add a dark browser workspace, keyboard navigation, team status filters, administrator event history, access confirmation and learning guides.
- Expose an authenticated worker and database snapshot at GET /api/v1/services.
- Inspect public Verify runs and GHCR digests for the latest successful main push.
- Add opt-in lab monitoring for operators and administrators, including namespace-scoped deployment counts, Argo CD status and filtered development logs.
- Show completed main workflow checks, including failed and missing steps, and restrict database statistics to administrators.
- Generate role-restricted Helm and Terraform input previews. Validate API autoscaling limits in Helm while preserving the existing 1–3 default.
- Add a durable PostgreSQL queue and administrator review for versioned Helm values. Upgrade through 91ac4ea13d02 before starting this API.
- Stream operation progress and run a fixed local verification pipeline on explicitly enabled source checkouts.
- Add approved logical incident archives and verified restoration to a separate PostgreSQL database.
- Deploy, scale, restart, roll back and promote a reviewed web image pair through a dedicated local rehearsal namespace with independent approvals.
