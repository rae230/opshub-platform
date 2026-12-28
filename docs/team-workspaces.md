# Isolated team workspaces

OpsHub runs a separate web service, API, PostgreSQL database and worker for each team. Each local Compose project gets its own network, volume, database credentials and session signing key. The API binds sessions and Microsoft sign-in attempts to its team ID. The team menu lists configured destinations for signed-in staff. Opening a destination requires a valid session there.

This pilot uses separate deployments on one trusted Docker host. The host administrator can access all projects. The design does not provide shared reporting, automatic membership provisioning, cross-team approvals or host failure isolation.

## For team members

Select **Team** in the toolbar and open a destination. Save edits first. Sign in to that workspace or request access with an approved email domain. A team administrator must verify your identity and approve the account in **People**. An administrator in one team has no automatic privileges in another. Signing out or ending sessions affects only the current team. Repeat offboarding in every team.

## For the deployment administrator

Use a dedicated Linux pilot host with Docker Compose supporting !override, the backend virtual environment and synthetic records. Run commands from the checkout root. Reserve unused loopback addresses from 127.0.0.2 through 127.0.0.254. The example uses the same port on different hosts because browsers share cookies across ports on one host. Do not expose these HTTP endpoints to a network.

Register each team once. Replace the examples with approved team IDs, loopback address suffixes, repositories and email domains. Choose lowercase alphanumeric IDs that start with a letter.

```bash
backend/.venv/bin/python scripts/teams.py add support 20 example-org/support example.org
backend/.venv/bin/python scripts/teams.py add platform 21 example-org/platform example.org
backend/.venv/bin/python scripts/teams.py init support
backend/.venv/bin/python scripts/teams.py init platform
```

Each init builds the images, initializes a fresh database, applies migrations and prompts for the first administrator. Use distinct credentials. Visit http://127.0.0.20:8080 and http://127.0.0.21:8080 from the same Linux host. The existing desk on port 5173 stays independent. The pilot uses local authentication and read-only public repository queries. It does not copy lab tokens, Microsoft credentials or recovery targets.

Use `backend/.venv/bin/python scripts/teams.py stop support` to stop a team and `backend/.venv/bin/python scripts/teams.py start support` to resume. After adding teams, run start for existing teams to refresh their menus. Keep the private files in `~/.config/opshub/teams/` protected and backed up with the corresponding databases. They contain credentials. Never paste them into support tickets. Do not reuse names, move a team to another team's database or rename project volumes.

For a separately managed HTTPS deployment, give each team a distinct trusted hostname, database server, keys and repository identity. Configure COMPANY_MODE, TEAM_ID and a POSTGRES_DB named opshub_ followed by the team ID. TEAM_DIRECTORY is an administrator-managed JSON object such as `{"support":"https://support.example.org"}` containing only other teams. Use secure cookies. Review the [Entra guide](entra.md) for each deployment. Each team needs its own verified mappings and redirect URI. Verify recovery and offboarding before a real rollout.

## Repeat the isolation test

Install frontend dependencies and Playwright Chromium first. Reserve 127.0.0.212 and 127.0.0.213 on port 8080. Run from the checkout root.

```bash
. scripts/node.sh
backend/.venv/bin/python scripts/team-test.py
```

The test uses two temporary Compose projects with PostgreSQL on tmpfs. Both use the same administrator email and create incident 1. The test compares records, checks that the other team's password and sessions fail and exercises the workspace menu in Chromium. It removes its temporary containers without deleting persistent volumes.

## Enable a team's recovery service

After initializing a team, a deployment administrator can add a private PostgreSQL archive service. From the checkout root run the following once per team during a maintenance window. This builds and starts the current API and web images.

```bash
backend/.venv/bin/python scripts/teams.py recovery support
```

The service uses its own credentials and persistent volume. PostgreSQL has no published port. Protect the team's private .recovery file alongside its deployment configuration. The API checks the team binding before reading or writing the archive. A retry with the same credentials preserves existing archives. Do not remove or regenerate these files to fix a connection failure.

Open **Backup and recovery**. Request a backup, have another administrator approve it, then request a restore and obtain independent approval again. Refresh the page and check the isolated restore count. Use the [archive runbook](runbooks/incident-archives.md) for schedules and limits.

The team service shares the Docker host with the source. Loss of that host can affect both copies. Arrange independent encrypted off-host protection and test full recovery before trusting the deployment with company data.

## Optional API failover

A team pilot can run two API containers behind a private HAProxy service. The router checks /ready, which includes the application database. Two consecutive failures remove an instance from rotation. Two successful checks bring it back. Requests already in flight during detection can still fail. Check **Operations** and the relevant record before resubmitting a write.

Both instances share the team's signing key, database and operation queue. If you enable network transfers, they also need the same approved staging directory and share. The web container, router, PostgreSQL server and Docker host remain individual failure points. This pilot cannot survive loss of that host.

### Enable for an initialized team

Use a maintenance window. Ensure the team is idle and check available memory for the second API and router. From the checkout root, replace support with the team's ID.

```bash
touch ~/.config/opshub/teams/support.ha
backend/.venv/bin/python scripts/teams.py start support
```

Sign in and open **Service catalogue**. Check for **2 of 2 replicas ready**. Use **Check again** to refresh. A count of one indicates reduced capacity. Postpone maintenance and inspect the unhealthy API container and its database connection. An unavailable count means the API could not obtain valid router data. When both instances are down, the page itself may be unreachable. Keep an independent external availability monitor. Request totals and latency apply only to the responding worker.

To return to one API, stop the team while the marker is present, move the marker aside and start the same project. Preserve its private configuration and volumes. The optional router may remain stopped as an orphan.

```bash
backend/.venv/bin/python scripts/teams.py stop support
mv -n ~/.config/opshub/teams/support.ha ~/.config/opshub/teams/support.ha.disabled
backend/.venv/bin/python scripts/teams.py start support
```

### Rehearse without affecting an existing team

Use Linux with Docker Compose, the backend development environment, frontend dependencies and Playwright Chromium. Reserve 127.0.0.214 on port 8080. From the repository root run

```bash
. scripts/node.sh
backend/.venv/bin/python scripts/api-failover.py
```

The drill uses a new random Compose project with PostgreSQL on tmpfs. It pauses each API separately and checks the same signed-in session after the router reports one ready instance. It verifies reads, new incidents, the browser warning and return to two ready instances. Observation times include polling and local load. They do not establish a production recovery time or guarantee that all in-flight requests succeeded.
