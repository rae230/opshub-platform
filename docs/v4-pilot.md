# OpsHub V4 RC1 · Pilot release notes

Reviewed 29 December 2026. **Ready for a supervised evaluation with synthetic data.** Keep real incident response, paging and backups on the established company systems. [V3.4.0](https://github.com/rae230/opshub-platform/releases/tag/v3.4.0) remains the stable release.

## Choose the right installation

| Goal | Start here | What to expect |
|---|---|---|
| Try a handover as a staff member | Open the team URL supplied by your administrator. Use the [printable exercise](pilot-handout.html). | OpsHub handles sign-in and daily work. Staff need no repository login. |
| Use existing local credentials | Return to the [persistent desk](frontend.md) with its original database. | The disposable sandbox and each team have separate accounts. Entra-enabled workspaces use Microsoft sign-in. |
| Evaluate company access | Follow [company setup](company-setup.md) for one team or [team workspaces](team-workspaces.md) for separate deployments. | New registration starts closed in the company overlay. Give each test participant their own account. Keep local HTTP on loopback. |
| Rehearse the application release | Follow the [package guide](pilot-package.md) on a disposable host. | The chart tests deployment and recovery. It does not provision a company tenant, identity mappings or a network share. |

## What changed since V3.4

- **People and access.** Administrators can end sessions. Optional [Entra sign-in](entra.md) uses explicit account mappings. Each team has separate users, data and sessions. Repeat access removal in every team.
- **Repository visibility.** Company mode restricts repository reads by role. The initial admin-only policy hides results from operators and viewers. Hosted dispatch, registry mapping and repository writes are disabled in this mode.
- **Recovery and availability.** Team deployments support optional [incident archives](runbooks/incident-archives.md), approved transfers of prepared backups and redundant API instances. A [database failover drill](runbooks/database-failover.md) exercised reconnection after controlled promotion. Deployment staff still manage credentials, storage, database promotion and recovery.

## Release record

The candidate is a locally built Helm package named `4.0.0-rc.1`. The [image pair](../deploy/pilot/v4.yaml) comes from [1355fda](https://github.com/rae230/opshub-platform/actions/runs/52340317205). The rehearsal tools and evidence were reviewed at `7c90500`. The application sources and default chart did not change between these revisions. No V4 tag or change to the default deployments accompanies this review.

[Registry checks](validation-report.md#published-v4-candidate-and-local-helm-package) and [Kubernetes rehearsals](validation-report.md#v4-single-node-kubernetes-rehearsal) covered installation, application rollback and re-upgrade with the shared schema. [HTTPS and restore checks](validation-report.md#v4-https-ingress-and-encrypted-recovery) used a temporary certificate, synthetic records and a separate volume on one host. The network share tests simulated filesystem types. Microsoft sign-in used fixtures. These exercises do not establish company production capacity or recovery times.

## Decide whether to continue

Give the pilot lead the workspace, revision, role, date, expected result and actual result for each exercise. Record blocked integrations separately. Never attach credentials, cookies, raw logs or database dumps.

Stop the exercise for cross-team access, unexpected write permissions, failed session revocation, missing history or an unverified restore. Preserve the affected data, pause further changes and notify the deployment owner. For a failed upgrade, use the previous chart and matching values only after checking schema compatibility and the recovery copy. Leave production systems unchanged.

Before introducing real data, assign named owners to the [production acceptance checks](company-readiness.md#production-acceptance). Review evidence for tenant MFA and offboarding, real share recovery on another host, ingress and host failure, service permissions, monitoring, load and on-call support. Record a separate company decision.
