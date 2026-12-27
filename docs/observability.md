# Monitoring the lab
Use the dedicated kubeconfig from kubernetes.md and Helm v4.3.3. Install after the lab metrics trust step. The lab is single-node, private, short-lived and uses ephemeral monitoring storage. It has no off-host notifications. Tracing is deferred for a single API with no downstream RPC. Correlate X-Request-ID with the JSON id in Loki.

```bash
kubectl create ns monitoring
docker exec opshub-lab-control-plane openssl x509 -in /var/lib/kubelet/pki/kubelet.crt | kubectl -n monitoring create configmap lab-kubelet --from-file=cert.pem=/dev/stdin
helm upgrade --install monitor kube-prometheus-stack --repo https://prometheus-community.github.io/helm-charts --version 96.9.4 -n monitoring -f deploy/sre/values.yaml --wait --timeout 7m
kubectl apply -f deploy/sre/logs.yaml -f deploy/sre/dashboard.yaml -f deploy/sre/rules.yaml -f deploy/sre/drill.yaml -f deploy/sre/staging.yaml
kubectl -n monitoring port-forward svc/monitor-grafana 3000:80
```

From another shell with the same KUBECONFIG run python3 scripts/monitor-check.py. It uses the monitoring namespace Grafana Secret in memory. Expect ten panels once staging is installed. Business metrics require recent API requests and two scrapes. A missing staging target or idle window can leave gaps. The dashboard UID is opshub. The Prometheus PodMonitor separates counters by API replica. The extra service target measures service reachability. Grafana reads namespace-filtered logs via Alloy and Loki. EmptyDir logs are capped at 512 MiB, with no durability guarantee. Prometheus retention is six hours or 512 MB. Inspect memory and free disk periodically.

## Objectives
Proposed API availability target is 99.9% of completed business requests over 30 days. Include 4xx as served requests. Count 5xx as failures. Calculate the failure ratio with the following expression, treating no requests as undefined. Separately monitor up to catch total service loss.

```promql
(sum(increase(opshub_http_seconds_count{job="opshub-api",route=~"/api/v1/.*",status=~"5.."}[30d])) or vector(0))
/ sum(increase(opshub_http_seconds_count{job="opshub-api",route=~"/api/v1/.*"}[30d]))
```

At a million requests the budget is 1,000 failures. Consuming 250 leaves 75%. The lab does not retain 30 days. Substitute 5m for exercises. Aim for p95 under 500 ms using histogram_quantile on the bucket rates. No long-window attainment is claimed.

## Budget alert runbook

The staging PodMonitor uses a distinct job. Grafana panels 7–10 show request rate, burn multiple, reachable staging replicas and staging latency. The first six panels and Loki stream cover the development lab. A burn multiple of 1 consumes the allowed error fraction exactly. At 14.4 times that rate for two minutes with over 0.1 requests/s, OpsHubBudgetBurn warns. Idle windows have no ratio. The alert uses a short observation window and does not prove monthly compliance.

1. Check job, target health and readiness before diagnosing latency. Compare 5xx rates against recent deployments. Search Loki for a matching request ID without copying tokens.
2. Freeze promotion. If errors started with rollout, check migration compatibility before restoring the last reviewed revision. Check both deployments and database reachability.
3. Confirm the burn drops after the five-minute lookback and check Alertmanager resolution. Record duration, affected requests and remaining budget. Exercise the separate drill endpoint with bash scripts/drill.sh. Never interrupt the persistent database. Use bash scripts/db-drill.sh for an isolated readiness exercise.

Run `bash scripts/budget-test.sh` from root for an offline rule evaluation after the pinned image is cached. The isolated promtool container reads the spec from deploy/sre/rules.yaml and uses scripts/budget-test.yaml. At minute one the alert must still be pending, at minute four it must fire, and at minute eleven it must have cleared. This is separate from the live Alertmanager drill and does not send a notification.

## Troubleshoot an outage drill that stays green

Run these checks from the repository root in a second terminal while the drill is offline.

```bash
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl -n opshub get service drill -o jsonpath='{.spec.selector.app}'
kubectl -n opshub get endpointslices -l kubernetes.io/service-name=drill
```

Expect drill-offline and no endpoints. A persistent connection can still reach the old backend. In Prometheus check the opshub-drill target interval and query `up{job="opshub-drill"}`. The v3.2.0 tag scrapes every five seconds. Use the updated values here with the Helm upgrade command above to allow ten seconds between drill requests. Wait for the target interval to update before repeating the exercise. Business metrics retain their original cadence.

After the exercise confirm the selector is api, endpoints have returned and the alert cleared. If a hard interruption prevented cleanup, restore only the exercise Service with `kubectl -n opshub patch service drill -p '{"spec":{"selector":{"app":"api"}}}'`.

## Read-only lab workspace

Use the local kind lab described above on a trusted, single-user machine. The API has no kubeconfig and does not need Kubernetes RBAC. A separate operator process needs port-forward access to the three lab services. The loopback forwards expose the underlying monitoring APIs to other processes on this machine. Stop them with Ctrl+C after the session.

1. From the repository root run `bash scripts/lab-observe.sh`. The script requires the existing .tools/kubeconfig with context kind-opshub-lab. It binds Prometheus on 19090, Loki on 13100 and Argo CD metrics on 18082, all on 127.0.0.1.
2. From backend with a migrated development database and an approved operator or administrator, run `LAB_OBSERVE=true COOKIE_SECURE=false .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8011 --no-access-log`. Use this HTTP setting only for loopback development.
3. From root run `. scripts/node.sh` and `npm run dev --prefix frontend`. Open http://localhost:5173 and sign in. Select a lab environment. The selector scopes Kubernetes & SRE, GitOps centre, Log explorer and the configuration preview forms. Switching does not redirect incident writes or change the account database.
4. Compare available and desired replicas, target availability and the five-minute error ratio. The burn multiple divides that ratio by 0.001. No recorded traffic means the ratio is unavailable. Refresh requests a new snapshot. Argo CD health and sync are reported independently from controller metrics.
5. Log explorer filters up to 100 recent development API records by route, request ID or status. Only validated fields are returned. The collector excludes staging. No browser input becomes LogQL, PromQL, a namespace name or a control-plane command.

With the three forwards active, run `LAB_OBSERVE=true OPSHUB_PUBLIC_CHECKS=1 bash scripts/browser.sh` from root for the optional integration suite. It uses temporary PostgreSQL and requires the healthy single-replica lab, recent API logs, outbound GitHub access and available public API quota. Leave LAB_OBSERVE unset elsewhere.
