#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
bash scripts/generate-env.sh
source scripts/lib.sh

PROFILE_ARGS=()
if [ "${1:-}" = "--standalone" ]; then
  PROFILE_ARGS=(--profile standalone)
fi

$DK compose "${PROFILE_ARGS[@]}" up -d
echo "Waiting for pr-review-postgres, pr-review-mock-hub, pr-review-grafana..."
for c in pr-review-postgres pr-review-mock-hub pr-review-grafana; do
  for i in $(seq 1 30); do
    st=$($DK inspect "$c" --format '{{.State.Health.Status}}' 2>/dev/null || echo "starting")
    if [ "$st" = "healthy" ]; then
      echo "  $c: healthy"
      break
    fi
    sleep 2
  done
done

bash scripts/apply-schema.sh
bash scripts/import-workflows.sh
echo "Project 11 stack is UP."
echo "  PR Review Inbox: http://127.0.0.1:$MOCK_HOST_PORT/"
echo "  Grafana OSS:     http://127.0.0.1:$GRAFANA_HOST_PORT/"
