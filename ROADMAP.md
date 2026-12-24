# Delivery sequence
0. Restore local DB and Linux tooling.
1. Secure API, migrations and isolated integration tests.
2. React workspace and real browser tests.
3. Build non-root images and exercise Compose persistence.
4. CI gates and registry delivery.
5. AWS reference modules and offline validation only.
6. Local Kubernetes, policy tests and Helm rollback.
7. Argo CD sync and drift exercise.
8. Observe traffic, alert and recover.
9. Security review, scan and remediate.
10. VS Code tasks and debugging.
11. Fresh clone, documentation and independent review.
See PROGRESS.md for actual completion.
V2.5 adds manual staging promotion with digest checks. Live staging validation remains pending.
