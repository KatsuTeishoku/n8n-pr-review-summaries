#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
NET="n8n-pr-review-summaries_net"
$DK network inspect "$NET" >/dev/null || { echo "Network $NET missing - start stack first"; exit 1; }

if ! $DK inspect "$N8N_CONTAINER" --format '{{json .NetworkSettings.Networks}}' | grep -q "\"$NET\""; then
  $DK network connect "$NET" "$N8N_CONTAINER"
  echo "Connected $N8N_CONTAINER to $NET"
else
  echo "$N8N_CONTAINER already on $NET"
fi

mkdir -p workflows/.generated && chmod 700 workflows/.generated
python3 - <<'PY'
import json, os
env = {}
for l in open(".env", encoding="utf-8"):
    l = l.strip()
    if l and not l.startswith("#") and "=" in l:
        k, v = l.split("=", 1)
        env[k] = v
creds = [
  {
    "id": "prrevpgcred00001",
    "name": "PR Review DB (Project 11)",
    "type": "postgres",
    "data": {
      "host": "pr-review-postgres",
      "port": 5432,
      "database": env.get("PR_DB", "prreview"),
      "user": env.get("PR_DB_USER", "pradmin"),
      "password": env["PR_DB_PASSWORD"],
      "ssl": "disable",
      "allowUnauthorizedCerts": False,
      "sshTunnel": False,
      "maxConnections": 20,
    },
  },
  {
    "id": "prrevsimcred0001",
    "name": "PR Review Simulator Key (Project 11)",
    "type": "httpHeaderAuth",
    "data": {"name": "X-Sim-Key", "value": env["SIM_API_KEY"]},
  },
]
p = "workflows/.generated/credentials.json"
with open(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
    json.dump(creds, f)
PY

$DK exec -u node "$N8N_CONTAINER" rm -rf /tmp/pr-review-import 2>/dev/null || true
$DK exec -u node "$N8N_CONTAINER" sh -c 'mkdir -p /tmp/pr-review-import && chmod 700 /tmp/pr-review-import'
put() { $DK exec -i -u node "$N8N_CONTAINER" sh -c "cat > /tmp/pr-review-import/$2" < "$1"; }
put workflows/.generated/credentials.json credentials.json
for f in workflows/[0-9]*.json; do put "$f" "$(basename "$f")"; done
$DK exec -u node "$N8N_CONTAINER" n8n import:credentials --input=/tmp/pr-review-import/credentials.json 2>&1 | grep -v -i -E 'password|value' | tail -2
rm -f workflows/.generated/credentials.json

# Pass 1: import all 6 workflows so sub-workflow IDs exist in DB
for f in workflows/[0-9]*.json; do
  b=$(basename "$f")
  $DK exec -u node "$N8N_CONTAINER" n8n import:workflow --input="/tmp/pr-review-import/$b" 2>&1 | tail -1
done

# Pass 2: publish leaf sub-workflows first (04 -> 03), then callers
PUBLISH_ORDER=(
  "workflows/04-outbox-comment-dispatcher.json"
  "workflows/03-diff-redactor-ai-review.json"
  "workflows/05-outage-recovery-watchdog.json"
  "workflows/06-daily-digest-and-simulator.json"
  "workflows/01-github-pr-webhook.json"
  "workflows/02-gitlab-mr-webhook.json"
)
for f in "${PUBLISH_ORDER[@]}"; do
  id=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['id'])" "$f")
  $DK exec -u node "$N8N_CONTAINER" n8n publish:workflow --id="$id" 2>&1 | tail -1
done

$DK exec -u node "$N8N_CONTAINER" sh -c 'rm -rf /tmp/pr-review-import'
bash scripts/apply-config.sh
echo "Restarting $N8N_CONTAINER so newly published webhooks register cleanly..."
$DK restart "$N8N_CONTAINER" >/dev/null
for i in $(seq 1 30); do
  st=$($DK inspect "$N8N_CONTAINER" --format '{{.State.Health.Status}}' 2>/dev/null || echo "starting")
  if [ "$st" = "healthy" ]; then
    echo "$N8N_CONTAINER is healthy."
    break
  fi
  sleep 2
done
echo "Workflows imported and published cleanly."
