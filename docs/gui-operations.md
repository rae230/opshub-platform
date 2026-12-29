# Work in OpsHub without a repository account

After the host is configured, sign in with your OpsHub account. Use the sidebar or Ctrl+K. People and Integration setup are administrator tools. In company mode, repository access follows the configured role policy. Only administrators have access by default. Use the [staff exercise](pilot-handout.html) to test incidents and session access. In the reference lab, viewers can inspect public delivery information and operators can request changes. An administrator who submits a request also needs a different administrator to approve it.

## Investigate an incident across delivery and infrastructure

An operator or administrator can open a saved incident and choose **Investigate incident** above the timeline. The panel reads one source at a time. It does not assign an environment or repository to the ticket.

For example, if users report errors after a deployment, first confirm the affected environment in the workspace selector. Check request logs for failed routes and Kubernetes health for missing replicas. Compare GitOps reconciliation with the recent CI/CD runs available to your role. A failed build alone does not prove a deployment caused the incident.

Kubernetes, GitOps and logs use the configured lab integrations. CI/CD appears only with repository read access and shows the workspace repository across branches. These are current or cached observations. They may refer to a different service or revision. Close the investigation and post a short, sanitized finding in the team comment. The panel never attaches provider results automatically.

Save your work before navigating to a separate change or recovery screen. Existing approval requirements still apply. Company mode keeps repository writes and hosted dispatch disabled.

## Find a result

- **CI/CD Studio** lists the eight recent Verify runs. Expand a run to inspect the attempt, jobs and individual step results. Security centre uses the completed main push. Raw logs and credentials stay outside OpsHub.
- **Repository** lists up to twelve recent reviews and six published releases. Filter by number, title, branch, revision or tag. These public snapshots and job details can lag by five minutes. If an API limit is reached, wait for the cache interval before retrying.
- **Container registry** shows the latest successful main build. The release selected in the cluster may differ. Use **GitOps centre** to check reconciliation health.

## Request a change

The repository proposal steps below require a configured reference lab. Company mode disables repository writes and hosted dispatch.

1. Select development or staging. In **Helm values**, validate autoscaling limits and incident targets. Alternatively, use **Monitoring setup** to validate an API scrape and server-error alert. Request review. No file download is required.
2. A different administrator opens **Operations**, checks the target and values, then approves or rejects. The worker verifies the saved configuration.
3. On a successful configuration, select **Preview repository change**. Check the main commit, file path and diff. Request approval to open the review.
4. A different administrator approves that operation. OpsHub checks the revision again, creates a new branch and opens a pull request. Follow the recorded number in **Repository**. No user signs in to a repository. The repository owner retains merge authority and branch protections. A monitoring proposal is a separate file under deploy/sre/proposals. It needs platform review before installation.
5. If delivery is uncertain, inspect recent reviews and the branch name before retrying. The worker does not retry an ambiguous write. A platform administrator may need to reconcile an orphaned branch.

The isolated **Deployment centre** controls the rehearsal workload only. The GitOps environments remain under change control. The owner still handles merges, release publication and manual staging reconciliation.

## Automate backups

Choose **Refresh recovery status** to see the latest archive times, restore counts and the next approved backup window. If the archive store is unavailable, check the [recovery runbook](runbooks/incident-archives.md). The schedule can remain visible during an outage. Confirm that a new archive actually appeared.

With a recovery database connected, open **Backup and recovery**. Choose daily or weekly and a UTC hour. Inspect all four dates before requesting approval. A different administrator must approve before the first start. This approval covers the then-current incident and timeline data at each of the four runs. It does not authorize restores.

The worker checks every 30 seconds and revalidates both accounts. A missed one-hour start window, a revoked role or an unverified archive stops the schedule. Cancel remaining occurrences in **Operations**. Each occurrence has a stable archive ID. Existing archives are retained. Restores require independent approval and use separate recovery tables. Calendar reminders remain optional.

