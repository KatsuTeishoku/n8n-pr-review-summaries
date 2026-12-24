#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
$DK exec -i pr-review-postgres psql -v ON_ERROR_STOP=1 -U "$PR_DB_USER" -d "$PR_DB" < db/init/01-schema.sql >/dev/null
$DK exec -i pr-review-postgres psql -v ON_ERROR_STOP=1 -U "$PR_DB_USER" -d "$PR_DB" < db/init/03-n8n-helpers.sql >/dev/null
$DK exec -e POSTGRES_USER="$PR_DB_USER" -e POSTGRES_DB="$PR_DB" -e GRAFANA_DB_PASSWORD="$GRAFANA_DB_PASSWORD" pr-review-postgres bash /docker-entrypoint-initdb.d/02-grafana-role.sh >/dev/null
echo "Applied schema, helpers, and grafana_ro role."
