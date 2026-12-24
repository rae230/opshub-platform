# Local deployment
Complete docs/local-development.md through the database migration and runtime login. The stack requires RUNTIME_PASSWORD and never injects the owner password into the API container. Initialize an administrator once from backend with .venv/bin/python -m app.bootstrap. From backend run

```bash
docker compose -f docker-compose.yml -f stack.yaml up -d --build --wait
docker compose -f docker-compose.yml -f stack.yaml ps
curl -I http://127.0.0.1:8080/
```

Expect healthy db, api and web and HTTP 200. Visit http://127.0.0.1:8080. Use docker compose -f docker-compose.yml -f stack.yaml stop to stop services. Keep the backend project name and volume. No TLS is configured. Use only on loopback. API cookies use local HTTP mode here. Nginx limits registration and login requests by peer address. API metrics are internal.

From repository root bash scripts/stack-test.sh uses a unique project and temporary PostgreSQL on tmpfs. Port 18080 must be free. The script stops only its disposable project. The test checks an API restart, not database restart.

The two application Dockerfiles install locked application packages and copy only selected files. The application Dockerfiles and Compose database pin registry digests. Review new digests, scan, and rebuild in isolation before promotion. Refresh tags and digests together. Re-run the isolated stack before updating a database image.

## Hardened database for isolated verification

Run `docker build -t opshub-postgres:hardened database` at root. The tests build it automatically. backend/hardened-db.yaml selects the disposable image tag and inherits the base capability restrictions. backend/smoke.yaml mounts UID 70 tmpfs for a new isolated database. Use `bash scripts/stack-test.sh` from root for the disposable exercise. Do not apply the overlay to existing storage without testing ownership, extension and collation compatibility against a restored copy. The persistent stack uses the distinct local tag opshub-postgres:17.12-runtime. Build that tag before first start as described in local-development.md. Maintenance requires the [development runbook](runbooks/development-maintenance.md).

## Run the tested registry pair

After first-time setup, from backend run `docker compose -f docker-compose.yml -f stack.yaml -f release.yaml up -d --no-build --wait`. This uses the same named volume. The release override resets the application builds and pins both remote digests. Omit release.yaml and use --build only for a deliberate local source build.
