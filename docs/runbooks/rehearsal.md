# Isolated deployment rehearsal

This opt-in local exercise manages one stateless Deployment named web in opshub-rehearsal. The backing API and PostgreSQL instance are in opshub-rehearsal-data. These namespaces are separate from the two Argo CD applications. The global lab selector does not retarget this control. The exercise uses previously published OpsHub images. It does not deploy the current source branch.

## One-time bootstrap

Use the existing kind-opshub-lab environment with working network policy enforcement, CoreDNS, default storage, the reviewed local PostgreSQL digest from deploy/db.yaml and the two reviewed web digests from backend/app/rollout.py. Check node resources and storage first. The chart requires local Helm 4 and backend/.venv with PyYAML. The script refuses to adopt either existing namespace.

Run `bash scripts/rehearsal-init.sh` once from the repository root. It creates two restricted namespaces, a new database claim, fresh private credentials, a migration job and an API matching the old release. The web Deployment starts at zero replicas. The database policy allows only API pods and the dedicated migration job. Web egress allows cluster DNS and the isolated API only. The additional DNS search suffix resolves the API Service across the namespace boundary. There is no ingress or public endpoint.

Inspect the workload and policies before enabling control. Do not put secrets, privileged service accounts or unrelated workloads into the web namespace. A native Deployment patch permission can edit more fields than this adapter exposes. Protect the token and local checkout accordingly.

## Session

Run `bash scripts/rehearsal-session.sh` from root. The bootstrap operator needs permission to issue a token for the rollout service account. The script stores the requested 30-minute token, CA and loopback endpoint under ignored .tools/rehearsal-session. Keep the directory private. The FastAPI client uses only these files. It connects to a fixed namespace and resource path, validates TLS and follows no redirects. The Role permits get and patch on web only.

Start the migrated source API with REHEARSAL_ENABLED=true as described in docs/frontend.md. Leave the setting off for normal deployments. The separate rehearsal API is an older release and does not host these controls.

1. Sign in as an operator. Open Deployment centre. At zero replicas, preview deployment. Review the image and desired replica count, then request the change.
2. A different administrator opens Operations, inspects the requested change and approves. Cancellation is available until execution starts.
3. Test scaling between one and three replicas, rolling restart, rollback to the previous pinned digest and promotion back to the reviewed digest. Each requires a fresh preview and approval.
4. Check the available replica count and image. For an independent network check run `kubectl --kubeconfig .tools/kubeconfig -n opshub-rehearsal port-forward --address 127.0.0.1 svc/web 18088:8080`. Request / and /api/v1/me on the loopback port. Expect HTTP 200 for the UI and 401 before signing in.
5. Stop the forward and disable rehearsal mode after use. Leave database storage intact.

The worker checks the reviewed UID and generation, uses the latest resource version as a write precondition and attaches a request identifier. An interrupted operation reconciles the identifier and observed state. An unexpected generation, missing authority or unconfirmed response requires inspection. No automatic rollback is attempted. A successful operation verifies the new generation, image, updated replicas, readiness and availability. It does not establish an application SLO.

For the optional browser test, begin with a fresh zero-replica rehearsal on the reviewed current image. Run `OPSHUB_ROLLOUT_TEST=1 REHEARSAL_ENABLED=true bash scripts/browser.sh`. The browser uses an isolated PostgreSQL database for its users and queue. It changes the real rehearsal web Deployment and finishes at one replica. The test deliberately fails if the initial workload is already serving traffic.
