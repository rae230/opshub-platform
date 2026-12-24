#!/usr/bin/env bash
set -eo pipefail
export KUBECONFIG="$PWD/.tools/kubeconfig"
test "$(kubectl config current-context)" = kind-opshub-lab
node=opshub-lab-control-plane
ip=$(kubectl get node "$node" -o jsonpath='{.status.addresses[?(@.type=="InternalIP")].address}')
test -n "$ip"
docker exec "$node" openssl x509 -in /var/lib/kubelet/pki/kubelet.crt |
 kubectl -n kube-system create configmap lab-kubelet --from-file=cert.pem=/dev/stdin --dry-run=client -o yaml | kubectl apply -f -
kubectl -n kube-system patch deployment metrics-server --type strategic -p "$(cat <<PATCH
spec:
  template:
    spec:
      hostAliases:
        - ip: "$ip"
          hostnames: ["$node"]
      volumes:
        - name: trust
          configMap: {name: lab-kubelet}
      containers:
        - name: metrics-server
          volumeMounts:
            - name: trust
              mountPath: /trust
              readOnly: true
          args:
            - --cert-dir=/tmp
            - --secure-port=10250
            - --kubelet-preferred-address-types=Hostname
            - --kubelet-certificate-authority=/trust/cert.pem
            - --kubelet-use-node-status-port
            - --metric-resolution=15s
PATCH
)"
kubectl -n kube-system rollout status deployment/metrics-server --timeout=120s
