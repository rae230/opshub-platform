# Run your own OpsHub

OpsHub is [MIT licensed](../LICENSE). Keep the copyright and license notice with copies. You can host the full source yourself, change the interface, replace integrations and run the incident desk without a repository account.

## First start

Use a local Docker engine with Linux containers, a Compose plugin that supports `!override`, and Python 3.9 or newer. The launcher uses only the Python standard library. Linux and Ubuntu under WSL2 are the tested path. The first build needs internet access for base images and dependencies. No Git checkout is required.

1. Download and extract the [source ZIP](https://github.com/rae230/opshub-platform/archive/refs/heads/main.zip). Use the source tree that includes `opshub.py`. The old V3.4 archive does not include it.
2. Start Docker. Open a terminal inside the extracted folder and run `python3 opshub.py`.
3. Enter a full name, valid email address and password twice when prompted. Password characters stay hidden. No account or password is preinstalled.
4. Open [the local desk](http://127.0.0.1:8080). Sign in, choose **New incident**, save it, reopen it and add a team comment. Reload to confirm the timeline.

The launcher builds the database, API and web images from the downloaded source. It generates database credentials and a session signing key, applies migrations, provisions the restricted API database role and creates the first administrator interactively. Only the web port is published. The database and API run inside the Compose network. The endpoint uses HTTP on loopback.

## Change preferences

Run these commands from the same source tree. You can combine the options. Each successful start remembers the supplied preferences for that instance.

| Goal | Command |
|---|---|
| Set the toolbar name and web port | `python3 opshub.py start --name "Orbit Support" --port 8088` |
| Set resolution targets for levels 1 through 4 in hours | `python3 opshub.py start --sla 2 6 18 48` |
| Allow account requests | `python3 opshub.py start --registration open` |
| Close registration without disabling existing users | `python3 opshub.py start --registration closed` |
| Allow administrators to read a public GitHub repository | `python3 opshub.py start --repository owner/project` |
| Disconnect repository reads | `python3 opshub.py start --repository off` |
| Check services or stop them | `python3 opshub.py status` or `python3 opshub.py stop` |
| Resume with saved preferences | `python3 opshub.py` |

After changing port, use the new address printed by the launcher. Current SLA targets also affect calculated deadlines for existing incidents. Registration starts closed. Independently verify requesters in **People** before granting a role. Closing registration leaves approved accounts active.

Repository access starts disabled. When enabled, GitHub's public API must be reachable and rate limits apply. The workflow view expects verify.yml. The reference lab repository is reserved. For private repositories, choose the [company deployment](company-setup.md) with a dedicated read-only identity. Keep access tokens out of commands and the browser.

## Separate workspaces and upgrades

Use `python3 opshub.py start --instance support --port 8090` for another workspace. Include `--instance support` on subsequent commands for that workspace. The default ID is `local`. IDs use 1–24 lowercase letters and digits, beginning with a letter. Use separate browser profiles for simultaneous workspaces on the same hostname. Browsers share cookies across ports. Existing developer, Compose and sandbox logins belong to their original databases.

Each instance has a dedicated database volume and a private file under `~/.config/opshub/local/<instance>.json`. Keep this file private. It contains the volume's project identifier, credentials and signing material. It does not contain incident data. Keep protected backups of both the file and PostgreSQL data. Test recovery separately. Avoid volume pruning and never commit or share the file. Stopping services retains the volume.

Before upgrading, verify your backup and review migration changes. Stop the old instance. Extract the new source under the same OS user, keep the same Docker context and instance ID, then run `python3 opshub.py start --rebuild`. The launcher rebuilds services and applies migrations. An existing administrator remains in place. An application rollback across incompatible migrations needs a separate recovery plan.

## Troubleshooting

- **Port occupied.** Retry the same instance with `--port 8088` or another free port between 1024 and 65535.
- **Docker unavailable or unsupported YAML tag.** Start Docker, check `docker compose version` and update the Compose plugin if it rejects `!override`. Use a local Docker context.
- **Interrupted first start.** Repeat the same command and options. If setup already created your administrator, sign in with that account.
- **Database volume missing.** Check the selected Docker context and restore the matching volume and private file before restarting. A different instance ID creates a separate database.
- **Local changes absent.** Run `python3 opshub.py start --rebuild` after editing the source. See [contributing](../CONTRIBUTING.md) for the code layout.

## Deploy beyond your computer

The local launcher is for one trusted machine. Keep PostgreSQL and the API private. For network deployment, choose an HTTPS reverse proxy, secure cookies, managed secrets, persistent storage and a tested recovery strategy. Review [security](security.md) and the [deployment architecture](architecture.md). The supplied Kubernetes and GitOps examples include project-specific namespaces and image references. Adapt and review them for your own environment. Corporate sign-in, network shares and failover are optional deployment choices.
