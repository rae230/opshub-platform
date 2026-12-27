#!/usr/bin/env bash
# Create only an entirely new isolated rehearsal. Never adopts an existing namespace.
set -euo pipefail
umask 077
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
web=opshub-rehearsal
data=opshub-rehearsal-data
test -z "$(kubectl get namespace "$web" "$data" --ignore-not-found -o name)"
helm=${HELM:-.tools/linux-amd64/helm}
# Only reviewed images for this standalone exercise, independent of GitOps pins.
api_image=ghcr.io/rae230/opshub-api@sha256:1b3cfcea03668ee7d22fa8e6b34c8810850ada43a4489e91a2656e40e7a89b31
web_image=ghcr.io/rae230/opshub-web@sha256:8847278f66510e70e69d812d6902af73ec981e916a783476d7902faf87d396f4
render(){
 "$helm" template opshub deploy/chart -n "$1" --set-string images.api="$api_image",images.web="$web_image" |
 backend/.venv/bin/python -c '
import sys,yaml
part=sys.argv[1]
for obj in yaml.safe_load_all(sys.stdin):
 if not obj: continue
 kind=obj["kind"]
 if kind=="HorizontalPodAutoscaler": continue
 if kind in ("Service","Deployment") and obj["metadata"]["name"]!=part: continue
 if kind=="ConfigMap" and part!="api": continue
 if kind=="Deployment" and part=="web":
  obj["spec"]["replicas"]=0
  obj["spec"]["template"]["spec"]["dnsConfig"]={"searches":["opshub-rehearsal-data.svc.cluster.local"]}
 print(yaml.safe_dump(obj,explicit_start=True))
' "$2"
}
for ns in "$web" "$data"; do
 kubectl create namespace "$ns"
 kubectl label namespace "$ns" pod-security.kubernetes.io/enforce=restricted
done
kubectl -n "$web" create -f deploy/rehearsal/web.yaml
kubectl -n "$data" create -f deploy/rehearsal/data.yaml
printf 'POSTGRES_USER=owner\nPOSTGRES_DB=opshub\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 32)" | kubectl -n "$data" create secret generic owner --from-env-file=/dev/stdin
printf 'JWT_SECRET=%s\nPOSTGRES_PASSWORD=%s\n' "$(openssl rand -hex 48)" "$(openssl rand -hex 32)" | kubectl -n "$data" create secret generic runtime --from-env-file=/dev/stdin
kubectl -n "$data" create -f deploy/db.yaml
kubectl -n "$data" rollout status statefulset/db --timeout=120s
kubectl -n "$data" create -f deploy/rehearsal/migrate.yaml
kubectl -n "$data" wait --for=condition=complete job/migrate-16b8fa6f65ae --timeout=120s
render "$data" api | kubectl -n "$data" create -f -
kubectl -n "$data" rollout status deployment/api --timeout=120s
render "$web" web | kubectl -n "$web" create -f -
