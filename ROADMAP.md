# Delivery sequence
0. Restore local DB and Linux tooling.
1. Secure API, migrations and isolated integration tests.
2. React workspace and real browser tests.
3. Build non-root images and exercise Compose persistence.
4. CI gates and registry delivery.
5. AWS reference modules and offline validation only.
6. Local Kubernetes, policy tests and Helm rollback.
7. Argo CD sync and drift exercise.
8. Observe traffic, alert and recover.
9. Security review, scan and remediate.
10. VS Code tasks and debugging.
11. Fresh clone, documentation and independent review.
See the [validation register](docs/validation-report.md) for verification results.

## Release status · 24 December 2026

- V2.5 local staging, digest promotion and rollback verified. GHCR delivery followed in V2.9. Private pulls remain untested.
- V2.6 Grafana, Loki, metrics, SLO rules and separate failure drill verified locally. Synthetic burn evaluation passed. Long-window compliance and live burn delivery remain unproven.
- V2.7 session hardening, isolated migration tests and staging database upgrade verified. Development remediation followed in V3.0.
- V2.8 fresh-clone and hosted verification passed on the revisions in docs/validation-report.md. Merged by the owner.
- V2.9 verified registry publication, digest promotion and local fallback. Keep development promotion and package visibility changes separate.
- V3.0 development storage preserved, database replacements verified, registry pair deployed to Compose and staging, AWS static findings resolved.
- V3.0 follow-up — PR #7 merged. Both Kubernetes environments use the reviewed b988179 application pair.
- V3.1 — Review the [operator guide](docs/gui-operations.md) and operational screenshots before release preparation.
- V3.2 — Published 8636334. Follow-up corrects drill timing and records the live retest.

## GUI programme

The GUI milestones below are independent of release tags. Start with the [local walkthrough](docs/local-review.md). See the [validation register](docs/validation-report.md) for scope and results.

| Milestone | Available | Boundary or remaining work |
|---|---|---|
| 3.0–3.1 | Role-aware workspace, incident desk, catalogue, diagnostics and integration checks | Integration setup still needs host configuration |
| 3.2 | Public Actions and GHCR reads, three local pipeline presets, reviewed Verify dispatch | Default-branch trigger merged. Hosted dispatch still needs a dedicated credential. Publication stays in CI |
| 3.3 | Lab and Argo CD views, approved Git patches, [rehearsal deployment](docs/runbooks/rehearsal.md), scaling, restart and rollback | Review patches in Git. No direct writes to GitOps environments |
| 3.4 | Metrics, development log search and health | Monitoring and alert drafts require Git review and external deployment |
| 3.5 | Security step outcomes, database statistics, approved four-run backup schedules, calendar reminders, [incident backup and isolated restore](docs/runbooks/incident-archives.md) | Full database recovery and cutover remain operator procedures |
| 3.6 | Helm and alert reviews, Terraform input builder and offline mock plan | No cloud execution or general pipeline editor |
| 3.7 | Persistent operations, approvals, cancellation, progress events, audit and adapter-specific recovery | Ambiguous hosted dispatch requires manual reconciliation |
| 3.8 | Learning material and [guided local sandbox](docs/local-review.md) | External credential onboarding remains manual |
| 3.9 | Isolated tests, Chromium workflows and hosted CI | [Development and staging rollout](docs/gui-release.md) verified at bb80e95. Live dispatch remains unverified |

## V3.4 lab acceptance

[In-app workflows](docs/gui-operations.md) cover Verify job inspection, reviews, releases, configuration proposals, recurring archives and mock planning. Live repository writes require service credentials. Owner merges, automatic archive deletion and cloud apply remain outside the GUI.

## V4 company pilot

The [RC2 pilot review](docs/v4-pilot.md) covers the published image pair and local Helm package. Single-host HTTPS rehearsals verified application rollback and encrypted database restore onto a separate volume. The [production acceptance register](docs/company-readiness.md#production-acceptance) tracks the remaining company checks.

The [first milestone](docs/company-setup.md) covers one installation, registration policy and role-restricted repository reads. Next, verify the company's identity provider, MFA enforcement and account removal. Test isolation between teams before sharing an installation. Track recovery, availability and operational acceptance in [company readiness](docs/company-readiness.md).

The [team pilot](docs/team-workspaces.md) separates accounts, data and sessions by deployment and links the workspaces in the GUI. Next acceptance steps include live [Entra](docs/entra.md) policy checks, independent team recovery and coordinated offboarding. Shared-database tenancy is outside the tested design.
