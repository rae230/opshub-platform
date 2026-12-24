# OpsHub · A beginner’s field guide

**Start here if this is your first time using Linux, Docker or Kubernetes.** This guide uses the existing Windows and Ubuntu WSL lab. You can finish the first lesson with a browser. Later lessons use the terminal. The screenshots show sample data. Your desk may be empty.

[First login](#1-your-first-ten-minutes) · [Access directory](#3-your-access-directory) · [Troubleshooting](#13-when-something-breaks) · [Study plan](#14-your-practice-plan)

## 1. Your first ten minutes

An **incident** is a problem affecting a service. Imagine customers report that checkout takes 15 seconds. Your team needs a record of what happened, who is investigating and how it was resolved. OpsHub is that shared record. A separate monitoring system measures the health of OpsHub itself. Recording a slow checkout in the desk does not make Prometheus detect a slow checkout.

1. In your Windows browser open [the packaged desk](http://127.0.0.1:8080). This is the easiest starting point. If the page will not load, follow lesson 4.
2. Use your existing OpsHub email and password. If you need a new account, select **Request access**, enter your full name, email and a unique password, then **Register**. Wait for approval.
3. An existing administrator signs in, opens **People**, finds that person, checks **Active**, chooses a role and saves. Start with viewer for reading or operator for practice. Keep administrative access limited.
4. Sign in again. Search for an incident, select its title and read the timeline. Clear filters if the list looks empty. Sign out when finished.

![The incident desk with example incidents and status totals](images/desk.png)

**Who can do what?** A viewer reads. An operator also creates and updates incidents. An administrator also manages people. The API checks permissions even if someone types a protected address manually. A pending account needs an active administrator. If you lost the only administrator login, stop and arrange account recovery. Reinitializing the database can put existing records at risk.

**First success** — You can explain who owns a ticket, its current state and the last action. If you have no account yet, use the screenshots and the [five-minute demo](demo.md) while waiting.

## 2. Follow one incident from start to finish

This exercise saves a real record. Only do it with permission in a practice environment. For a read-only tour, follow the pictures. For disposable automated practice use lesson 11.

1. As an operator select **New incident**. Enter “Practice — checkout takes 15 seconds”. Describe the symptom, affected users and time observed. Never paste customer details or tokens.
2. Choose severity for the impact and priority for the order of work. A slow page for everyone may deserve earlier attention than a cosmetic issue for one person. Select a suitable assignee if available. Choose **Save incident**.
3. Open the saved incident. Change **Status** from open to investigating and save. Enter “Comparing response times before and after the last release” under **Team comment**. Select **Post comment**.
4. Reload the browser. Find the incident using search. The status and comment should remain. This is evidence the change survived a browser reload.
5. After confirming recovery, add a note explaining the fix and evidence, change investigating to resolved and save. If the problem returns, reopen it. Leave archived records alone during practice.

![An incident timeline showing investigation, comments and resolution](images/timeline.png)

**Why there are several buttons** — Editing the incident and posting a comment are separate actions. Saving one does not save an unfinished change in the other. The API rejects a direct jump from open to resolved. The normal path is open → investigating → resolved. Resolved can return to open or move to archived.

**Read the numbers carefully.** The status cards cover the team queue across pages. Filters narrow the list. Resolution targets depend on severity. A resolution percentage describes completed tickets, while the Grafana availability target describes HTTP requests. They answer different questions.

## 3. Your access directory

**127.0.0.1** means this computer. The number after it is a **port**, like an extension number for a particular program. A link works only while the corresponding service is running. Opening the repository on another computer will not connect that computer to this lab.

| Open this | What you will find | How it starts |
|---|---|---|
| [OpsHub · 8080](http://127.0.0.1:8080) | Packaged application | Docker Compose, lesson 4 |
| [Vite · 5173](http://127.0.0.1:5173) | Frontend for code changes | Two terminals, lesson 5 |
| [Swagger · 8011](http://127.0.0.1:8011/docs) | Interactive API manual | Development API, lesson 5 |
| [Cluster desk · 18081](http://127.0.0.1:18081) | Kubernetes development | Forward, lesson 7 |
| [Traefik · 18082](http://opshub.localhost:18082) | Same desk through ingress | Forward, lesson 7 |
| [Staging · 18083](http://127.0.0.1:18083) | Page check only | Forward, lesson 7 |
| [Argo CD · 8443](https://127.0.0.1:8443) | Deployment health | Forward, lesson 8 |
| [Grafana · 3000](http://127.0.0.1:3000/d/opshub/opshub-service-health) | Graphs and Loki logs | Forward, lesson 9 |
| [Prometheus · 9090](http://127.0.0.1:9090) | Metrics and targets | Forward, lesson 9 |
| [Alertmanager · 9093](http://127.0.0.1:9093) | Active alerts | Forward, lesson 10 |
| PostgreSQL · 5432 | Compose database | SQL terminal, lesson 6 |

**Online tools** — [GitHub repository](https://github.com/rae230/opshub-platform) · [Pull requests](https://github.com/rae230/opshub-platform/pulls) · [Actions](https://github.com/rae230/opshub-platform/actions) · [Container packages](https://github.com/rae230?tab=packages) · [Releases](https://github.com/rae230/opshub-platform/releases). Sign in to GitHub for account-specific actions. No local port forward is needed.

**Keep accounts separate.** Compose and the ordinary local development setup use the local development database. Kubernetes development and staging each have independent storage and accounts. Grafana and Argo CD have their own logins. GitHub credentials do not sign you into any local service. Use separate browser profiles for different desks. Cookies for the same host can be shared across ports.

## 4. Start the existing lab safely

Open Ubuntu from the Windows Start menu. Alternatively, open VS Code connected to WSL and choose **Terminal → New Terminal**. Use Bash in Ubuntu. Copy each code block without the surrounding text. Press Enter. A command that keeps running may be serving a page. Leave that tab open and use a new terminal for the next command.

**Start every new terminal here.** This block changes only the current shell. Repeat it after closing a terminal or rebooting.

```bash
cd ~/projects/opshub-platform
pwd
export PATH="$PWD/.tools:$PWD/.tools/linux-amd64:$PATH"
export KUBECONFIG="$PWD/.tools/kubeconfig"
```

Expect a path ending in /projects/opshub-platform. The word **root** in this guide means this project folder. If you see /backend at the end, repeat the block. The shell variable PWD holds the current folder. That is why setting KUBECONFIG from the wrong folder breaks Kubernetes commands.

| Command | Plain meaning |
|---|---|
| `pwd` | Show my current folder |
| `ls` | List files here |
| `cd ..` | Go up one folder |
| `git status -sb` | Show branch and file changes |
| `code opshub.code-workspace` | Open the VS Code workspace if the WSL integration is installed |
| `docker ps` | Show running containers |
| `Ctrl+C` | Stop the current foreground command |

**Check before starting anything.**

```bash
docker info --format '{{.ServerVersion}}'
docker ps --format 'table {{.Names}}\t{{.Status}}'
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8080/
```

A Docker version and HTTP 200 mean the engine and web page responded. If Docker is unreachable, start your existing Docker installation and retry. If the application is stopped, use this block from the project root. The parentheses keep your main terminal in the same folder.

```bash
(
  cd backend || exit 1
  docker compose -f docker-compose.yml -f stack.yaml -f release.yaml up -d --no-build --wait
  docker compose -f docker-compose.yml -f stack.yaml -f release.yaml ps
)
```

Expect healthy db, api and web. Open port 8080 again. The command uses the existing project configuration and release images. If credentials, volumes or images appear missing, consult [Docker setup](docker.md) before continuing. A fresh machine needs [first-time setup](local-development.md). A clone does not contain passwords, the cluster or your database.

**Stopping for the day** — Sign out. Press Ctrl+C in terminals running port forwards, Vite or Uvicorn. To pause Compose when nobody is using it, run the following. It also interrupts any local API using that database.

```bash
(cd backend && docker compose -f docker-compose.yml -f stack.yaml -f release.yaml stop)
```

Avoid volume removal, database bootstrap, cluster recreation and cleanup commands. A stopped container and a deleted volume have very different consequences.

## 5. See what happens when you click Save

**Browser → React → API → database → browser.** React draws the form. TypeScript checks the shape of data during development. Vite serves the code while you edit. In the packaged application Nginx serves the web files and forwards API calls. FastAPI receives the request. Pydantic checks the input. Python applies the business rules. SQLAlchemy sends database operations to PostgreSQL. The API returns a response that React displays.

For normal use stay on 8080. For development start two terminals, each prepared with lesson 4. Skip a command if that service already works.

**Terminal A · Python API**

```bash
(cd backend && COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8011 --no-access-log)
```

The virtual environment holds project-specific Python packages. Uvicorn runs the API. This cookie setting is only for loopback HTTP. Keep secure cookies enabled in staging.

**Terminal B · React editor preview**

```bash
. scripts/node.sh
npm run dev --prefix frontend
```

The dot loads the project’s Linux Node.js version into this shell using NVM. npm runs the frontend script. Open [Vite](http://127.0.0.1:5173). A welcome message in JSON means you reached the API instead of the React page.

**Try a safe API request.** Open [Swagger](http://127.0.0.1:8011/docs), expand GET /live, choose **Try it out** and **Execute**. Repeat with GET /ready. The first checks whether the API process responds. The second checks whether it can serve traffic with its dependencies. Swagger can change real data, so stick to these GET requests.

```bash
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8011/ready
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5173/api/v1/me
```

Expect 200 then 401 when healthy. The second command sends no user session. A 401 proves the proxy reached a protected endpoint that refused anonymous access. Never paste a browser cookie or an authorization header into these commands.

**Read the code** — Begin with frontend/src, backend/app/main.py and backend/app/incidents.py. Find the allowed status transitions and match them with lesson 2. See [frontend](frontend.md) and [backend](backend.md).

## 6. Understand Docker and PostgreSQL

A Dockerfile is a recipe. An image is the resulting package. A container is a running copy. Compose starts related containers together. A volume keeps the database files separate from the lifetime of a container.

```bash
docker images
docker stats --no-stream
docker volume ls
docker exec opshub-postgres pg_isready
```

Look for the web, API and database containers. The kind control plane is a different container hosting Kubernetes. Resource figures change as workloads run. A readiness response from PostgreSQL does not prove the application has correct permissions.

**Optional database tour for the local owner.** This opens an administrative database connection with read-only transactions by default. Use only the inspection commands below. The running API normally uses a restricted database role.

```bash
docker exec -it opshub-postgres sh -c 'PGOPTIONS="-c default_transaction_read_only=on" psql -X -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

At the PostgreSQL prompt, enter one line at a time.

```sql
SHOW transaction_read_only;
\dt
SELECT version_num FROM alembic_version;
\q
```

Expect on, a list of tables, a schema revision and a return to Bash. Alembic records the database structure version. A migration changes that structure. It is different from a backup, which preserves data for recovery. Avoid displaying user rows, password hashes or session data. For recovery practice read [the maintenance runbook](runbooks/development-maintenance.md).

## 7. Visit Kubernetes without disturbing it

Docker Compose runs one local stack. Kubernetes manages groups of containers called **pods**. This lab uses **kind** to run a single Kubernetes node inside Docker. The node is the machine where the pods run. A **namespace** separates groups of resources. Storage, credentials and network controls provide additional isolation.

Start with lesson 4 in every new terminal. Check the context before touching the cluster.

```bash
kubectl config current-context
kubectl get nodes
kubectl get namespaces
kubectl -n opshub get pods,svc,pvc,hpa
kubectl -n opshub-staging get pods,svc,pvc,hpa
kubectl top nodes
```

**Stop if the context is not kind-opshub-lab.** Expect a Ready node. In the pod READY column, 1/1 means one container ready out of one. A PVC should be Bound. Metrics may take time to appear.

| Kubernetes term | Find it in your lab |
|---|---|
| Deployment | Keeps the desired number of application pods running |
| Service or svc | Gives changing pods one stable network address |
| PVC | A claim on storage for the database |
| HPA | Adjusts replica counts using metrics from Metrics Server |
| ConfigMap and Secret | Hold ordinary configuration and sensitive values separately |
| Service account and RBAC | Identify workloads and limit Kubernetes permissions |
| NetworkPolicy | Restricts connections when the network implementation enforces it |
| Readiness and liveness probes | Decide when to route traffic or restart an unhealthy container |
| Resource requests and limits | Guide scheduling and bound resource usage |

A **port forward** connects one port on your computer to one service inside Kubernetes. In 18081:8080 the left number is for your browser and the right is the service port. Keep each forward in a separate terminal. Wait for “Forwarding from” before opening the link. Ctrl+C closes the tunnel.

**Development desk** — Open [port 18081](http://127.0.0.1:18081) with the Kubernetes development account.

```bash
kubectl -n opshub port-forward --address 127.0.0.1 svc/web 18081:8080
```

**Traefik** — An ingress controller routes requests by hostname. Open [opshub.localhost](http://opshub.localhost:18082) exactly as written. A different hostname may miss the routing rule.

```bash
kubectl -n edge port-forward --address 127.0.0.1 svc/edge-traefik 18082:80
```

**Staging** — This separate environment checks releases before promotion. Use [port 18083](http://127.0.0.1:18083) only to see whether the page loads. Do not enter credentials over this HTTP connection.

```bash
kubectl -n opshub-staging port-forward --address 127.0.0.1 svc/web 18083:8080
```

Stop that forward before the following optional authenticated test. The configured lab needs the existing test account and ports 18083 and 18443 free. The check signs in, checks access and an existing incident, then signs out. It creates a temporary HTTPS connection for the script and closes it afterward. There is no permanent staging HTTPS login page. Always include the smoke flag on this existing installation.

```bash
bash scripts/staging-browser.sh --smoke
```

**Helm** generates Kubernetes resource definitions from reusable templates. Compare deploy/chart/values.yaml and deploy/chart/values-staging.yaml. Validate from the project root with the commands below. Argo CD renders the application chart, so it may be absent from Helm’s list. Do not install another copy.

```bash
helm list -A
helm lint deploy/chart
bash scripts/check-environments.sh
```

Further reading — [Kubernetes](kubernetes.md) and [staging database](runbooks/staging-database.md).

## 8. Follow a change from GitHub to Argo CD

Git saves snapshots called commits. A branch points to a sequence of commits. A pull request lets people review proposed changes. Merging brings them into the destination branch. A tag gives one revision a stable name.

1. Open the [repository](https://github.com/rae230/opshub-platform). Browse the main branch. Compare [PR 9](https://github.com/rae230/opshub-platform/pull/9) with [v3.2.0](https://github.com/rae230/opshub-platform/releases/tag/v3.2.0). The follow-up corrected the monitoring exercise after release.
2. Open [the merged workflow](https://github.com/rae230/opshub-platform/actions/runs/51681040130). Expand verify, infrastructure and publish. Continuous integration runs checks on changes. Continuous delivery produces reviewed packages available for deployment.
3. Open [GitHub Packages](https://github.com/rae230?tab=packages). The GitHub Container Registry, or GHCR, stores opshub-api and opshub-web. A digest beginning with sha256 identifies exact image content. A successful publication makes an image available. Deployment still depends on the selected digest.
4. Inspect deploy/chart/values.yaml and values-staging.yaml. Compare the selected images with what is running using the commands below.

```bash
git status -sb
git log --oneline -5
kubectl -n argocd get applications
kubectl -n opshub get pods -l 'app in (api,web)' -o custom-columns='POD:.metadata.name,IMAGE:.status.containerStatuses[0].imageID'
```

**Open Argo CD** — Start this forward and visit [the local HTTPS console](https://127.0.0.1:8443). Use the existing Argo account. The local lab can present a self-signed certificate. Check the exact address and verify the certificate with the lab owner before continuing. Do not disable browser security.

```bash
kubectl -n argocd port-forward --address 127.0.0.1 svc/argocd-server 8443:443
```

![Argo CD shows separate development and staging applications](images/argocd.png)

Choose **Applications → opshub**. Find the source revision, then follow the resource tree from Deployment to pods. Repeat for opshub-staging. **Synced** means managed resources agree with the desired configuration. **Healthy** means their health checks pass. A working login needs a separate test.

**GitOps** means Git describes the desired state. Development follows main automatically for deploy/chart. Staging uses a reviewed, pinned revision in this lab. The monitoring configuration in deploy/sre is managed separately. Do not assume merging a monitoring change updates the live monitoring installation. For rollback review previous image digests and schema compatibility before a new reviewed Git change. Never rewind database storage as part of an application rollback. See [GitOps](gitops.md) and [CI/CD](ci-cd.md).

## 9. Read metrics and logs

Start with one question — is the service slow, failing or simply idle? Prometheus collects numbers. Grafana draws charts. Alloy collects log events and forwards them to Loki for searching. All four run in the monitoring namespace.

**Grafana** — Skip this command if [the dashboard](http://127.0.0.1:3000/d/opshub/opshub-service-health) already opens. Otherwise prepare a new terminal with lesson 4 and run it.

```bash
kubectl -n monitoring port-forward --address 127.0.0.1 svc/monitor-grafana 3000:80
```

Sign in with your Grafana account. Choose **Dashboards**, search for **OpsHub**, then set **Last 15 minutes**. For relevant traffic use the Kubernetes desk on 18081. Requests to the separate Compose stack on 8080 may never appear here.

![Grafana showing application and infrastructure measurements](images/grafana.png)

| Read in this order | What to ask |
|---|---|
| Request rate | Are there enough requests to judge the service? |
| Server error rate | How many requests end in 5xx responses? |
| P95 latency | How long did the fastest 95% of requests take at most? |
| CPU and memory | Is the workload approaching its resource limits? |
| Database readiness | Can the API reach its database? |

**Loki** — In Grafana choose **Explore**, select the Loki data source and switch to code mode. Run the exact query used by the lab monitor check.

```logql
{service_name="opshub"} |= "route"
```

Expand an event. Look for the route, time, status and request identifier. A correlation ID helps find events for one request without searching by password or email. Keep private logs out of screenshots. Loki and Alloy need no separate browser login here.

**Prometheus** — Open [the query console](http://127.0.0.1:9090) after starting its own forward.

```bash
kubectl -n monitoring port-forward --address 127.0.0.1 svc/prometheus-operated 9090:9090
```

Run each expression separately. Under **Status → Targets** inspect the last scrape, which means the last attempt to collect measurements.

```promql
up{job="opshub-api"}
```

One means the target responded. Zero means the scrape failed. No series means the query found no matching data.

```promql
sum(rate(opshub_http_seconds_count{job="opshub-api",route=~"/api/v1/.*"}[5m]))
```

This estimates business requests per second over five minutes. Open the Kubernetes incident list, refresh a few times, wait for several scrapes and compare. The lab keeps only short-lived monitoring history. Charts can be empty after a restart. See [observability](observability.md).

## 10. Watch a failure and recovery

**Alertmanager** groups alerts that Prometheus rules produce. Open [the alerts screen](http://127.0.0.1:9093) after starting this forward.

```bash
kubectl -n monitoring port-forward --address 127.0.0.1 svc/alertmanager-operated 9093:9093
```

**Read-only exercise** — Search for OpsHubDrillUnavailable. It should normally be absent. Check the drill target in Prometheus with `up{job="opshub-drill"}`. Expect 1. Unrelated alerts can exist.

**Optional controlled change** — Only on the dedicated kind-opshub-lab. Verify the context, confirm the drill target interval is ten seconds and make sure nobody else is running this exercise. In another prepared terminal run the following. Allow several minutes. Let it finish.

```bash
bash scripts/drill.sh
```

The script temporarily makes only the drill Service select no pods. Watch for zero active drill alerts, then one, then zero. The normal API should remain available. Verify the Service has an endpoint again.

```bash
kubectl -n opshub get endpointslices -l kubernetes.io/service-name=drill
```

If interrupted or still offline, follow [the drill recovery steps](observability.md#troubleshoot-an-outage-drill-that-stays-green). The original five-second setting could leave a scrape green despite no endpoints. The corrected ten-second interval passed the exercise. No external email or phone notification is established.

**Reliability vocabulary** — An SLI is a measurement. An SLO is a target. The proposed target is 99.9% of completed business requests free of server errors over 30 days. At 10,000 requests that allows ten failures. Six failures consume 60% of the error budget. A rejected login counts as a served request here. Total service loss may produce no completed requests, which is why reachability is checked separately. The short local retention cannot prove monthly compliance.

## 11. Learn testing and security

A unit test checks a small rule. An integration test checks components working together. An end-to-end test drives a browser like a user. A smoke test quickly checks essential functions. A recovery test verifies that saved information can be restored.

**Backend practice** — From the project root use the whole block, including parentheses. It starts temporary PostgreSQL, applies migrations there, checks the schema and runs pytest with coverage. The subshell prevents test settings from leaking into your normal shell. Do not run bare database tests against development.

```bash
(
  set -e
  cd backend
  . .venv/bin/activate
  . ../scripts/test-db.sh
  alembic upgrade head
  alembic check
  pytest --cov=app -q
)
```

**Browser practice** — First read frontend/desk.spec.js. Look for the same buttons used in lesson 2. Playwright runs Chromium against disposable data. Docker and the existing browser dependencies must be available. Keep ports 15173 and 18011 free.

```bash
. scripts/node.sh
bash scripts/browser.sh
```

Run advanced exercises separately. Inspect the script before executing. Docker may build images or download dependencies. A passing run exits successfully. Check the final summary for failures.

| Command from root | Purpose |
|---|---|
| `bash scripts/stack-test.sh --release` | Browser and persistence checks against packaged images |
| `bash scripts/migration-check.sh` | Upgrade an older test schema |
| `bash scripts/restore-test.sh` | Restore synthetic data into isolated storage |
| `bash scripts/budget-test.sh` | Exercise alert rules with simulated metrics |
| `python3 scripts/monitor-check.py` | Query the configured lab dashboard and logs |

**How login is protected** — Argon2 stores a password hash. A short-lived JWT represents access. Refresh rotation replaces a used refresh token. Revocation lets the server invalidate a session. HttpOnly keeps JavaScript from reading authentication cookies. Secure cookies require HTTPS in staging. Role checks on the server decide which actions are allowed. These controls solve different problems.

**How to check code without deploying it**

```bash
. scripts/node.sh
npm run lint --prefix frontend
npm audit --prefix frontend
.tools/gitleaks git --redact --no-banner
.tools/trivy config --severity HIGH,CRITICAL --exit-code 1 infra
```

ESLint checks JavaScript code. npm audit identifies known vulnerable packages. Gitleaks looks for accidentally committed secrets. Trivy checks infrastructure and also scans dependencies and images in CI. Ruff checks Python quality and selected security patterns. mypy checks types. An SBOM is a list of components shipped with an image. A clean scan only covers the inputs and rules used. If a credential is exposed, stop sharing it, report its location privately and arrange revocation. See [security](security.md).

## 12. Explore AWS without spending money

Terraform describes infrastructure in files. The local application runs on your laptop. The AWS design is a reference, so there is no deployed OpsHub AWS dashboard, EKS cluster or RDS login to open.

Open infra/main.tf, infra/services.tf and infra/modules in VS Code. Look for a VPC, which provides network boundaries. Subnets divide the network. Routes determine where traffic goes. Security groups restrict connections. IAM limits what cloud identities may do. EKS would host Kubernetes. RDS would host PostgreSQL. Encryption protects stored data and backup settings support recovery.

From the prepared project root, run local checks only.

```bash
terraform -chdir=infra fmt -check -recursive
terraform -chdir=infra validate
```

No formatting output generally means the files matched the expected style. If providers are missing, use the following initialization with remote state disabled, then repeat validation. This may download providers.

```bash
terraform -chdir=infra init -backend=false -input=false -lockfile=readonly
```

Validation checks the configuration. It cannot prove AWS network access, permissions, costs or runtime behaviour. Do not apply or destroy infrastructure. See [Terraform](terraform.md).

## 13. When something breaks

Start with the symptom. Record the time, environment, URL without query parameters and status code. Change one thing at a time. Retest the same request. Never share .env files, kubeconfig, raw headers, cookies or private logs.

| Symptom | First check | What to do next |
|---|---|---|
| Connection refused | Is a process listening on that port? | Start Compose or the required forward. Keep its terminal open. |
| Address already in use | Open the existing local URL first | Use `ss -ltn` to inspect ports. Choose another left-hand port if necessary. |
| Failed to fetch on 5173 | Try both curl commands in lesson 5 | If readiness fails, check the API and Docker database. If only the proxy fails, check frontend/vite.config.js and the selected port. |
| Welcome JSON instead of dashboard | You opened the API root | Visit 8080 or 5173. Use 8011/docs for Swagger. |
| 401 after signing in | Confirm the account and environment | Sign out and use a separate browser profile. Check HTTPS for staging. |
| 403 forbidden | Check account approval and role | Ask the administrator for the minimum access needed. |
| 404 from kubectl | Check folder and context | Repeat lesson 4 from the repository root. Do not create a replacement cluster. |
| 503 on readiness | Check database health and API pods | Preserve the volume. Investigate connectivity before restarting anything. |
| Argo says OutOfSync | Compare Git revision and desired resources | Review the diff. Do not force a sync or prune resources. |
| Grafana is blank | Check time range, data source and target health | Use the cluster desk, wait for scrapes and try the Prometheus query. |
| kubectl top is unavailable | Check Metrics Server and node readiness | Application metrics and Kubernetes resource metrics use different paths. |

**Lost access?** Check your private password manager and confirm the correct environment. For OpsHub ask an existing administrator about approval. For Grafana or Argo CD use the lab owner’s account recovery process. The following commands only check whether the expected Kubernetes objects exist. They do not reveal passwords or establish that an initial password is still valid.

```bash
kubectl -n monitoring get secret monitor-grafana -o name
kubectl -n argocd get secret argocd-initial-admin-secret -o name
```

**After a reboot** — Open Ubuntu, redo lesson 4, confirm Docker and the cluster are running, then reopen only the required tunnels. A missing kubeconfig or missing cluster means you need to locate the original installation. Avoid database initialization, deleting namespaces or replacing volumes. See [troubleshooting](troubleshooting.md) and [incident response](runbooks/incidents.md).

## 14. Your practice plan

Work at your own pace. Keep a notebook with four columns — what I tried, what I expected, what happened and what I learned. Use synthetic data only.

| Session | Hands-on task | You are ready to move on when… |
|---|---|---|
| 1 · Desk | Follow a saved incident | You can distinguish severity, priority and status |
| 2 · Terminal | Open the workspace and list containers | You can explain folder, process, port and volume |
| 3 · API | Compare /live, /ready and anonymous /me | You can explain why a 401 can be a good test result |
| 4 · Database | Find the schema revision read-only | You know why a migration cannot replace a backup |
| 5 · Delivery | Trace a merged PR into Actions and GHCR | You can distinguish commit, release tag and image digest |
| 6 · Kubernetes | Compare pods and storage in both namespaces | You know which account and database each desk uses |
| 7 · GitOps | Compare both Argo applications | You can explain why staging can stay on an older revision |
| 8 · Monitoring | Generate traffic and find a matching log | You can connect a graph to a specific request |
| 9 · Recovery | Read the drill and run the offline budget test | You can describe detection, recovery and limits |
| 10 · Rebuild | Follow the isolated capstone in the learning guide | You can repeat a test without touching the original data |

**Five-minute rehearsal** — Show a ticket and its timeline. Trace one code change to its workflow. Find the selected image in Kubernetes. Explain the two Argo revisions. Show a Grafana graph and describe how you would investigate an outage. End by naming what remains untested.

**Further study** — [Chronological learning guide](../LEARNING_GUIDE.md) · [Architecture](architecture.md) · [Evidence register](validation-report.md) · [Interview preparation](interview-preparation.md) · [Implementation limits](implementation-report.md).

This guide accompanies the local lab after PR 9. The published v3.2.0 source predates the ten-second drill correction. Live services, credentials and monitoring history are specific to the installed lab. No production certification, external paging, month-long availability result or AWS deployment is implied.
