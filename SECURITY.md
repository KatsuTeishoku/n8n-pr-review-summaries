# Security Policy & Secrets Checklist

## Threat Model & Controls
1. **Loopback-Only Exposure:** All published container ports bind exclusively to `127.0.0.1` (`3003` Grafana, `8101` Mock PR + AI Hub, optional `5681` standalone n8n). PostgreSQL is never exposed to the host network.
2. **Cryptographic Webhook Verification:**
   - GitHub Pull Request webhooks are verified inside PostgreSQL using `pgcrypto` HMAC-SHA256 (`X-Hub-Signature-256`) over the exact raw request bytes.
   - GitLab Merge Request webhooks are verified using `X-Gitlab-Token` hashed with SHA-256 before comparison.
   - Invalid, tampered, or missing signatures return HTTP `401` before any database state or AI call is triggered.
3. **Pre-LLM Secret & PII Redaction:** Before any diff leaves the workflow toward an AI endpoint (local mock, Ollama, or OpenAI-compatible), `PR - 03` strips AWS keys, GitHub PATs, private key blocks, JWTs, Bearer tokens, generic secret assignments, emails, and IPv4 addresses, replacing them with `[REDACTED_<TYPE>]` tokens and recording `redacted_count`.
4. **No `$env` in n8n Workflows:** n8n runs with `N8N_BLOCK_ENV_ACCESS_IN_NODE=true`. Runtime configuration and tokens are synced from `.env` into `pr_review.reviewer_config` via `apply-config.sh` / `apply-config.ps1`.
5. **Least-Privilege Database Roles:** Grafana connects exclusively as `grafana_ro`, which has `SELECT` privileges only on five read-only views (`v_pull_requests`, `v_reviews`, `v_risk_flags`, `v_outbox_summary`, `v_kpis`) and zero access to `pr_review.reviewer_config` or base tables.
6. **Container Hardening:** All containers run with `no-new-privileges:true` and explicit memory limits. `pr-review-mock-hub` runs with `read_only: true` root filesystem and `/tmp` tmpfs.
7. **Secrets Hygiene:** `.env` is gitignored and generated with `0600` permissions and CSPRNG secrets (`scripts/generate-env.sh` / `scripts/windows/setup.ps1`). Release archives are scanned by `scripts/scan-secrets.py` (0 hits required).
