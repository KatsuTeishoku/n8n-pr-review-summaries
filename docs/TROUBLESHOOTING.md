# Troubleshooting & FAQ — n8n AI Pull Request Review Summaries (v1.0.0)

## Common Issues & Fixes

### 1. Webhook returns HTTP 401 ("invalid_signature" or "invalid_token")
- **Cause:** The `GITHUB_WEBHOOK_SECRET` or `GITLAB_WEBHOOK_TOKEN` in `.env` does not match what is synced in `pr_review.reviewer_config`, or the webhook sender signed a re-serialized JSON body instead of the exact raw bytes.
- **Fix:** Run `bash scripts/apply-config.sh` (Linux) or `pwsh scripts/windows/apply-config.ps1` (Windows 11) to re-sync `.env` into PostgreSQL. Confirm `PR - 01` has `rawBody: true` enabled on its Webhook node.

### 2. n8n throws "access to env vars denied"
- **Cause:** `N8N_BLOCK_ENV_ACCESS_IN_NODE=true` intentionally blocks `$env` inside n8n Code/Expression nodes.
- **Fix:** All Project 11 workflows read runtime settings from `pr_review.reviewer_config` in PostgreSQL (zero `$env` references). Never add `$env` to workflow nodes; update `.env` and run `apply-config.sh` / `apply-config.ps1`.

### 3. Port 3003, 8101, or 5681 is already in use
- **Fix:** Change `GRAFANA_HOST_PORT`, `MOCK_HOST_PORT`, or `STANDALONE_N8N_PORT` in `.env` and restart with `docker compose up -d`. All ports bind strictly to `127.0.0.1`.

### 4. Sub-workflow execution fails with "Workflow could not be found"
- **Cause:** Caller workflows (`PR - 01`, `PR - 02`, `PR - 05`) were published before leaf sub-workflows (`PR - 04`, `PR - 03`).
- **Fix:** Run `bash scripts/import-workflows.sh` or `pwsh scripts/windows/import-workflows.ps1`, which imports all 6 workflows first and publishes in strict dependency order (`04 -> 03 -> 05 -> 06 -> 01 -> 02`).

### 5. Connecting local Ollama on Windows 11 Docker Desktop
- **Fix:** Install Ollama for Windows, pull a coding model (e.g., `ollama pull qwen2.5-coder:7b`), set `AI_PROVIDER=ollama`, `AI_ENDPOINT_URL=http://host.docker.internal:11434/v1/chat/completions`, and `AI_MODEL=qwen2.5-coder:7b` in `.env`, then run `pwsh scripts/windows/apply-config.ps1`.

### 6. Receiving webhooks from GitHub.com / GitLab.com on a home PC
- **Fix:** Never open raw router ports. Expose the local webhook port (`https://localhost:8443` or `http://localhost:5681`) via **Cloudflare Tunnel** (`cloudflared`) or **Tailscale Funnel**, then configure the tunnel HTTPS URL as your GitHub/GitLab webhook endpoint.

## Frequently Asked Questions (FAQ)
- **Does this cost anything to run?** No. The default stack runs at **₱0 / $0 per month** using Docker, PostgreSQL 16, Grafana OSS, n8n Community Edition, and the local deterministic AI endpoint (or local Ollama).
- **Do secrets in a PR diff ever leak to an external LLM?** No. `PR - 03` strips AWS keys, GitHub PATs, private keys, JWTs, Bearer tokens, emails, and IPv4 addresses *before* calling the AI endpoint (verified live: **0 leaked secrets** across all benchmarks).
- **Can I run this without Project 1?** Yes. Start with `bash scripts/start.sh --standalone` (Linux) or `pwsh scripts/windows/start.ps1 -Standalone` (Windows 11) and set `N8N_CONTAINER=pr-review-n8n` and `N8N_WEBHOOK_BASE=http://localhost:5681` in `.env`.
