# OpsHub V4 company pilot readiness

**Decision — suitable for a supervised pilot with synthetic data.** Keep existing production incident, paging and recovery services in place. The published V3.4 release and the V4 development branch have different capabilities. Run the API and web application from the same reviewed revision.

## What a pilot team can try

1. An administrator follows [company setup](company-setup.md) and creates separate [team workspaces](team-workspaces.md) when access boundaries differ. Verify team membership independently before granting access.
2. Give a small group viewer, operator and administrator accounts. Have an operator triage an incident, find a workflow result and submit a configuration proposal. Have another person review it. Follow the decision in **Audit history**.
3. Verify viewers cannot change records, requesters cannot approve their own work, and a team switch requires independent access. End a test session in **People** and verify the user must sign in again.
4. Rehearse [incident recovery](runbooks/incident-archives.md) and inspect the result. Repeat while a dependency is unavailable. Record what the operator sees and how they recover.

See the [GUI guide](gui-operations.md) for daily tasks. Deployment administrators still manage server configuration, identity mappings, storage mounts, dump preparation and keys. Company repository connections are read-only. A successful public workflow check provides no evidence of private repository access.

## Production acceptance

The organization should name an owner for each area, agree acceptance criteria and record the tested revision and environment. Open items below prevent a production readiness claim.

| Area | Evidence available | Still required |
|---|---|---|
| Identity | Local roles, session revocation and [Entra](entra.md) fixtures | Verify real tenant assignments, Conditional Access MFA, emergency access and removal of a user from every team. |
| Team isolation | Separate deployments, databases and sessions tested on one host | Validate host and storage isolation, secrets rotation and independent recovery for the actual teams. |
| Availability | [API replica outage](team-workspaces.md#optional-api-failover) and [controlled database promotion](runbooks/database-failover.md) | Verify independent failure domains, reliable fencing, election and rejoin. Test loss of ingress, a full host and a worker executing an approved operation. |
| Data recovery | Encrypted local rehearsal, simulated network filesystem and isolated restores | Use a real approved share and separate key custody. Recover onto another host, including identity, configuration and grants. Measure downtime and data loss against company targets. |
| Load and monitoring | Bounded local mixed workload below | Agree user count, peak throughput and latency limits. Test sustained traffic, realistic data volume, combined load and failures, external monitoring and paging. |
| Security | Role and browser checks, image scans, application audit events | Review [trust boundaries](security.md), test the actual HTTPS entry point, export audit evidence to independent storage and complete security review. |
| Integrations | Hosted public results and local provider fixtures | Verify approved private repositories, workflow mappings, service identities, limited permissions and stale or repeated requests. |
| Operations | Documented lab drills | Assign support and patch owners, rehearse escalation, rollback and on-call handover. |

## Repeat the bounded workload

Use a Linux pilot host with Docker Compose, the backend development environment and 127.0.0.215 port 8080 free. From the checkout root run

```bash
. scripts/node.sh
backend/.venv/bin/python scripts/pilot-load.py
```

The script creates a disposable Compose project with two API replicas, HAProxy, Nginx and PostgreSQL on tmpfs. It checks browser policies, anonymous access, operator restrictions and replica availability, then runs four concurrent signed-in sessions. Each performs 250 cycles of incident creation, detail lookup, comment creation, timeline verification and summary lookup. Any unexpected status or record fails the run. The script checks the final count, both replicas and logout, then removes the project.

The timed section excludes provisioning, login and logout. It reports client-side latency percentiles separately for reads and writes. The clients run continuously without think time or retries. This short same-host exercise uses synthetic data and omits TLS, remote services and durable disk latency. Use [recorded results](validation-report.md) as a reproducible baseline. Do not infer a maximum user count or production service objective from it.

## Rehearse application rollback

From a clean checkout with the V3.4.0 commit available locally, Docker Compose, and the backend development environment installed, run the following from the repository root.

```sh
. scripts/node.sh
backend/.venv/bin/python scripts/pilot-upgrade.py
```

The script reserves loopback address 127.0.0.216 on port 8080. It initializes a disposable team using the candidate migrations, runtime grants and administrator bootstrap. It builds the older API and web images from V3.4.0 source at bb80e95. It checks the empty candidate installation, creates an incident under V3.4, then adds a comment after each upgrade, rollback and re-upgrade. Each stage starts a fresh session and checks the served browser policy. The database stays running on tmpfs throughout replacement. Compose removes the project on exit.

This exercise covers application compatibility with the current team configuration and shared schema. It stops if tracked Alembic files differ. Changes to migrations require a new recovery plan. Separately verify historical runtime grants, actual published images, durable storage, backups and recovery on a staging installation before deploying. Schedule downtime for application replacement.

## Release decision

See the [V4 pilot package](pilot-package.md) for the pinned registry rehearsal and local Helm archive.

Before a V4 release, identify an exact revision, run required checks, validate packaged images and a clean installation, rehearse upgrades and rollback, and review known limitations. A pilot release must identify which integrations were simulated. Production use needs a separate decision by the company.
