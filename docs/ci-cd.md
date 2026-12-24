# Verification workflow
.github/workflows/verify.yml checks pull requests and pushes to main. GitHub-hosted Ubuntu uses read-only contents access and no persisted checkout credentials. Action refs resolve to v6 commit IDs. Gitleaks and Trivy release archives are checksum pinned. The runner creates disposable test credentials. No environment secrets, deployment token or registry writes are required.

Run actionlint at the root. From backend run ruff format --check app tests, ruff check app tests, ruff check --select S app and mypy app in the development environment. Then reproduce the integration and browser commands in local-development.md and docker.md. Inspect each run in GitHub Actions by SHA. A local pass cannot establish hosted success. SBOMs are generated on the runner without artifact upload. The infrastructure job verifies Terraform and Helm. The verification job scans infrastructure with Trivy. GHCR publication is not configured.

## Review and handoff
Create a short-lived topic branch from the latest origin/main. Push that branch and open a pull request into main. A topic branch push alone does not trigger Verify. Check both verification and infrastructure jobs against the pull request before the owner merges it. Then confirm the push run on the resulting main SHA and compare that SHA with Argo CD. The post-merge run does not block automatic reconciliation.
