# Local GitOps
Use the dedicated lab context from docs/kubernetes.md. After bootstrapping storage, schema, runtime credentials and images run

```bash
kubectl create ns argocd
kubectl apply --server-side -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
kubectl apply -f deploy/gitops.yaml
kubectl -n argocd get application opshub
```

Expect Synced and Healthy once the controllers and application pods are ready. The public Git HTTPS URL needs no credentials. The AppProject allows only listed resource kinds in opshub. The chart uses the local images in values.yaml. Anyone who can push main can change application code and indirectly access runtime credentials. Use a protected, reviewed promotion branch and immutable registry digests before broader use. The lab auto-syncs changes without waiting for Actions. CI never commits or pushes. Argo owns the chart after adoption. Avoid direct Helm updates thereafter.

Change releaseLabel in deploy/chart/values.yaml, lint and render, review, scan and open a pull request into main. Wait for checks and the owner to merge. Refresh with kubectl -n argocd annotate application opshub argocd.argoproj.io/refresh=hard --overwrite and inspect the Application revision and deployment annotations. To roll back restore the previous value or image in a new reviewed pull request into main. Never reset Git history. HPA owns API replicas. Self-heal corrects drift. Automatic prune is off to protect against accidental removals. Database migrations need separate review.

The Application follows main at deploy/chart. Its own manifest is outside that directory. For an existing installation, apply changes to deploy/gitops.yaml separately in the verified kind-opshub-lab context. Check the live target and revision against GitHub.

```bash
kubectl -n argocd get application opshub -o jsonpath='{.spec.source.targetRevision} {.status.sync.status} {.status.health.status} {.status.sync.revision}{"\n"}'
git ls-remote origin refs/heads/main
```

## Staging promotion

Development stays in opshub with automatic sync. deploy/gitops-staging.yaml defines a separate AppProject and manual Application for opshub-staging. The base manifest follows main. The lab helper pins staging to a specific Git commit, while development continues following main. Review all chart changes since the previous staging sync. Helm rejects missing digests. A digest identifies content but does not establish provenance. Verify both against the same successful publish run.

1. Confirm a separate namespace with restricted pod security, independent PostgreSQL storage, migrated schema, restricted runtime credentials in a namespace-local runtime Secret, enforced network policies, image pull access and a private HTTPS route. These prerequisites are outside the staging chart. Never copy lab credentials or attach its PVC.
2. Copy the two published references to deploy/chart/values-staging.yaml and set releaseLabel to ghcr- followed by the published commit SHA or a unique 7–40 character lowercase hex prefix. Run the following from root.

   ```bash
   HELM=.tools/linux-amd64/helm bash scripts/check-environments.sh
   .tools/linux-amd64/helm template opshub deploy/chart -n opshub-staging -f deploy/chart/values-staging.yaml
   ```
3. Review the PR and rendered changes. After merge and prerequisite verification, apply deploy/gitops-staging.yaml in the intended context. In Argo CD review the diff and manually sync opshub-staging without pruning. Verify the revision, deployment readiness and HTTPS login. Secure cookies require HTTPS.
4. For rollback, restore the previous known-good pair through a reviewed PR, check schema compatibility, then manually sync and repeat health checks. Do not roll back storage. Retain the prior manifests or offline copies before switching releases.

## Verified release and recovery

