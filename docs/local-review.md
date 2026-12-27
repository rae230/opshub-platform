# Test the GUI branch locally

Use a trusted Linux or WSL2 checkout of `feature/opshub-full-platform`. The published release and the two Argo CD applications still use earlier images.

## Start the sandbox

On the prepared workstation, run this from the repository root.

```bash
bash scripts/workspace.sh --checks
```

For a fresh checkout, install Docker, Git, curl, OpenSSL and Python 3.12 with venv. Follow the [first setup block](local-development.md) through installing requirements-dev.txt, skipping the .env copy. Return to the root and run `bash scripts/workspace.sh`. Add `--checks` once the [local verification tools](ci-cd.md#local-verification-pipeline) are installed.

Use free loopback ports 8011 and 5173. Enter a disposable name, email and unique password of 12–128 characters at the terminal. Sign in at [OpsHub](http://127.0.0.1:5173). Use synthetic incidents. The launcher starts new PostgreSQL databases for the desk and recovery inside one temporary Docker container. It uses the test database owner. It disables GitHub dispatch, cluster access and lab reads. Public delivery views still require internet access.

**Ctrl+C ends the session and discards sandbox data.** Existing Compose volumes and accounts remain separate. If startup fails, check Docker, port availability and the virtual environment. Never reset the development database to fix a sandbox problem.

## Try a complete review

1. Leave the administrator signed in. Open a private browser window, request access with another email and approve that user as an active operator under People.
2. In the private window sign in as the operator. Create an incident and add a timeline entry. Refresh and check persistence.
3. Open Helm values. Change minimum replicas to 2, validate and request review. Verify that the requester cannot approve. In the administrator window open Operations, inspect the values and approve. Refresh after success and download both JSON and the Git patch.
4. In Backup and recovery, request a backup as the operator. Approve in the other window. Preview a restore from the archive and repeat the approval. Confirm the result in Operations. [Restores](runbooks/incident-archives.md) write into the recovery database and leave the original incident intact.
5. With local checks enabled, open CI/CD Studio and run the checks. Inspect the step results in Operations. Hosted dispatch stays disabled in the sandbox. Check the administrator audit history.

## Optional integrations

Administrators can open **Integration setup** to test individual read paths. Select the lab environment before testing its metrics, logs or GitOps status. The dispatch check verifies the published revision and workflow bytes when configured. It never sends a workflow request. A successful check does not establish write access.

Use a separately configured [persistent source API](frontend.md) for [lab reads](observability.md), [rehearsal deployment](runbooks/rehearsal.md) or [hosted verification](ci-cd.md). Check the [migration instructions](architecture-decisions/005-operations.md) before upgrading an existing installation. Keep provider credentials on the server.

For repeatable browser tests, follow [Chromium setup](frontend.md) and run `OPSHUB_TEST_RECOVERY=1 bash scripts/browser.sh`. These tests use their own accounts and temporary database.

## Configure a routine

- **CI/CD Studio** offers full verification, API security and chart validation. The step list updates before confirmation. All presets require the trusted local tool installation. A smaller preset provides evidence only for its listed steps.
- **Monitoring setup** prepares a Kubernetes List for the selected OpsHub API. Choose the scrape interval, minimum number of server errors per minute and duration. Validate and inspect the PodMonitor and PrometheusRule. Change a field to invalidate the output. Compare the monitor with deploy/sre/drill.yaml or deploy/sre/staging.yaml and review the new rule alongside deploy/sre/rules.yaml. Keep a single monitor for each target. Verify the installed CRDs and follow Git review before deployment.
- **Backup and recovery** exports a daily or weekly calendar event. Choose the UTC hour and import the file into a trusted calendar. The first occurrence is the next matching hour and the weekly schedule repeats on that weekday. The reminder does not authorize an unattended archive. Use the two-person procedure above each time.
