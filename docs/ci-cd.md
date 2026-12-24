# Verification workflow
.github/workflows/verify.yml checks pull requests and pushes to main. GitHub-hosted Ubuntu uses read-only contents access and no persisted checkout credentials. Actions are pinned to commit IDs. Gitleaks and Trivy release archives are checksum pinned. The runner creates disposable test credentials. No environment secrets, deployment token or registry writes are required.

Run actionlint at the root. From backend run ruff format --check app tests, ruff check app tests, ruff check --select S app and mypy app in the development environment. Then reproduce the integration and browser commands in local-development.md and docker.md. Inspect each run in GitHub Actions by SHA. A local pass cannot establish hosted success. SBOMs accompany opted-in release archives. The infrastructure job verifies Terraform and Helm. The verification job scans infrastructure with Trivy.

## Review and handoff
Create a short-lived topic branch from the latest origin/main. Push that branch and open a pull request into main. A topic branch push alone does not trigger Verify. Check both verification and infrastructure jobs against the pull request before the owner merges it. Then confirm the push run on the resulting main SHA and compare that SHA with Argo CD. The post-merge run does not block automatic reconciliation.

## Optional GHCR delivery

Publishing is off by default. Before enabling, confirm package visibility and Actions write access for both ghcr.io/rae230/opshub-api and ghcr.io/rae230/opshub-web. The owner can set the Actions repository variable OPSHUB_PUBLISH to true for subsequent main pushes. Remove the variable to stop future publications. No personal token is needed. Treat release archives as publicly accessible in this public repository.

Verify tags the two running smoke-test images, scans them and saves them with checksums and CycloneDX inventories for one day. Only the publish job receives packages write access. It waits for both jobs, loads the same archive without a checkout, pushes full commit tags and verifies both registry manifests by digest. If either push fails, leave the chart unchanged. One tag may already exist. Rerun **all jobs** because artifacts are scoped to the run attempt.

For promotion, confirm cluster pull access to both digests first. Private packages require separate read access for the cluster. Copy the successful job summary’s images mapping into deploy/chart/values-staging.yaml for manual staging promotion (see gitops.md) or deploy/chart/values.yaml for automatic development sync on a reviewed branch. Run Helm lint and template, then review the rendered image references before opening a PR. Argo follows main after merge. Revert the promotion via PR to roll back, retaining the prior images. Publishing alone leaves the lab unchanged.