Start from the repository root with the existing local staging namespace. Inspect the diff before syncing. The first SHA below is the configuration commit. The container source is 59fb5df, published in [attempt 2](https://github.com/rae230/opshub-platform/actions/runs/51632811136/attempts/2). The rollback target ab60e9d depends on its original two localhost digests remaining on the node. Confirm that with docker exec opshub-lab-control-plane crictl images --digests. Check schema compatibility before changing versions.

```bash
export KUBECONFIG="$PWD/.tools/kubeconfig"
kubectl config current-context
git diff ab60e9d be829b0 -- deploy/chart
bash scripts/staging-sync.sh be829b0 registry
kubectl -n opshub-staging get events --field-selector reason=Pulled
kubectl -n opshub-staging get pods -o custom-columns=NAME:.metadata.name,IMAGE:.status.containerStatuses[0].imageID
bash scripts/staging-browser.sh --smoke
# Only during a controlled drill
bash scripts/staging-sync.sh ab60e9d lab-v3
bash scripts/staging-browser.sh --smoke
bash scripts/staging-sync.sh be829b0 registry
bash scripts/staging-browser.sh --smoke
```

Confirm both image IDs match the requested release. The first pull was anonymous. A cached digest may be reused on later runs under IfNotPresent. Do not assume private pulls work. Before changing visibility, configure a separately managed read-only pull secret and test with a new node. This procedure changes only the staging Application and its deployed workloads. It never rolls back the database.

## Local staging without registry permissions

Use the existing single-node kind lab only. From the repository root export KUBECONFIG="$PWD/.tools/kubeconfig". Check the context is kind-opshub-lab. The offline overlay uses localhost references and pull policy Never. Preload the matching amd64 manifests into containerd as described in docs/kubernetes.md. Check the digests in deploy/chart/values-local-staging.yaml. A different build requires new reviewed digest references. Ensure the migration image matches the API before bootstrap.

```bash
bash scripts/staging-images.sh
bash scripts/staging-db.sh            # once, empty namespace only
bash scripts/staging-sync.sh ab60e9d lab-v3
bash scripts/staging-browser.sh       # once, empty accounts only
bash scripts/staging-browser.sh --smoke   # repeatable
kubectl -n argocd get applications
```

The browser exercise generates two synthetic accounts and stores passwords only under ignored .tools with mode 600. It terminates TLS on loopback for the test, pins a temporary certificate in Chromium and closes the listener on exit. The cluster web service speaks HTTP internally. For the verified rollback exercise, retain both local image pairs. Sync c1a8896 lab-v1 to restore the previous digests and ab60e9d lab-v3 to re-promote. Check the image IDs and repeat the smoke command after each sync. Never run bootstrap against an existing staging database. The staging Application stays pinned until explicitly synced again. Do not mix this overlay with the registry promotion procedure.

### Rebuild and import a local release

From root run `EXPORT_CI_IMAGES=1 bash scripts/stack-test.sh` with the project Node environment active. This produces opshub-api:ci and opshub-web:ci. Import both with the docker image save and ctr pipeline in kubernetes.md, substituting those tags. Use `docker exec opshub-lab-control-plane ctr -n k8s.io images ls` to find the linux/amd64 manifest digest for each imported tag. The local Docker image ID can differ from that digest. Keep the localhost repository names and update deploy/chart/values-local-staging.yaml with the corresponding manifest digests if different. Run `bash scripts/staging-images.sh` to bind them locally. Verify both manifests, scan, commit and push. Pass that reviewed commit to staging-sync.sh in place of the example SHA if the digests changed. A fresh clone alone does not include the historical images.

The separate database is outside Argo management. The first-install Job in deploy/migrate.yaml uses the pinned release API image for schema 91ac4ea13d02. Ensure registry access before bootstrap. The current staging database was subsequently upgraded using the [database maintenance procedure](runbooks/staging-database.md). Do not reapply a baseline database manifest over existing storage without checking the exact digest and reviewing the diff.

## V3.0 promotion

The previous staging release was pinned to 5e62348 with `bash scripts/staging-sync.sh 5e62348 registry`. Both pods pulled the b988179 registry pair. Run `bash scripts/staging-browser.sh --smoke` to repeat the HTTPS check. The previous registry configuration is be829b0. Review schema compatibility and registry availability before a rollback. The development Application continues tracking main and will pick up the new image references only after the owner merges the chart change.

## Reviewed GUI patches

In a trusted source checkout, download a successful Helm operation’s Git patch from Operations. The API verifies both public chart files against the baselines in backend/app/gitops.py. It declines unchanged inputs, missing files and changed baselines. The API image lacks the checkout, so use the approved JSON there. Review both chart files and the generator before refreshing their hashes after a promotion.

In a clean topic checkout at the reviewed baseline, inspect the patch and run `git apply --check /path/to/approved.patch`. Apply it only on the intended topic branch. Check `git diff` and run `bash scripts/check-environments.sh` with Helm available. Only the intended environment’s HPA and SLA settings should change. Staging explicitly pins these values to prevent inheritance from development. Keep image pins unchanged and submit the diff through normal PR review. Downloading a patch does not commit, push or synchronize an application.
