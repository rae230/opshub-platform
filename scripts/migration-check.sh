#!/usr/bin/env bash
set -eo pipefail
cd backend
. .venv/bin/activate
. ../scripts/test-db.sh
alembic upgrade 0560b34ef33b
sql(){ docker exec -i "$test_id" psql -At -v ON_ERROR_STOP=1 -U runner -d opshub_test; }
sql <<'SQL'
INSERT INTO users(email,full_name,hashed_password,is_active)
VALUES ('legacy@example.org','Legacy','unusable',false);
SQL
alembic upgrade head
alembic check
test "$(echo "SELECT count(*) FROM users WHERE email='legacy@example.org' AND role='viewer' AND NOT is_active" | sql)" = 1
echo "Legacy account preserved without activation or elevation"
