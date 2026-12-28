# PostgreSQL writer failover

OpsHub can reconnect to a promoted standby when two PostgreSQL endpoints are configured. A database operator or an external cluster manager must decide which server may accept writes. The API has no production promotion command.

## Application configuration

Use two endpoints of the same replicated PostgreSQL cluster. Verify the cluster identity, database, application roles, transport security and replication policy on both before enabling routing. Do not point the alternate at an independent database, another team's instance or the incident archive. OpsHub does not verify cluster identity.

- Keep POSTGRES_HOST and POSTGRES_PORT for the preferred endpoint.
- Set POSTGRES_ALTERNATE_HOST and optionally POSTGRES_ALTERNATE_PORT on every API and worker. The alternate port defaults to 5432. Restart the processes after changing the configuration.
- Leave POSTGRES_ALTERNATE_HOST empty to use the existing single endpoint. Existing team Compose projects remain single-database installations. The settings do not create replication.

New runtime connections request a read-write server. The pool also discards a connection found to be read-only at checkout. Each candidate has a five-second connection timeout. DNS, network conditions and connection pooling affect recovery time. A healthy existing connection can remain on the alternate when the preferred endpoint comes back. Do not assume automatic failback.

The API readiness check rejects recovery and read-only transactions. It also checks access to application tables. Readiness does not prove synchronous commits can complete or that a replica is current. The liveness endpoint is independent of database readiness.

## Incident procedure

1. Check the database manager's replication state, replay position and current writer. Stop conflicting routing changes and reconcile uncertain writes before retrying them.
2. Require confirmation that the former writer is fenced, meaning it cannot accept writes even if connectivity returns. If ownership is uncertain, keep writes stopped. Follow the approved database failover procedure and agreed data-loss policy.
3. Verify the new writer's synchronous standby requirements. A setting that waits for an unavailable replica can leave commits blocked after promotion. Use the approved durability policy.
4. After promotion, confirm API readiness. Sign in as an administrator, open **Database manager** and select **Refresh**. Check the connection label and transaction mode. Verify a controlled write and readback, audit history and any interrupted operations.
5. Rebuild or rejoin the old writer as a standby under the database manager's control. Verify replication and independent backups before declaring redundancy restored.

Schema migrations and role provisioning continue to target the configured preferred host. During a failover, suspend these tasks until the deployment administrator has verified and configured the intended writer. To return to one endpoint, point the preferred host at the verified writer, clear the alternate and restart application processes during an approved window.

## Local rehearsal

From the checkout root with Docker and the backend development environment installed, run

```bash
bash scripts/postgres-failover.sh
```

This script creates two disposable PostgreSQL containers with temporary storage, a private replication network and loopback client ports. It initializes a synthetic administrator and a restricted runtime role. After synchronous replication starts, it writes an incident and comment through the application and checks standby readback. It removes the source container and checks its absence before promoting the standby. A successful run verifies the original session, incident history and a second write through the same application process.

The timer covers primary removal through verified readback. The drill deliberately runs with a single surviving writer after promotion. It tests neither automatic leader election nor independent host failure. It does not run background workers or simulate concurrent production traffic.
