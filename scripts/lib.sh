#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

if [ -f .env ]; then
  set -a
  # shellcheck disable=SC1091
  source .env
  set +a
fi

if docker info >/dev/null 2>&1; then
  DK="docker"
else
  DK="sudo docker"
fi

PR_DB="${PR_DB:-prreview}"
PR_DB_USER="${PR_DB_USER:-pradmin}"
N8N_CONTAINER="${N8N_CONTAINER:-n8n}"
N8N_WEBHOOK_BASE="${N8N_WEBHOOK_BASE:-https://localhost:8443}"
GRAFANA_HOST_PORT="${GRAFANA_HOST_PORT:-3003}"
MOCK_HOST_PORT="${MOCK_HOST_PORT:-8101}"
