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
.venv/bin/python -m pip install -r requirements.txt
(umask 077; test -e .env || cp .env.example .env)
```

Only on first setup fill the blank password in .env with a unique random value before starting PostgreSQL. Keep existing credentials for initialized volumes. Run from backend

```bash
chmod 600 .env
docker compose up -d --wait db
.venv/bin/alembic upgrade head
.venv/bin/python -m pytest -q
.venv/bin/uvicorn app.main:app
```

Open http://127.0.0.1:8000/docs. Stop with Ctrl+C and docker compose stop db. Never remove the volume. Source scripts/node.sh again in each new root shell.
