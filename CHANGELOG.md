# Changelog

All notable changes to **n8n AI Pull Request Review Summaries** are documented in this file.

## [1.0.0] - 2026-12-24
### Fixed (2026-12-23)
- PDF report: Windows folder path now print in full. `build-pdf.py` had dropped some backslashes and letters.
- Redrew the architecture diagrams so text stays inside its boxes and connector lines no longer cut through them. The deck and PDF report use the corrected versions.
- PR Review Inbox: the "Inject 503 Outage" button did nothing because the page script was never closed correctly.
- Re-recorded the demo, screenshots, and the matching deck and PDF images. The earlier ones showed Grafana panels failing to load.

### Verified on Windows 11 (2026-12-23)
- `verify.sh` passed 16/16 against the standalone stack (n8n 3.5.8, Docker Desktop, mock mode): `test-evidence/verify-windows-standalone-2026-12-23-0055.txt`.
- `verify.ps1` was not run on this PC because PowerShell 7 is not installed.

### Added
- Dual-mode Docker Compose stack: default attach mode to Project 1's self-hosted n8n (`https://localhost:8443`) and optional standalone n8n profile (`--profile standalone` on `127.0.0.1:5681`).
- PostgreSQL 16 schema (`pr_review`) with `pgcrypto` HMAC-SHA256 verification, delivery-ID idempotency, commit-SHA comment deduplication, `FOR UPDATE SKIP LOCKED` outbox leasing, and least-privilege `grafana_ro` role.
- `pr-review-mock-hub` (Python 3.12 Slim, read-only rootfs, `127.0.0.1:8101`): GitHub PR & GitLab MR diff/comment APIs, OpenAI-compatible local AI review endpoint (`/v1/chat/completions`), interactive monochrome PR Review Inbox UI, and HTTP 503 fault injection.
- Six modular n8n workflows (`PR - 01` through `PR - 06`) covering GitHub & GitLab webhook ingress, pre-LLM secret/PII redaction, deterministic + AI risk scanning, atomic outbox comment dispatching, 15-second outage recovery watchdog, and daily PR risk digest + demo simulator.
- Provisioned 12-panel light monochrome Grafana OSS dashboard (`127.0.0.1:3003`).
- Full Linux Bash and Windows 11 PowerShell 7 operational scripts with automated verification (`verify.sh`, `verify.ps1`, `PSScriptAnalyzer`).
- Live benchmark suite, security checklist, monochrome SVG/PNG architecture diagrams, Playwright portfolio demo (`demo.mp4`, `demo.gif`, screenshots), and formal PDF documentation.
