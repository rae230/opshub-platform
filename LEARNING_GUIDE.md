# Rebuilding OpsHub
## 0 · Restore the baseline
Start with Git branches, shell PATH and Docker mount basics. Inspect 688ba7c and compare the environment commit using git log --oneline -- backend/docker-compose.yml. Rebuild in a separate checkout following docs/local-development.md with an isolated Docker context to avoid container name collisions.

The failed database test used SELECT 1. Inspect docker compose ps -a before changing credentials. A stopped service explained the refusal. Compare docker compose port db 5432 with the loopback mapping in backend/docker-compose.yml. Exercise stopping and starting a disposable instance and check /health versus /health/database. Why can liveness pass while readiness fails? The process can answer HTTP while a dependency is unavailable.

Run type -a node npm before and after sourcing scripts/node.sh. Both first matches should share the Linux prefix. Why avoid system upgrades? Project activation fixes mixed executable resolution without disturbing other applications. See docs/architecture-decisions/001-local.md.
