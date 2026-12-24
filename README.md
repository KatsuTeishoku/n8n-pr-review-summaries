# n8n AI Pull Request Review Summaries (`v1.0.0`)

A **100% free, self-hosted (`₱0 / $0` per month)** n8n automation stack that ingests signed **GitHub Pull Request** and **GitLab Merge Request** webhooks, **redacts secrets & PII before any LLM call**, scans diffs for 6 high-impact risk categories, generates structured JSON AI review summaries, and posts deduplicated review comments with atomic outbox recovery and a 12-panel monochrome Grafana dashboard.

![Live Demo](demo/demo.gif)

## Key Verified Metrics (`v1.0.0`)
| Metric | Verified Live Result |
| :--- | :--- |
| **Mixed Load Capture (60 GitHub + 60 GitLab, 4 workers)** | **120/120 (100.0%)** at **23.44 events/sec** |
| **HTTP / Postgres / AI Latency (p50 / p95)** | **182.51 / 225.76 ms** · **0.32 / 0.43 ms** · **6.0 / 11.0 ms** |
| **AI Structured JSON Validity** | **100.0%** |
| **Risk-Flag Accuracy (8 labeled PRs)** | **8/8 PASS** (**100.0% precision, 100.0% recall**) |
| **Secrets Leaked to LLM** | **0** (48 secrets/PII redacted across 120-PR load test) |
| **Duplicate Comments Posted** | **0** (atomic `FOR UPDATE SKIP LOCKED` outbox leasing) |
| **HTTP 503 Outage Recovery** | **12.44 s** via 15s watchdog (**0 duplicates**) |
| **Security & Static Verification** | **12/12** security · **16/16** Linux · **12/12** `pwsh` · **0** `PSScriptAnalyzer` |
| **Stack Memory Footprint & Cost** | **205.32 MiB** (Postgres + Mock/AI Hub + Grafana) · **₱0 / $0 per month** |

## Quick Start

### Linux (Attach to Project 1 n8n or Standalone)
```bash
bash scripts/start.sh               # Default: attach to Project 1 n8n (https://localhost:8443)
bash scripts/start.sh --standalone  # Optional: start dedicated n8n on http://127.0.0.1:5681
bash scripts/verify.sh              # Run 16 live end-to-end checks
```

### Windows 11 + Docker Desktop (PowerShell 7)
```powershell
pwsh -NoProfile -File scripts/windows/start.ps1             # Attach mode
pwsh -NoProfile -File scripts/windows/start.ps1 -Standalone # Standalone mode
pwsh -NoProfile -File scripts/windows/verify.ps1            # 12 live checks
pwsh -NoProfile -File scripts/windows/open-dashboard.ps1    # Open Inbox (:8101) & Grafana (:3003)
```

## Six Modular n8n Workflows
1. **`PR - 01` GitHub PR Webhook** (`POST /webhook/pr-github`) — `pgcrypto` HMAC-SHA256 verification, delivery-ID & commit-SHA deduplication.
2. **`PR - 02` GitLab MR Webhook** (`POST /webhook/pr-gitlab`) — `X-Gitlab-Token` SHA-256 verification, delivery-ID & commit-SHA deduplication.
3. **`PR - 03` Diff Redactor, Risk Scanner & AI Review** — Pre-LLM secret/PII redaction, 6-category deterministic risk scanner, OpenAI-compatible AI review, JSON validation, Markdown formatting, and outbox enqueueing.
4. **`PR - 04` Outbox Comment Dispatcher** — Atomic `FOR UPDATE SKIP LOCKED` `'processing'` lease posting to GitHub/GitLab APIs or local `pr-review-mock-hub` with exponential backoff.
5. **`PR - 05` Outage Recovery Watchdog** — 15-second schedule trigger recovering queued/503-failed comments with 0 duplicates.
6. **`PR - 06` Daily PR Risk Digest** — Daily 08:00 PHT summary + `POST /webhook/pr-digest` (`X-Sim-Key` protected).

## Documentation & Artifacts
- Formal PDF Documentation: [`docs/n8n-PR-Review-Summaries-Documentation.pdf`](docs/n8n-PR-Review-Summaries-Documentation.pdf)
- Architecture & Workflow Diagrams: [`docs/diagrams/`](docs/diagrams/)
- Troubleshooting & FAQ: [`docs/TROUBLESHOOTING.md`](docs/TROUBLESHOOTING.md)
- Security Policy: [`SECURITY.md`](SECURITY.md) | Changelog: [`CHANGELOG.md`](CHANGELOG.md) | License: [`LICENSE`](LICENSE) (MIT)
