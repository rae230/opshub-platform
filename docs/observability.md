# Monitoring the lab
Use the dedicated kubeconfig from kubernetes.md and Helm v4.3.3. Install after the lab metrics trust step. The lab is single-node, private, short-lived and uses ephemeral monitoring storage. It has no off-host notifications. Tracing is deferred for a single API with no downstream RPC. Correlate X-Request-ID with the JSON id in Loki.

```bash
kubectl create ns monitoring
docker exec opshub-lab-control-plane openssl x509 -in /var/lib/kubelet/pki/kubelet.crt | kubectl -n monitoring create configmap lab-kubelet --from-file=cert.pem=/dev/stdin
helm upgrade --install monitor kube-prometheus-stack --repo https://prometheus-community.github.io/helm-charts --version 96.9.4 -n monitoring -f deploy/sre/values.yaml --wait --timeout 7m
kubectl apply -f deploy/sre/logs.yaml -f deploy/sre/dashboard.yaml -f deploy/sre/rules.yaml -f deploy/sre/drill.yaml
kubectl -n monitoring port-forward svc/monitor-grafana 3000:80
```

From another shell with the same KUBECONFIG run python3 scripts/monitor-check.py. It uses the monitoring namespace Grafana Secret in memory. Expect six panels with non-empty series and log streams once scrapes settle. The dashboard UID is opshub. The Prometheus PodMonitor separates counters by API replica. The extra service target measures service reachability. Grafana reads namespace-filtered logs via Alloy and Loki. EmptyDir logs are capped at 512 MiB, with no durability guarantee. Prometheus retention is six hours or 512 MB. Inspect memory and free disk periodically.

## Objectives
Proposed API availability target is 99.9% of completed business requests over 30 days. Include 4xx as served requests. Count 5xx as failures. Calculate the failure ratio with the following expression, treating no requests as undefined. Separately monitor up to catch total service loss.

```promql
(sum(increase(opshub_http_seconds_count{job="opshub-api",route=~"/api/v1/.*",status=~"5.."}[30d])) or vector(0))
/ sum(increase(opshub_http_seconds_count{job="opshub-api",route=~"/api/v1/.*"}[30d]))
```

At a million requests the budget is 1,000 failures. Consuming 250 leaves 75%. The lab does not retain 30 days. Substitute 5m for exercises. Aim for p95 under 500 ms using histogram_quantile on the bucket rates. No long-window attainment is claimed.
