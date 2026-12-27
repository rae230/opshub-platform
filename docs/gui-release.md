# OpsHub GUI release candidate · v3.3.0

Both local Argo CD applications accepted [promotion commit 54942dd](https://github.com/rae230/opshub-platform/commit/54942dd4d726d4b03459e8ce656dd597a5b56ae0) on 27 December 2026. This is the candidate tag target. The source commit is `2e1a077fe434304577e6f67c9fa4540320fae3fb`. Its [publish run](https://github.com/rae230/opshub-platform/actions/runs/52147180142) produced the API and web digests pinned in backend/release.yaml, deploy/chart/values.yaml and deploy/chart/values-staging.yaml. A later promotion merge can publish another pair. Keep these reviewed pins until a separate promotion.

## Choose a local instance

- Use [the sandbox](local-review.md) for disposable accounts and approval exercises. It listens on loopback port 5173.
- Use [source mode](frontend.md) with the existing migrated backend database for previous local credentials. Stop the sandbox first. Avoid running two API versions against one queue.
- For the pinned release, follow [Compose startup](../README.md#run-locally) after migration. Port 8080 uses existing Compose accounts. Run `bash scripts/stack-test.sh --release` for isolated testing instead.

## Database gate

The existing kind lab has already completed this upgrade. Do not rerun it there. New installations use the [fresh lab instructions](kubernetes.md). The standalone rehearsal retains its own older schema and migration image.

For another matching lab at revision 16b8fa6f65ae, pause writes and run `bash scripts/development-recovery.sh --include-staging` from the root. Require successful isolated restores and checksum checks for Compose, development and staging. Preserve the private directory outside Git. Supply the printed relative directory as the final argument to each command below.

```bash
bash scripts/upgrade-gui.sh opshub-staging "$backup"
bash scripts/upgrade-gui.sh opshub "$backup"
```

Review the result after each upgrade. The Job uses the release API to advance to 91ac4ea13d02. Its temporary network policy permits only the migration Job to reach PostgreSQL. The helper checks PVC identities, counts and runtime permissions. If interrupted, inspect the Job and schema before retrying. Never recreate an existing database or downgrade the queue tables.

## Repeat the rollout checks

1. Check the promotion PR and [validation evidence](validation-report.md). Development follows main automatically. Confirm migration success before merge.
2. After owner merge, fetch origin and identify the exact promotion merge SHA. Check the main workflow and wait for the development Application to show that revision, Synced and Healthy. Verify both deployment images match the reviewed pins and both rollouts complete.
3. Inspect the staging diff, then run `bash scripts/staging-sync.sh "$merge_sha" registry` from the reviewed checkout. Confirm both digests, run `OPSHUB_GUI_SMOKE=1 bash scripts/staging-browser.sh --smoke` from the acceptance branch or a checkout containing the extended smoke test. This requires the existing synthetic operator, the local Node environment and Playwright Chromium. The test checks HTTPS login, role boundaries, incident retention, session revocation and the Operations page. It creates no incidents or operation requests.
4. Check the [dispatch prerequisites](ci-cd.md#reviewed-github-verification) separately. The sandbox disables dispatch. A dedicated credential and independent approval are required for a live test. Follow the returned Actions run to completion.
5. Record the application digests, configuration SHA, checks and any unavailable integrations before tagging v3.3.0. Keep the candidate unpublished until acceptance.

For rollback, restore the previous b988179 image pair through a reviewed chart PR. Retain the upgraded schema, database volumes and backup directories. Review outstanding queue work before switching to the previous API, which cannot process it. Staging previously used configuration 5e62348. Follow [GitOps recovery](gitops.md) and repeat health checks.
