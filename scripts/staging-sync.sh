#!/usr/bin/env bash
set -euo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
sha=$(git rev-parse --verify "$1^{commit}")
[[ $sha =~ ^[0-9a-f]{40}$ ]]
label=${2:-lab-v1}
case $label in
  registry)
    values=values-staging.yaml
    label=$(git show "$sha:deploy/chart/$values" | awk '$1=="releaseLabel:"{print $2}')
    [[ $label =~ ^ghcr-[0-9a-f]{7,40}$ ]] ;;
  *)
    [[ $label =~ ^lab-v[0-9]+$ ]]
    values=values-local-staging.yaml ;;
esac
# Check the selected revision, not the working tree.
for part in api web; do
  ref=$(git show "$sha:deploy/chart/$values" | awk -v k="$part:" '$1==k{print $2}')
  prefix=localhost
  if [[ $values == values-staging.yaml ]]; then prefix=ghcr.io/rae230; fi
  [[ $ref == "$prefix/opshub-$part@sha256:"* && ${ref##*:} =~ ^[a-f0-9]{64}$ ]]
done
sed -e "s/targetRevision: main/targetRevision: $sha/" \
    -e "s/values-staging.yaml/$values/" \
    -e "/valueFiles:/a\      parameters: [{name: releaseLabel, value: $label}]" deploy/gitops-staging.yaml |
  kubectl apply -f -
kubectl -n argocd patch application opshub-staging --type merge -p "{\"operation\":{\"sync\":{\"revision\":\"$sha\",\"prune\":false}}}"
for i in {1..60}; do
  state=$(kubectl -n argocd get application opshub-staging -o jsonpath='{.status.sync.revision} {.status.sync.status} {.status.health.status} {.status.operationState.phase}')
  if [[ $state == "$sha Synced Healthy Succeeded" ]] &&
    [[ $(kubectl -n opshub-staging get deploy api -o jsonpath='{.spec.template.metadata.annotations.opshub\.io/release}') == "$label" ]]; then
    for part in api web; do
      kubectl -n opshub-staging rollout status "deployment/$part" --timeout=120s
      ref=$(git show "$sha:deploy/chart/$values" | awk -v k="$part:" '$1==k{print $2}')
      actual=$(kubectl -n opshub-staging get deployment "$part" -o jsonpath='{.spec.template.spec.containers[0].image}')
      test "$actual" = "$ref"
      echo "$part $actual"
    done
    echo "$state $label"
    exit 0
  fi
  sleep 3
done
echo "$state" >&2
exit 1