## Review infrastructure

Administrators can validate inputs in **Infrastructure studio**, then select **Run mock plan**. Terraform uses an empty working directory, a mock AWS provider and a fixed plan-only test. The counts describe a hypothetical new installation. No live state, cloud credentials, prices or apply operation are used.

## One-time host setup

Use [local setup](local-development.md) and a migrated database. On this trusted workstation run `bash scripts/desk.sh --lab` from the project root. The launcher starts the persistent API, local checks, loopback monitoring forwards and UI. Omit `--lab` without the kind lab. Use [the disposable sandbox](local-review.md) for synthetic approvals and recovery exercises. Do not run both launchers on the same ports.

- Open **Integration setup** to check availability. Public reads need outbound HTTPS. For hosted verification, see [dispatch prerequisites](ci-cd.md#reviewed-github-verification).
- For review creation, provision a dedicated server-only `REVIEW_TOKEN` limited to this repository with Contents and Pull requests read/write. Enforce branch protection on main. Use separate service identities for workflow and review actions. Never put either token in frontend variables, browser storage, screenshots, chat or source control. The read probe cannot establish write permission. See GitHub’s [references](https://docs.github.com/en/rest/git/refs#create-a-reference) and [pull requests](https://docs.github.com/en/rest/pulls/pulls#create-a-pull-request) documentation.
- Configure [isolated recovery](runbooks/incident-archives.md) and [rehearsal access](runbooks/rehearsal.md) separately. Credentials and monitoring forwards are host responsibilities.
- Local planning requires the project-local Terraform executable at .tools/terraform and the provider installed by `.tools/terraform -chdir=infra init -backend=false -lockfile=readonly`. Only reviewed module files with matching digests are copied. Recheck the template and pins after a module change. Production images omit these tools.

## Sign someone out across devices

As an administrator, open **People**. Active sessions counts unexpired logins when the list loads. A closed browser can still have a valid session. Reload to refresh the counts.

Choose **End all sessions** beside another user, check their email and confirm. The next authenticated request or refresh from each existing session will fail. Already loaded information may remain visible. Check **Audit** for the administrator, affected user ID and number of sessions ended.

The user can sign in again immediately with their existing credentials. To remove access, clear **Active** and choose **Save access** instead. Use **Sign out** for your own browser.

## Transfer an encrypted database backup

Open **Backup and recovery**. If encrypted transfers are disabled, ask the deployment administrator to [connect a team share](runbooks/incident-archives.md#connect-the-gui). The four-run schedule covers incident archives only.

1. Ask the backup owner to stage a completed PostgreSQL dump and its dedicated key. The dump can include account and audit data. Check its classification and intended team.
2. Choose **Preview encrypted upload**. Compare the size and checksum with the approved export record. Check the team and destination identifier. Choose **Request transfer**.
3. A different administrator reviews **backup/share** in **Operations**. Check the team, action, destination and fingerprint before approval. A changed file, key generation or destination requires another preview.
4. After success, record the receipt outside OpsHub with the backup inventory. Keep the key separately. For an interrupted request inspect storage before trying again. Do not assume that a failed operation left no encrypted file.
5. To retrieve, have the backup owner stage the corresponding key. Paste the inventory receipt into **Transfer receipt**, choose **Preview retrieval** and request independent approval. The worker checks the encrypted copy and writes a new private file on the API host. The operation history identifies that file. Database import remains a separate recovery procedure.

Never paste keys, storage credentials or filesystem paths into OpsHub.

## Check team API availability

On teams where the deployment administrator enabled [API failover](team-workspaces.md#optional-api-failover), open **Service catalogue** and choose **Check again**. Two ready instances means the router can use either. One ready instance means the service is running with reduced capacity. If the count is unavailable, ask the deployment operator to check the router. An interrupted write may already have completed. Check the incident or operation history before resubmitting.
