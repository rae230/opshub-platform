# Verification workflow
.github/workflows/verify.yml checks pull requests and pushes to main or feature/opshub-full-platform. GitHub-hosted Ubuntu uses read-only contents access and no persisted checkout credentials. Actions are pinned to commit IDs. Gitleaks and Trivy release archives are checksum pinned. The runner creates disposable test credentials. No environment secrets, deployment token or registry writes are required.

Run actionlint at the root. From backend run ruff format --check app tests, ruff check app tests, ruff check --select S app and mypy app in the development environment. Then reproduce the integration and browser commands in local-development.md and docker.md. Inspect each run in GitHub Actions by SHA. A local pass cannot establish hosted success. SBOMs accompany opted-in release archives. The infrastructure job verifies Terraform and Helm. The verification job scans infrastructure with Trivy.

## Review and handoff
Create a short-lived topic branch from the latest origin/main. Push that branch and open a pull request into main. The authorised implementation branch also runs verification before a PR exists. Push and PR runs can overlap. Only opted-in main pushes can publish. Check both verification and infrastructure jobs against the pull request before the owner merges it. Then confirm the push run on the resulting main SHA and compare that SHA with Argo CD. The post-merge run does not block automatic reconciliation.

## Optional GHCR delivery

Publishing is enabled for this repository as demonstrated by [main attempt 2](https://github.com/rae230/opshub-platform/actions/runs/51632811136/attempts/2). It is off by default in a fresh repository. Before enabling, confirm package visibility and Actions write access for both ghcr.io/rae230/opshub-api and ghcr.io/rae230/opshub-web. The owner can set the Actions repository variable OPSHUB_PUBLISH to true for subsequent main pushes. Remove the variable to stop future publications. No personal token is needed. Treat release archives as publicly accessible in this public repository.

Verify tags the two running smoke-test images, scans them and saves them with checksums and CycloneDX inventories for one day. Only the publish job receives packages write access. It waits for both jobs, loads the same archive without a checkout, pushes full commit tags and verifies both registry manifests by digest. If either push fails, leave the chart unchanged. One tag may already exist. Rerun **all jobs** because artifacts are scoped to the run attempt.

For promotion, confirm cluster pull access to both digests first. Private packages require separate read access for the cluster. Copy the successful job summary’s images mapping into deploy/chart/values-staging.yaml for manual staging promotion (see gitops.md) or deploy/chart/values.yaml for automatic development sync on a reviewed branch. Run Helm lint and template, then review the rendered image references before opening a PR. Argo follows main after merge. Revert the promotion via PR to roll back, retaining the prior images. Publishing alone leaves the lab unchanged.

## Owner actions for GHCR

1. In GitHub open the repository, then Settings → Secrets and variables → Actions → Variables → New repository variable. Set OPSHUB_PUBLISH to true. No token belongs in this variable.
2. For each existing package opshub-api and opshub-web check Package settings → Manage Actions access. Grant rae230/opshub-platform write access if missing. Check that repository or organisation policy permits package creation. The verified pair is currently readable anonymously. For a private deployment, arrange authenticated pulls before restricting visibility. The workflow uses the job-scoped GITHUB_TOKEN.
3. After owner review and merge inspect the main push in Actions → Verify. Both checks must pass. Confirm publish succeeded, open its summary and compare the two manifest digests with the package versions for the full commit SHA. A skipped job is not publication evidence.
4. For private pulls arrange a read-only credential in the staging namespace independently, attach it to the service account through reviewed chart configuration and test both pulls before changing the Application. Do not paste credentials into chat, values files or workflow logs. The offline lab needs no package credentials.

## Read-only delivery views

After signing in, open CI/CD Studio to inspect recent Verify runs. Expand the run in OpsHub to inspect the attempt, jobs and step outcomes. Use Repository for recent reviews and published tags. Container registry resolves the latest successful main push through Actions and checks both commit tags with GHCR HEAD requests. A missing tag fails the check. A published digest is not proof of deployment or provenance.

The API needs outbound HTTPS to api.github.com and ghcr.io. It uses fixed destinations, no redirects, four-second HTTP timeouts, anonymous pull scope and a 300-second cache per source per worker, including failures. Shared NAT or multiple workers can still exhaust GitHub's anonymous rate limit. No account token is required. The browser receives selected public fields only. These public reads are independent of the optional dispatch credential.

Run OPSHUB_PUBLIC_CHECKS=1 bash scripts/browser.sh to include real provider checks. The regular suite stays independent of external network availability.

Security centre queries the latest completed main push, including failed runs. It selects five workflow steps by exact job and step name from that run attempt. A missing step is unreported. These are step outcomes only. Expand the run for step results. Each new attempt, review list or release list can consume additional public API quota. See [in-app workflows](gui-operations.md).

## Local verification pipeline

On a trusted source checkout, enable LOCAL_CHECKS=true for the local API. Use the locked backend virtual environment and the project-local executables .tools/gitleaks and .tools/linux-amd64/helm. Do not enable on a writable untrusted checkout. Container images omit these tools and leave this runner off. The application does not require Docker socket access.

Open CI/CD Studio as an operator or administrator. Choose full verification, API security or chart validation. Review the listed checks and confirm Run local checks. The full preset runs Ruff security checks and a Gitleaks directory scan against backend/app plus Helm lint and both environment renders. Each step has a 15-second timeout. It uses a fixed executable and arguments, a temporary home, minimal environment and no shell. Child output is discarded. The history contains the step name and outcome. Cancellation stops subsequent steps. A step already launched may finish.

The source tree is read at execution time. These results cannot attest to a specific commit. The separate GitHub Verify workflow still runs on push and pull request. It handles image builds and hosted tests. Publication remains restricted to eligible pushes to main.

## Reviewed GitHub verification

The reviewed trigger is on main. Provide a dedicated repository-scoped token with Actions write access to the API as `ACTIONS_DISPATCH_TOKEN`. Keep it out of the frontend, tests and shared logs. Never reuse a developer login. See [GitHub workflow dispatch](https://docs.github.com/en/rest/actions/workflows#create-a-workflow-dispatch-event).

CI/CD Studio previews the current main SHA and checks the workflow bytes against the digest in backend/app/dispatch.py. Review any workflow edits before updating that digest. An operator submits the revision and a different administrator approves it. The worker checks again before sending. The workflow also checks main and the approved SHA.

Success confirms the returned run identity. Expand that run in CI/CD Studio for its conclusion. If delivery is uncertain, inspect recent runs before submitting again. The worker never automatically retries an ambiguous dispatch.
