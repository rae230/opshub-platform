# Source from backend in a dedicated shell
export POSTGRES_ALTERNATE_HOST="" POSTGRES_ALTERNATE_PORT=5432
export TEAM_ROUTER=false
export SHARE_TEAM="" SHARE_ROOT=""
export TEAM_ID="" TEAM_DIRECTORY="{}"
export ENTRA_ENABLED=false
# Never inherit provider identities or company restrictions in disposable tests.
export COMPANY_MODE=false DELIVERY_REPOSITORY=rae230/opshub-platform DELIVERY_READ_TOKEN="" DELIVERY_ACCESS=viewer
export ACTIONS_DISPATCH_TOKEN="" REVIEW_TOKEN="" REGISTRATION_DOMAIN="" REGISTRATION_OPEN=true COMPANY_NAME=OpsHub
unset RUNTIME_PASSWORD
export RUNTIME_PASSWORD=""
export POSTGRES_USER=runner POSTGRES_DB=opshub_test POSTGRES_HOST=127.0.0.1
export POSTGRES_PASSWORD=$(openssl rand -hex 32) JWT_SECRET=$(openssl rand -hex 48) COOKIE_SECURE=false
docker build -q -t opshub-postgres:hardened ../database >/dev/null || exit 1
test_id=$(docker run -d --rm --tmpfs /var/lib/postgresql/data:uid=70,gid=70,mode=0700 --cap-drop ALL --security-opt no-new-privileges:true -e POSTGRES_PASSWORD -e POSTGRES_USER -e POSTGRES_DB -p 127.0.0.1::5432 opshub-postgres:hardened) || exit 1
trap 'docker stop "$test_id" >/dev/null' EXIT
POSTGRES_PORT=$(docker port "$test_id" 5432/tcp | cut -d: -f2)
export POSTGRES_PORT
for attempt in {1..30}; do
 docker exec "$test_id" pg_isready -h 127.0.0.1 -U runner -d opshub_test >/dev/null && break
 sleep 1
done
