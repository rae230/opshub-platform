# OpsHub GUI · v3.4.0

Development and staging accepted [promotion bb80e95](https://github.com/rae230/opshub-platform/commit/bb80e95a9f0ceb9a7a44568301f86e071f5c89ea) on 27 December 2026. This is the proposed tag target. See the [company pilot assessment](company-readiness.md) for production gaps.

The [V3.4 source merge](https://github.com/rae230/opshub-platform/commit/b8fb5408ff26bd0092f6eb8d87c5a84fab0b94c0) adds in-app delivery results, configuration proposals, scheduled archives and mock infrastructure planning. The [publish workflow](https://github.com/rae230/opshub-platform/actions/runs/52162282965) builds the application pair. The promotion chart selects these digests separately from the source merge. Keep the v3.3.0 tag at 54942dd as the rollback reference.

## What users can access

Read [the GUI guide](gui-operations.md) for the account and integration boundaries. Standard public delivery views require outbound HTTPS but no personal repository login. The pinned images omit local checkout tools and do not receive service tokens or recovery credentials from the chart. Use the trusted persistent source workspace for local checks and mock planning. Use the sandbox for isolated recovery exercises.

The Helm review adapter compares exact chart bytes. The application image from b8fb540 predates the promotion pins. Use the matching promotion checkout for Helm review requests with the merged chart. Keep hosted review creation disabled in older API images. A mismatched baseline is rejected before any write.

## Choose a local instance

- Use [the sandbox](local-review.md) for disposable accounts and approval exercises. It listens on loopback port 5173.
- Use [source mode](frontend.md) with the existing migrated backend database for previous local credentials. Stop the sandbox first. Avoid running two API versions against one queue.
- For the pinned release, follow [Compose startup](../README.md#run-locally) after migration. Port 8080 uses existing Compose accounts. Run `bash scripts/stack-test.sh --release` for isolated testing instead.

## Database gate

V3.4 retains schema 91ac4ea13d02. The existing kind lab has already completed this upgrade. Do not rerun it there. New installations use the [fresh lab instructions](kubernetes.md). The standalone rehearsal retains its own older schema and migration image.

For another matching lab at revision 16b8fa6f65ae, pause writes and run `bash scripts/development-recovery.sh --include-staging` from the root. Require successful isolated restores and checksum checks for Compose, development and staging. Preserve the private directory outside Git. Supply the printed relative directory as the final argument to each command below.

```bash
bash scripts/upgrade-gui.sh opshub-staging "$backup"
bash scripts/upgrade-gui.sh opshub "$backup"
```

Review the result after each upgrade. The Job uses the pinned bootstrap API to advance to 91ac4ea13d02. Its temporary network policy permits only the migration Job to reach PostgreSQL. The helper checks PVC identities, counts and runtime permissions. If interrupted, inspect the Job and schema before retrying. Never recreate an existing database or downgrade the queue tables.

## Repeat the rollout checks

1. Check the promotion PR and [validation evidence](validation-report.md). Development follows main automatically. Confirm migration success before merge.
2. After owner merge, fetch origin and identify the exact promotion merge SHA. Check the main workflow and wait for the development Application to show that revision, Synced and Healthy. Verify both deployment images match the reviewed pins and both rollouts complete.
3. Inspect the staging diff, then run `bash scripts/staging-sync.sh "$merge_sha" registry` from the reviewed checkout. Confirm both digests, run `OPSHUB_GUI_SMOKE=1 bash scripts/staging-browser.sh --smoke` from the merged checkout. Set `OPSHUB_PUBLIC_CHECKS=1` as well on a checkout containing the extended delivery test to check repository reads and job results. This requires the existing synthetic operator, the local Node environment and Playwright Chromium. The test checks HTTPS login, role boundaries, incident retention, session revocation and the Operations page. It creates no incidents or operation requests.
4. Check the [dispatch prerequisites](ci-cd.md#reviewed-github-verification) separately. The sandbox disables dispatch. A dedicated credential and independent approval are required for a live test. Follow the returned Actions run to completion.
5. Record the application digests, configuration SHA, checks and any unavailable integrations before tagging v3.4.0. Keep the candidate unpublished until acceptance.

For rollback, restore the previous 2e1a077 image pair through a reviewed chart PR. Retain the upgraded schema, database volumes and backup directories. Review outstanding queue work before switching to the previous API, which cannot process it. Staging previously used configuration 54942dd. Cancel active automatic backup schedules before rollback because v3.3.0 does not process them. Follow [GitOps recovery](gitops.md) and repeat health checks.
