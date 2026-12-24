# Failure and recovery
Keep a second terminal on kubectl -n opshub get pods -w. Limit tests to kind-opshub-lab. Check current context and never remove a PVC.

1. Run bash scripts/drill.sh. It points only the drill Service at an empty selector and polls Alertmanager. Expect 0, 1, 0. On interruption restore with kubectl apply -f deploy/sre/drill.yaml and inspect endpoints. Real outage triage starts with Argo health, Endpoints and pod events. Compare /live with /ready and inspect the corresponding Loki request id.
2. Run kubectl create -f deploy/sre/failure-job.yaml. This Job starts a real API without database access, exits once after liveness and restarts. Inspect kubectl -n opshub get pods and logs for one restart and completion.
3. Run bash scripts/db-drill.sh. Only its temporary PostgreSQL container pauses. Five /ready checks change from 200 to 503 to 200. Liveness remains up. For unexpected DB failure check network policies, DNS and the database readiness probe before changing credentials.
4. For bad releases restore reviewed chart values through Git. Confirm Argo Synced and Healthy, request rate, resolved alerts and representative browser paths. Record impact, timeline, contributing factors and follow-up work.

## Backup
For Compose run from backend with an encrypted, access-controlled backup destination outside Git. Set BACKUP to a new file path. Use a separate disposable target with matching PostgreSQL major version for restores.

```bash
(umask 077; set -C; docker compose exec -T db sh -c 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$BACKUP")
docker compose exec -T db pg_restore --list < "$BACKUP" > /dev/null
```

Restore with pg_restore --no-owner --no-acl --exit-on-error against a newly created isolated database. Reapply restricted grants, check revision and counts, validate login and timeline in isolation before cutover. This procedure has not been rehearsed against development data. Never overwrite the active database. Test a daily backup and quarterly restore before relying on a 24-hour recovery point.

For a repeatable synthetic rehearsal use bash scripts/restore-test.sh from root. It migrates an isolated PostgreSQL container, inserts a fixture, dumps it, restores into a second database and asserts the incident count and revision. It does not measure recovery of a full-sized dataset.
