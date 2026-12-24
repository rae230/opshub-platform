# Local GitOps
Use the dedicated lab context from docs/kubernetes.md. After bootstrapping storage, schema, runtime credentials and images run

```bash
kubectl create ns argocd
kubectl apply --server-side -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
kubectl apply -f deploy/gitops.yaml
kubectl -n argocd get application opshub
```

Expect Synced and Healthy once the controllers and application pods are ready. The public Git HTTPS URL needs no credentials. The AppProject allows only listed resource kinds in opshub. The chart uses the local images in values.yaml. Anyone who can push the tracked branch can change application code and indirectly access runtime credentials. Use a protected, reviewed promotion branch and immutable registry digests before broader use. The lab auto-syncs changes without waiting for Actions. CI never commits or pushes. Argo owns the chart after adoption. Avoid direct Helm updates thereafter.

Change releaseLabel in deploy/chart/values.yaml, lint and render, review, scan and push a commit. Refresh with kubectl -n argocd annotate application opshub argocd.argoproj.io/refresh=hard --overwrite and inspect the Application revision and deployment annotations. To roll back restore the previous value or image in a new reviewed commit. Never reset Git history. HPA owns API replicas. Self-heal corrects drift. Automatic prune is off to protect against accidental removals. Database migrations need separate review.
