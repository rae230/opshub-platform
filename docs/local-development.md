# WSL2 setup
Use Linux Git, Docker Compose, Python 3.12 and curl. From repository root run

```bash
git clone --depth 1 -b v0.40.3 https://github.com/nvm-sh/nvm.git .tools/nvm
export NVM_DIR="$PWD/.tools/nvm"
. "$NVM_DIR/nvm.sh" --no-use
nvm install
. scripts/node.sh
npm ci --prefix frontend
cd backend
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
(umask 077; test -e .env || cp .env.example .env)
```

Only on first setup fill JWT_SECRET with 48 random bytes encoded as hex and fill the blank password in .env with a unique random value before starting PostgreSQL. Keep existing credentials for initialized volumes. Run from backend

```bash
chmod 600 .env
docker build -t opshub-postgres:17.12-runtime ../database
docker compose up -d --wait db
.venv/bin/alembic upgrade head
# Once per new local database with permission to create a login
.venv/bin/python -m app.runtime_role
# Once to create the first administrator interactively
.venv/bin/python -m app.bootstrap
.venv/bin/uvicorn app.main:app
```

Open http://127.0.0.1:8000/docs. Stop with Ctrl+C and docker compose stop db. Never remove the volume. Source scripts/node.sh again in each new root shell.

For isolated testing run this subshell from backend

```bash
(set -e; . .venv/bin/activate; . ../scripts/test-db.sh; alembic upgrade head; alembic check; pytest --cov=app -q)
```

The script starts a separate memory-backed PostgreSQL container and stops it at shell exit. Never source it in a long-lived interactive shell.

## VS Code
Open opshub.code-workspace in WSL. This preserves personal .vscode settings. Install recommended extensions as needed. The workspace selects backend/.venv/bin/python. Run the isolated test task, then the frontend build. To debug locally start Debug OpsHub API, run OpsHub Vite, then Debug incident desk. Place a breakpoint inside backend/app/incidents.py. Use a different browser profile from Compose since cookies share hosts across ports. The debugger launch UI is unverified.
