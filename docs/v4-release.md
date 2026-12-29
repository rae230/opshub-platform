# OpsHub V4.0.0 release decision

[Check current published releases](https://github.com/rae230/opshub-platform/releases). OpsHub is public under the [MIT license](../LICENSE). Anyone can try the [local source installer](self-hosting.md) without company infrastructure. The installer and repository-free mode were added after RC2.

## Community release scope

The **OpsHub-4.0.0-source.zip** asset contains the launcher and full source. Extract it, follow [first start](self-hosting.md#first-start) and open **Operations overview**. No repository account is required. The application builds locally. Image inventories describe the tested Linux builds. Rebuilds on different platforms can differ.

The release covers a local single-host workspace. The health panel measures OpsHub itself. It does not discover customer infrastructure. Repository reads are optional, lab diagnostics require separate configuration and deployment rehearsal stays isolated. The source package does not enable cloud provisioning.

Before publication, check the [release page](https://github.com/rae230/opshub-platform/releases) and verify the draft target is a reviewed commit reachable from main. Compare the archive commit in SOURCE.txt with the draft target. Check all files against SHA256SUMS. Keep the approved archive, inventories and checksums together.

An organization adopting OpsHub decides which integrations and availability targets it needs. Entra, NFS or SMB storage and multi-host failover are optional. The company checklist below is for deployment owners who need those capabilities. A community release does not certify anyone's production environment.

## Earlier RC2 pilot artifacts

| Item | Reference |
|---|---|
| Application source | [356d3b8c47b0157fa032a82015b2110671ec95fc](https://github.com/rae230/opshub-platform/commit/356d3b8c47b0157fa032a82015b2110671ec95fc) |
| Published application images | [Verify 52515092219](https://github.com/rae230/opshub-platform/actions/runs/52515092219) and [pinned API and web pair](../deploy/pilot/v4.yaml) |
| Evaluation chart | [Local 4.0.0-rc.2 packaging and rehearsal](pilot-package.md) |
| Prior stable release | [v3.4.0](https://github.com/rae230/opshub-platform/releases/tag/v3.4.0) at bb80e95 |
| Local evidence | [RC2 acceptance results](validation-report.md#v4-rc2-local-acceptance) |

This candidate contains the company onboarding panel. The earlier [RC1 image selection](https://github.com/rae230/opshub-platform/blob/7c9050074663d5639320a67e9b5aeb006923864f/deploy/pilot/v4.yaml) remains available for comparison. The existing GitOps defaults remain unchanged.

## Optional company deployment review

Record a named reviewer, test date, revision, environment, expected result, actual result and a restricted evidence reference for each row in the company change record. Keep secrets, personal data and raw logs out of the repository.

| Reviewer | Evidence needed | Decision |
|---|---|---|
| Identity administrator | Test [Entra](entra.md) with the assigned pilot group. Verify applied MFA in tenant logs, denied access for an unassigned user, session revocation, offboarding across teams and emergency access. | Pending |
| Backup owner | Verify the approved NFS or SMB mount, approved transfer and retrieval, independent key custody and a successful restore to a different host. Record data loss and elapsed time against agreed targets. | Pending |
| Platform owner | Rehearse ingress, worker and host loss across failure domains. Confirm fencing, single-writer promotion, reconnection, safe rejoin and no duplicated approved operation. | Pending |
| Security and integration owners | Review team isolation, service permissions, key rotation, private repository reads, trusted company HTTPS and independent audit retention. | Pending |
| Service owner | Accept sustained load, external alert delivery, support handover, rollback and the remaining [production checks](company-readiness.md#production-acceptance). | Pending |

## Company promotion after acceptance

1. Confirm all evidence covers the proposed application revision and image digests. Resolve gaps or repeat affected tests if the artifacts change. Obtain the company release decision and record it with the approved change.
2. Prepare the stable chart at version 4.0.0 with the reviewed pair and matching staging values. Verify the final renders, checksum, installation and rollback using the final package. Keep the local RC2 archive separately identified.
3. Review the exact upstream tag and successful required checks. Compare its application source against the tested revision. Bind the final chart, checksums and both CycloneDX inventories to the internal release record.
4. Verify downloaded assets and checksums. Keep the previous release and approved recovery copy available. Deployment and GitOps promotion are separate changes.

## Deployment notes for existing installations

OpsHub V4 adds company workspaces, restricted repository reads, Microsoft Entra sign-in, administrator session controls and a guided onboarding report. Operators can manage incidents without a personal repository account. Team deployments can use reviewed incident archives, encrypted backup transfers, redundant API replicas and reconnection to a promoted PostgreSQL writer.

Use [company setup](company-setup.md) and [team provisioning](team-workspaces.md) to configure each deployment. Verify access separately in each team. Entra mode replaces password sign-in for the workspace. MFA enforcement belongs to the tenant. Backup preparation, mounts, key custody and database election require deployment administration.

Before upgrading, preserve the current chart, matching values and a verified recovery copy. The V3.4 application rollback exercise used unchanged Alembic history. Reassess compatibility if migrations or grants change. Keep customer-facing incident response on the existing service until the deployment owner accepts the rollout.
