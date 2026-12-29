# Contributing to OpsHub

Start with the [local launcher](docs/self-hosting.md). Use a dedicated test workspace and invented records. Keep private workspace files, credentials, cookies, raw logs and database backups outside Git.

| Change | Start here |
|---|---|
| Navigation and incident screens | `frontend/src/Shell.tsx`, `frontend/src/main.tsx` |
| Integration setup and status | `frontend/src/Setup.tsx` |
| API and sign-in | `backend/app/main.py`, `backend/app/auth.py` |
| Local defaults and containers | `opshub.py`, `backend/local.yaml`, `backend/stack.yaml` |
| Configuration and data migrations | `backend/app/core/config.py`, `backend/alembic` |

For your own fork, keep the [MIT notice](LICENSE). To propose an upstream change, branch from current main, explain who benefits and describe how you tested it. Add a regression test for a fix and update the affected documentation. Use synthetic data in screenshots. Keep database migrations forward-compatible and preserve previous revisions. Test authorization in the API as well as the GUI.

For development, follow [local development](docs/local-development.md) and [frontend setup](docs/frontend.md). From the repository root, source `. scripts/node.sh` before Node commands. Use isolated PostgreSQL for mutation tests. Run `python3 -m unittest discover -s tests` for the launcher tests. Run `git diff --check` and a secret scan before sharing changes.

When reporting a bug, include your version, OS, Compose version, steps to reproduce and expected behavior. Do not publish secrets or private incident details. For a potential security issue, use a private maintainer contact or private vulnerability reporting when available.
