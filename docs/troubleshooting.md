# Diagnosis by symptom
|Symptom|Probe|Action|
|---|---|---|
|npm reports WSL1|type -a node npm|Source scripts/node.sh at repository root. Both first matches must be Linux paths.|
|Settings validation fails|Check the working directory and names in backend/.env.example|Start in backend. Check mode 600 and required fields privately. Never print the file.|
|Database unavailable|docker compose ps from backend, then alembic current in the virtual environment|Check localhost 5432 and migrations. Keep the original volume.|
|Login 401 after registration|Check People as an administrator|Verify identity and activate the account. Separate browser profiles for local stacks.|
|Mutation 403|Check X-OpsHub and current role|Use the same-origin UI and an approved operator.|
|Sign-in 429|Check request rate and available memory|Wait for backoff. Repeated retries add password work.|
|Helm ImagePullBackOff|Check selected image tags and node inventory|Import Linux AMD64 images from the matching commit before promoting.|
|Ingress 404|kubectl get ingressclass|Use edge-traefik and Host opshub.localhost.|
|Metrics unavailable|kubectl -n kube-system logs deploy/metrics-server|Verify the public certificate SAN and rerun scripts/lab-metrics.sh. Wait for collection.|
|Alertmanager never starts|kubectl -n monitoring describe alertmanager|Check routes reference defined receivers and inspect chart defaults.|
|Grafana log query 502|kubectl -n monitoring get pods|Wait for both logs containers and inspect Loki readiness.|
|App remains OutOfSync|kubectl -n argocd describe application opshub|Check target revision, public HTTPS reachability, permitted kinds and local images.|
