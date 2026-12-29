# V4 company workspace pilot

One installation serves one team and one GitHub.com repository. Staff sign in to OpsHub. A deployment administrator configures the connection once. Administrators can inspect the policy under **Integration setup**. Changes require an API restart. Use synthetic incidents and a test repository during evaluation.

## Start a separate local pilot

Use a fresh checkout and a dedicated database following [local development](local-development.md) through administrator creation. Choose an unused Compose project and free local ports. Keep any existing lab database separate. The overlay uses the existing database configuration and changing the company name does not partition records or revoke accounts.

From the checkout root, create a private file once.

```bash
cd backend
umask 077
test -e .env.company || cp company.example .env.company
```

Edit the file locally. Set COMPANY_NAME to the display name and DELIVERY_REPOSITORY to the approved owner/repository pair. Company mode rejects the default lab repository. Leave DELIVERY_ACCESS at admin for the first check. Setting operator includes administrators. Setting viewer grants all active roles access to repository results.

For private reads, have the deployment administrator provide DELIVERY_READ_TOKEN through the API environment using a dedicated read-only identity restricted to that repository. Grant only the reads needed for workflow results, pull requests and releases. Never place credentials in the browser, source control, screenshots or support reports.

Build the API and web together from the V4 checkout. Run in backend with the initialized pilot database.

```bash
docker compose -f docker-compose.yml -f stack.yaml -f company.yaml config --quiet
docker compose -f docker-compose.yml -f stack.yaml -f company.yaml up -d --build --wait
```

The local stack uses HTTP on loopback. Keep it local. Recreate the API with the same three files after policy changes. Keep the company overlay in every startup command to avoid reverting to lab defaults.

## Verify in the GUI

1. Sign in at [the local desk](http://127.0.0.1:8080) as administrator. Check the company, repository, role and registration policy under **Integration setup**.
2. Compare a workflow result and release against known records. The dashboard expects main and verify.yml with compatible job names. Treat missing or stale results as unverified. Company registry mapping, hosted dispatch, repository writes and lab rehearsals are unavailable.
3. Registration starts closed. To accept requests set REGISTRATION_OPEN=true and replace REGISTRATION_DOMAIN with the exact approved domain. Recreate the API. Verify identity independently before approving a request under **People**. The domain filter does not verify mailbox ownership. Existing accounts remain unchanged.
4. Sign in as a restricted operator in a separate browser session. Confirm that incidents are accessible and repository views are unavailable. Review the [production prerequisites](company-readiness.md) before expanding access.

## Run onboarding checks

This administrator panel is available in company builds after RC1. The [pinned RC1 package](pilot-package.md) predates it. The reference lab keeps its own integration tests. Use a matched build of the web and API services and sign in again after deployment changes.

Open **Integration setup** and select **Run onboarding checks**. The panel reads review history, workflow runs and recovery status independently. It does not request a deployment, change an account, create an archive or transfer a file. An unavailable provider leaves the other results visible.

| Result | What to verify next |
|---|---|
| Browser connection and sign-in policy | HTTPS describes the current page. For [Entra](entra.md), verify assignments, MFA and account removal with the identity team. End a test operator session in **People**. |
| Records returned | Compare an expected review and Verify run with the approved test repository. Empty results do not confirm that the expected records are accessible. Cached responses and failures can last five minutes. |
| Connected with no archives | The recovery database answered. Rehearse an [approved backup and restore](runbooks/incident-archives.md) before relying on it. |
| Adapter configured | The API has share configuration and helper support. Separately verify the actual NFS or SMB mount, an approved transfer, independent key access and recovery on another host. |
| Unavailable or unreachable | Verify deployment prerequisites with the service owner, then rerun. Record any unresolved dependency as blocked. |

Select **Download status summary** to save a JSON snapshot of the six status labels and browser check time in UTC. It excludes repository names, team identifiers, record contents, error details and credentials. Record the tested deployment and operator separately in the approved internal pilot log. The timestamp records when the browser completed the checks. It does not indicate the age of repository data.

For acceptance, follow the [company review](company-readiness.md#production-acceptance). The summary cannot certify production readiness.
