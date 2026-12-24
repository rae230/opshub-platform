# Handoff · 24 December 2026

V3.0 is partially verified. The live development PostgreSQL images were replaced on the original volumes. Isolated restores, schema and table counts, scan gates and API readiness passed. Private local dumps are under ignored .tools/recovery.* and must never be committed. They are not off-host backups.

Compose and staging use the b988179 GHCR pair. Staging is pinned to 5e62348. Kubernetes development still follows main. The owner must review and merge the PR before that application rollout. The database is outside Argo ownership. Do not reinitialize any namespace or volume.

## Remaining checks

1. Review the branch comparison and checks in docs/implementation-report.md. Confirm development Argo health, images, PVC and readiness after merge. Do not deploy a new commit tag automatically.
2. The verified GHCR manifests are anonymously readable. Decide separately whether to configure private pulls. No visibility setting was changed.
3. Terraform checks now pass for flow logs and RDS monitoring. No AWS provisioning, planning or runtime delivery verification was performed.
4. Interactive editor debugging, private package pulls, off-host monitoring and live burn notification remain unverified. See docs/validation-report.md and docs/runbooks/development-maintenance.md.
