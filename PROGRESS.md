# Delivery handoff · 24 December 2026

Local application, Kubernetes, GitOps, monitoring and static AWS reference implemented. Overall status is partial. See docs/validation-report.md for tests and limitations. The learning guide maps milestones to commits.

## Current environment
- Use topic branches from main and submit changes through pull requests. Preserve backend_postgres_data and kind PVC data-db-0. The migrated development database has a restricted role. Initialize the first Compose administrator interactively only if needed.
- The lab has independent accounts. From the root set KUBECONFIG to "$PWD/.tools/kubeconfig" and verify kind-opshub-lab before changing anything. Follow docs/kubernetes.md for access. Never rerun first-time setup against the existing lab.
- Monitoring has no durable long-term storage or external notification destination. PR #1 merged at 7c38747. No cloud apply or GHCR publishing.

## Continuation
Check latest Actions and Argo status by SHA. Re-run the capstone in LEARNING_GUIDE.md after code changes. Verify IDE launches interactively. Review the two remaining Terraform findings before any future deployment. Obtain explicit registry publishing authorization and API access before publishing. The migration PR targets main. After owner merge, verify the main push workflow and Argo revision.

## V2 · 24 December 2026
The incident desk branch includes the previous portfolio walkthrough. Development uses ports 5173 and 8011. Review and merge through a PR, then promote matched API and web images together. Existing Compose and kind releases are unchanged.
V2.3 images are loaded on kind-opshub-lab. Argo follows main and will reconcile the chart after merge. SLA values are provisional. Test on localhost:5173 before review.

V2.4 adds opt-in publication on the branch containing V2.3. Pending owner review, hosted verification, registry authorisation and a separate digest promotion. The lab still uses preloaded images.

PR #3 merged at 6409bac. CI passed and Argo synced. V2.5 staging configuration tested locally, awaiting PR. Registry publication remains disabled. Resume with docs/gitops.md staging prerequisites before activation. Development will roll the API once on adoption of the configuration checksum.
