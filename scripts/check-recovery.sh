#!/usr/bin/env bash
set -eo pipefail
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
. ../scripts/recovery-test.sh
alembic upgrade head
pytest -q tests/recovery_integration.py
