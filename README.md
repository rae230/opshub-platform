# OpsHub
Single-team incident management portfolio. Local Compose deployment verified. Cloud and cluster delivery remain in progress.

Start with [local configuration](docs/local-development.md), then [run the stack](docs/docker.md). See the [API](docs/backend.md), [browser](docs/frontend.md), [security boundaries](docs/security.md), [learning guide](LEARNING_GUIDE.md) and [evidence](docs/validation-report.md).

```mermaid
flowchart LR
  Browser -->|localhost 8080| Nginx
  Nginx --> React[React bundle]
  Nginx -->|/api/v1| API[FastAPI]
  API -->|restricted login| DB[(PostgreSQL 17)]
  Alembic -->|owner| DB
```
