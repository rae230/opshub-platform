# Single-node lab
Use Docker, kind 0.33.0, kubectl 1.36.1, Helm 4.3.3, and the application images built by Compose. The installed local tools are under .tools. These commands target a fresh lab only. The existing lab needs only the access commands below.

```bash
export KUBECONFIG="$PWD/.tools/kubeconfig" PATH="$PWD/.tools/linux-amd64:$PATH"
.tools/kind-linux-amd64 create cluster --name opshub-lab --kubeconfig "$KUBECONFIG" --wait 120s
docker tag backend-api:latest opshub-api:3c968314c3b2
docker tag backend-web:latest opshub-web:0aa25ccfe40c
for image in opshub-api:3c968314c3b2 opshub-web:0aa25ccfe40c postgres:17-alpine; do
 docker image save --platform linux/amd64 "$image" | docker exec -i opshub-lab-control-plane ctr -n k8s.io images import --platform linux/amd64 -
done
bash scripts/lab-db.sh
kubectl -n opshub apply -f deploy/migrate.yaml
kubectl -n opshub wait --for=condition=complete job/migrate-16b8fa6f65ae --timeout=90s
helm lint deploy/chart
helm upgrade --install opshub deploy/chart -n opshub --wait
kubectl -n opshub apply -f deploy/policies.yaml
bash scripts/lab-policy.sh
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/download/v0.9.2/components.yaml
bash scripts/lab-metrics.sh
kubectl top nodes
kubectl -n opshub get hpa
```

Wait for policy propagation before testing. The policy admits API traffic to db only. Future migration jobs need a separate permitted source. The migration Job is first-install only. The public kubelet certificate is pinned to the single node. Refresh the trust config if it changes. No workload has a mounted service account token. Keep local kubeconfig and generated Secrets outside Git. Kubernetes Secrets require additional at-rest encryption for production.

## Existing lab access
```bash
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl -n opshub get pods,pvc
kubectl -n opshub port-forward svc/web 18081:8080
```
Open http://127.0.0.1:18081. The approved single-use scripts/lab-browser.sh creates two accounts only in an empty lab. It refuses to overwrite the password files. Port forwarding is the current access method. See Local ingress below for the alternative.

Before GitOps adoption, exercise helm upgrade opshub deploy/chart -n opshub --set releaseLabel=canary --wait and helm rollback opshub 1 -n opshub --wait on the initial release. After GitOps adoption roll back through Git. Never delete the namespace, PVC or cluster to restart services.

## Local ingress
Install Traefik with helm upgrade --install edge traefik --repo https://traefik.github.io/charts --version 43.3.1 --create-namespace -n edge -f deploy/edge-values.yaml --wait then kubectl apply -f deploy/edge.yaml. Run kubectl -n edge port-forward svc/edge-traefik 18082:80 and open http://opshub.localhost:18082. The controller watches opshub and uses a ClusterIP. No public ingress or TLS is configured.
