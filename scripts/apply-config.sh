#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"
python3 - <<'PY' | $DK exec -i pr-review-postgres psql -v ON_ERROR_STOP=1 -U "$PR_DB_USER" -d "$PR_DB" >/dev/null
env = {}
for l in open(".env", encoding="utf-8"):
    l = l.strip()
    if l and not l.startswith("#") and "=" in l:
        k, v = l.split("=", 1)
        env[k] = v

pairs = [
    ("mode", env.get("PR_MODE", "mock")),
    ("mock_hub_url", "http://pr-review-mock-hub:8101"),
    ("github_webhook_secret", env.get("GITHUB_WEBHOOK_SECRET", "")),
    ("gitlab_webhook_token", env.get("GITLAB_WEBHOOK_TOKEN", "")),
    ("ai_provider", env.get("AI_PROVIDER", "mock")),
    ("ai_endpoint_url", env.get("AI_ENDPOINT_URL", "http://pr-review-mock-hub:8101/v1/chat/completions")),
    ("ai_model", env.get("AI_MODEL", "local-pr-reviewer-v1")),
    ("ai_api_key", env.get("AI_API_KEY", "")),
    ("github_token", env.get("GITHUB_TOKEN", "")),
    ("gitlab_token", env.get("GITLAB_TOKEN", "")),
    ("gitlab_base_url", env.get("GITLAB_BASE_URL", "https://gitlab.com")),
    ("max_diff_chars", env.get("MAX_DIFF_CHARS", "24000")),
    ("outbox_max_tries", env.get("OUTBOX_MAX_TRIES", "40")),
]
print("BEGIN;")
for k, v in pairs:
    ks = k.replace("'", "''")
    vs = v.replace("'", "''")
    print(f"INSERT INTO pr_review.reviewer_config(key,value,updated_at) VALUES ('{ks}','{vs}',now()) ON CONFLICT (key) DO UPDATE SET value=EXCLUDED.value, updated_at=now();")
print("COMMIT;")
PY
echo "Synced runtime config into pr_review.reviewer_config."
