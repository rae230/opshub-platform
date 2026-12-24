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

Development stays in opshub with automatic sync. deploy/gitops-staging.yaml defines a separate AppProject and manual Application for opshub-staging. Both follow main, so review all chart changes since the previous staging sync. The staging values intentionally start empty and Helm refuses to render until both references are pinned. A digest identifies content but does not establish provenance. Verify both against the same successful publish run.

1. Confirm a separate namespace with restricted pod security, independent PostgreSQL storage, migrated schema, restricted runtime credentials in a namespace-local runtime Secret, enforced network policies, image pull access and a private HTTPS route. These prerequisites are outside the staging chart. Never copy lab credentials or attach its PVC.
2. Copy the two published references to deploy/chart/values-staging.yaml and update releaseLabel. Run the following from root. The second command fails intentionally before the first promotion.

   ```bash
   HELM=.tools/linux-amd64/helm bash scripts/check-environments.sh
   .tools/linux-amd64/helm template opshub deploy/chart -n opshub-staging -f deploy/chart/values-staging.yaml
   ```
3. Review the PR and rendered changes. After merge and prerequisite verification, apply deploy/gitops-staging.yaml in the intended context. In Argo CD review the diff and manually sync opshub-staging without pruning. Verify the revision, deployment readiness and HTTPS login. Secure cookies require HTTPS.
4. For rollback, restore the previous known-good pair through a reviewed PR, check schema compatibility, then manually sync and repeat health checks. Do not roll back storage. The initial empty pair is not a rollback target.
