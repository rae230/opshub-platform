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
- V3.1 — Review the [platform walkthrough](docs/demo.md) and operational screenshots before release preparation.
- V3.2 — Published 8636334. Follow-up corrects drill timing and records the live retest.

## GUI programme · separate from published release tags

- V3.0–3.1 in progress. Shell, filters, local diagnostics, admin events and learning content are available. Search covers commands and incident filters.
- V3.2–3.4 partially implemented. Public Actions and GHCR reads, lab environment selection, Kubernetes replica counts, Argo CD health, request metrics and development log search. Write workflows and broader integration coverage remain open.
- V3.5–3.6 partially implemented. Security step results, database statistics and downloadable Helm and Terraform input previews. Recovery, Git change generation, approved plan execution and other builders remain open.
- V3.7–3.9 pending. Persisted jobs, approvals, onboarding and final verification. Require an independently checked execution record before claiming any privileged integration works.

V3.7 partial · The queue supports reviewed Helm versions with audit, cancellation, retries of interrupted local work and result checks. Remote provider reconciliation and streaming remain open.

V3.5 · Reviewed incident backup and isolated restoration verified. Full database recovery, scheduling and live cutover remain outside the browser. See [the archive runbook](docs/runbooks/incident-archives.md).

V3.3 · The [rehearsal workflow](docs/runbooks/rehearsal.md) is isolated from Argo CD. No production, development or staging control-plane write access is granted. Keep reviewed Git changes and promotion of the queue-capable API separate.
