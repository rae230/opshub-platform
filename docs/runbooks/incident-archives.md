# Reviewed incident archives

For a [team deployment](../team-workspaces.md#enable-a-teams-recovery-service), use the team provisioning command instead of the manual setup below.

For the standalone desk, use a trusted local source API and a separate PostgreSQL 17 database named opshub_recovery on loopback. This optional integration is disabled by default. Choose a dedicated cluster with independently protected storage for meaningful fault isolation. Enable encrypted storage and restrict operator access to the database. The archive contains incident text, identifiers and comments.

## Provision once

Use a database owner on the recovery cluster. Create an empty database and a separate login without administration privileges. Set the login password interactively. Do not put it in a shell command, Git or the browser.

```sql
CREATE DATABASE opshub_recovery;
CREATE ROLE opshub_archiver LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
\password opshub_archiver
\connect opshub_recovery
\i database/recovery.sql
```

Run psql from the repository root for the relative path. The owner creates an isolated schema. The login receives schema usage and SELECT and INSERT only. Provide RECOVERY_PORT and the secret RECOVERY_PASSWORD to the backend through its private environment. Keep local environment files mode 600. Run one OpsHub installation per recovery database. Never configure a shared archive across unrelated workspaces.

## Check recovery status

Open **Backup and recovery** and choose **Refresh recovery status**. Check the latest archive timestamp, the isolated restore count for each archive and the next scheduled window in UTC. The counter records committed restore copies. Use **Operations** for the approval and execution history. A scheduled window is not evidence of a completed backup.

If the archive is unreachable, leave the source running and check the recovery service, network, credentials and team binding. Refresh after recovery. A failed or missed schedule needs a new request and independent approval. Check the latest archive before repeating a request.

## Procedure

1. As an operator, open Backup and recovery. Select Preview backup. Confirm the counts and submit. Only metadata and the content fingerprint reach the browser.
2. A separate administrator reviews the request in Operations. If incidents or their timelines changed before execution, start again with a fresh preview. An archive is one consistent read of up to 5,000 incidents and 10,000 associated timeline entries. Larger snapshots are refused.
3. Open the latest archives, select Preview restore and request review. A different administrator must approve. The operation UUID isolates each restored set in recovery.incidents and recovery.events. The worker compares the restored values with the original JSON. The app never overwrites source rows or reconnects the live application to a restored set.
4. If the worker loses contact during commit, check the operation UUID against recovery.archives or recovery.restores before creating another request. Reprocessing the same UUID reconciles with existing rows.

This is logical recovery of incidents and timelines only. Identity, permissions, sessions and other audit data are excluded. Keep the full private pg_dump and isolated restore procedures in place. The latest 25 archives are listed. There is no automatic pruning. Monitor storage and define retention with the owner.

## Reproduction

Run `bash scripts/check-recovery.sh` and `OPSHUB_TEST_RECOVERY=1 bash scripts/browser.sh` from root. Each creates two separate databases within a single disposable PostgreSQL cluster. The second database is accessed with the restricted role. The tests exercise data consistency and permission boundaries, not off-host disaster recovery.

## Rehearse source database loss

Run `bash scripts/restore-test.sh` from the checkout root with Docker, GnuPG 2.4, OpenSSL and the backend development virtual environment installed. The script uses disposable PostgreSQL clusters and synthetic users. It creates a private temporary dump, excludes session rows, encrypts and verifies a copy in another temporary directory, removes the plaintext and source container, decrypts and checks the original dump checksum and restores into a fresh cluster in one transaction. It checks migration drift, recreates the runtime role and exercises readiness, fresh login, access restrictions, incident history, a pending approval and a new write. It does not run the operation worker.

The timer includes target creation, restore, verification and target teardown. It omits detection, backup transfer, human decisions and traffic cutover. Do not use it as a production recovery guarantee. Both clusters and the temporary file share a host.

For an off-host exercise, first identify an independently managed destination, backup owner, acceptable data loss and downtime. Protect the backup and deployment configuration separately. Keep workers stopped until pending and running operations have been reconciled with their external effects. Verify access and rotate session credentials before allowing traffic.

## Prepare an encrypted copy for transfer

This Linux deployment tool accepts an existing PostgreSQL custom-format dump. It is separate from the GUI incident archive schedule. Use only a trusted dump from the correct team. The tool preserves the entire input, including any session rows the original export included.

Before any live transfer, approve the destination and recovery operator. Use a private staging directory on protected storage. Have the deployment secret manager supply one independently generated random 32-byte key per backup, encoded as a single line of 64 lowercase hexadecimal characters in a file owned by the operator with mode 600. Keep a recoverable copy in separate custody. Never put the key alongside the backup, in Git or in a command argument.

From the repository root, with the three variables pointing to absolute file paths outside the checkout, run

```bash
bash scripts/portable-dump.sh seal "$DUMP_FILE" "$ENCRYPTED_COPY" "$KEY_FILE"
```

This uses GnuPG symmetric encryption, checks the encrypted copy against the input and publishes a new file using a hard link. Use a local filesystem supporting hard links for staging. Only transfer the completed encrypted file to approved storage. Use a unique filename and retain the previous known-good backup. Record the team, timestamp, retrieval location, key reference and checksum of the encrypted file in an independently protected inventory.

Retrieve the encrypted file on an isolated recovery host. Check the inventory and checksum before opening it. Use a fresh private output path on protected local storage.

```bash
bash scripts/portable-dump.sh open "$RETRIEVED_COPY" "$NEW_DUMP" "$KEY_FILE"
```

Opening a file creates a plaintext dump. Follow the isolated restore procedure, verify access and application records, and dispose of plaintext under the recovery policy. A successful file comparison cannot establish availability after a host failure. A complete exercise must retrieve both the file and its key independently of the original host.

Run `bash scripts/check-portable-dump.sh` for synthetic file handling tests. The independent restore drill generates a disposable key and makes no network transfer.

## Company-managed NFS or SMB share

A Linux deployment administrator mounts a dedicated, access-controlled directory for each team. Configure the approved server, transport protection and access controls through the company storage process. Verify the server and export independently before transfer. The helper checks the mounted filesystem type using Linux procfs. It cannot establish which company owns the server. The team prefix organizes files. Enforce isolation with storage permissions.

Use Python 3.11 or newer, GnuPG 2.4 and absolute paths without symbolic links. Keep the source, key, temporary staging and restore output on protected local storage. Allow room for another copy of the encrypted file. Run from the checkout root after the export has completed. This command encrypts the original custom dump itself.

```bash
python3 scripts/share_backup.py send "$SHARE" support "$DUMP_FILE" "$KEY_FILE"
```

Record the printed receipt in an independent protected inventory. The helper opens the destination directory, checks for nfs, nfs4, cifs or smb3, creates a unique file exclusively, flushes it and compares its readback digest. A missing mount stops the upload. An interrupted write may leave an incomplete encrypted file without a receipt. Exclude such files from restore selection and follow the storage owner's cleanup procedure.

On the recovery host, mount the same team directory and retrieve the key and receipt independently. Use a new output filename.

```bash
python3 scripts/share_backup.py fetch "$SHARE" support "$NEW_DUMP" "$KEY_FILE" --receipt "$RECEIPT"
```

The helper checks the encrypted file against the supplied receipt before opening it locally. The restore and application checks are separate steps. Use `--staging` with an absolute local directory to override /tmp. This host tool does not upload scheduled GUI incident archives automatically.

Run `backend/.venv/bin/python -m pytest -q scripts/test_share_backup.py` for the local fixture tests. For live acceptance, use synthetic data on a test export, check access denial for another team, retrieve from a second host and record the recovery time. Keep credentials and mount configuration outside the report.

## Connect the GUI

The optional integration uses one trusted API host per workspace. The host administrator owns storage configuration, dump preparation and key custody. The GUI handles preview, independent approval, cancellation before execution, transfer and status. Use a dedicated account and a separate share export for each team. Configure storage permissions and network protections before enabling it.

For a Linux source checkout, set SHARE_ROOT to a private absolute local directory owned by the API user with mode 700. Set SHARE_TEAM to a lowercase team ID matching TEAM_ID when present. Use the same Python and GnuPG prerequisites as the command-line transfer. Restart the API after configuration.

For a local Compose team, prepare /var/lib/opshub-shares/TEAM on the Docker host. Replace TEAM with the actual team ID. Use owner 10001 and mode 700. The optional image includes GnuPG, Bash and file utilities. Create an empty marker file named TEAM.share in the deployment user's ~/.config/opshub/teams directory and run the existing team start command during a maintenance window. The marker contains no secrets. The overlay mounts the private directory at /transfer and mounts the three transfer scripts read-only. Removing the marker and running start again removes the transfer configuration.

For either deployment, prepare these entries within the private directory.

| Entry | Purpose |
|---|---|
| network/ | Mount the approved NFS or SMB export here before starting the service. Verify the deployment sees the mount. Recreate the API container after remounting. |
| prepared.dump | A complete, private PostgreSQL custom dump for this team. Exclude sessions. Confirm the export independently. |
| transfer.key | The matching per-backup key file, owned by the API account with mode 600. Keep a protected independent copy. |
| retrieved-UUID.dump | New plaintext retrieval output. Restrict access and remove it under the recovery policy after verification. |

Keep the export and key stable through review and execution. Allow space for a snapshot and encrypted staging copy. Previews have a 30-second helper timeout and transfers have a five-minute helper timeout. Use a separate approved procedure for larger exports. The destination identifier reflects the local mount and directory. It does not authenticate the remote server. Ensure storage is available and verify the server with your administrator. Never use a shared writable export across unrelated teams.

Follow the [GUI procedure](../gui-operations.md#transfer-an-encrypted-database-backup). Keep the independently operated CLI available if the original API or its database is lost.
