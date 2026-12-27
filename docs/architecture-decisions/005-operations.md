# Reviewed operations

## Deployment

Back up the database and validate an isolated restore before upgrading. From backend use the migration owner and run `.venv/bin/alembic upgrade head` followed by `.venv/bin/alembic check`. Revision 91ac4ea13d02 adds operations and artifacts. Existing runtime roles receive table privileges during upgrade. On fresh databases create the runtime role after migration. The previous release can ignore the extra tables. Keep them if reverting the application. The [release guide](../gui-release.md) covers migration of existing lab databases. The isolated rehearsal retains its original image and bootstrap Job.

## Review a version

Select a lab environment, open Helm values and validate the form. Request review and confirm. The requester can cancel before execution. A different active administrator can review the exact values under Operations and approve or reject. A successful request produces a downloadable version. The regular preview remains an unapproved draft. No deployment is triggered. Operators see their own requests and administrators see all requests.

## Concurrency and recovery

A UUID identifies one submission. Reuse with the same owner and payload returns the original ID. A partial unique index limits each target to one pending, queued or running operation. Decisions lock the row. PostgreSQL workers use SKIP LOCKED. The API lifespan starts one consumer per process. The first transaction records a claim. The second holds the operation lock, checks active roles again and commits the result, history and audit together. Authenticated snapshots and progress events expose operation transitions. Worker transitions are attributed to the requester, with the reviewer recorded separately.

If a worker exits after claiming, another can reclaim after two minutes. The worker rolls back incomplete local execution before retry. The runtime role cannot update an artifact or change the original payload. A successful Helm operation reads the stored JSON back and compares it to independently regenerated values. This verifies storage only.

This recovery strategy covers transactional local effects. A remote action requires a provider-side identity, reconciliation and a policy for ambiguous delivery before any retry. Never route arbitrary commands, credentials or provider endpoints through the payload.

## Active jobs

The Operations page opens a bounded server-sent events stream during queued or running work. Each snapshot opens a short database session, rechecks the access token, actor role and ownership, and closes the session before yielding. An idle or interrupted stream returns to normal authenticated requests. The fixed verification pipeline records each transition separately. Its read-only stages can safely repeat after recovery and require no second approver. Cancellation cannot reverse a completed step.

## Isolated rollout and logical recovery

An approved rollout can only target web in opshub-rehearsal. The worker checks ownership and approval, rebuilds the plan, compares the UID and generation, then issues a conditional patch. A request annotation reconciles an interrupted write. Availability checking uses a separate read after the write and does not hold a database transaction. A failed or ambiguous rollout requires inspection. The controller never mutates an Argo CD application. See [rehearsal setup](../runbooks/rehearsal.md).

The recovery adapter writes to a separate database with append-only privileges. It uses operation UUIDs to reconcile a previous remote commit. An updated incident or comment invalidates an earlier backup preview. See [scope and limits](../runbooks/incident-archives.md).
