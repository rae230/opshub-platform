# OpsHub V3.4 company pilot

**Decision — suitable for a supervised evaluation using synthetic data.** Keep the existing production incident, paging and recovery systems in place. The current installation is a single-team lab on one local Kubernetes node. Development and staging share that failure domain.

## What to demonstrate

Give a small operations team separate viewer, operator and administrator accounts. Have an operator triage a synthetic incident, find a workflow result, request a configuration change and explain its status to the next shift. Have another person review it. Verify that viewers cannot change data, requesters cannot approve their own work and the team can find the audit record. Repeat the exercise when a provider is unavailable.

The [GUI guide](gui-operations.md) covers the supported workflows. Public delivery reads use the fixed OpsHub repository. A company needs its own repository and workflow mappings, scoped service identities and access tests before using private projects. The existing staging browser check proves public reads with an OpsHub login. It does not prove private repository access.

## Decisions before a production rollout

| Area | Present evidence | Evidence the company should require |
|---|---|---|
| Identity and permissions | Local accounts, role checks and independent approval | Integrate corporate sign-in and MFA. Test team isolation, joiner and leaver access, emergency access and revocation. |
| Deployment and availability | Two healthy namespaces on one node | Agree uptime and load targets. Test the supported production topology under peak load and during node, database and dependency failures. Verify rollback. |
| Data and recovery | Isolated restores and incident archive tests | Classify data, set retention, agree acceptable data loss and downtime, protect independent backups and time a full recovery including accounts, grants and configuration. |
| Security and audit | Automated scans and application audit events | Review the [trust boundaries](security.md). Separate runtime secrets from migration credentials, manage rotation, configure trusted HTTPS and export audit records to independently controlled storage. Complete a security review. |
| Integrations | Public results and sandboxed operations | Test the company’s private workflows and limited credentials. Exercise denied permissions, stale approvals, partial failures and duplicate delivery. Preserve native branch protections. |
| Operations and support | Lab metrics, incident history and runbooks | Assign service ownership, connect paging, test escalation and after-hours recovery, and agree a patching and support process. |

## Scope of the release decision

V3.4 acceptance covers the [recorded lab checks](validation-report.md). The platform owner should assess the evidence above against the intended user count, data sensitivity, hosting location and business obligations before accepting live workloads. A production pilot requires its own approval. Nothing in this guide authorizes cloud spending, public exposure or migration of business data.

## V4 development update

The [company workspace pilot](company-setup.md) adds a configurable repository, role restrictions and registration controls. Private reads still require acceptance against an approved company repository. The company profile applies to the whole installation. Separate teams still need separate deployments and databases for isolation.

The [team workspace pilot](team-workspaces.md) automates separate local deployments and gives users a workspace menu. Only destination names and origins are listed. Validate host isolation, each team's identity assignments and independent recovery before using real company records. The [Entra pilot](entra.md) still needs live Conditional Access verification.

## Availability boundary

The optional [two-replica team deployment](team-workspaces.md#optional-api-failover) can route around an unresponsive API on one host. Before company rollout, test independent web and routing instances, database promotion with write fencing, recovery on a second host, failure during queued work and a sustained workload against agreed service objectives. Keep an external monitor for outages that prevent the GUI from loading.

The [PostgreSQL drill](runbooks/database-failover.md) verifies runtime reconnection after a controlled promotion. Production acceptance still requires a database manager with reliable writer fencing, independent failure domains and tested rejoin procedures. A single writable survivor has no remaining database redundancy.
