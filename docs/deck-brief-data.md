# Project 11 — Deck Brief & Verified Data Sheet

- **Project Name:** n8n AI Pull Request Review Summaries
- **Version:** `v1.0.0`
- **Author:** Jhaycee Anthony P. Acain (`jhayceeworkfiles@gmail.com`)
- **Date:** December 24, 2026 (Asia/Manila / PHT)
- **Repository Path:** `/workspace/n8n-pr-review-summaries`
- **Release Zip:** `/workspace/n8n-pr-review-summaries.zip`
- **Monthly Operating Cost:** **₱0 / $0 per month** (100% free, open-source, self-hosted)

## Verified Live Benchmark & Verification Numbers
- **Linux Live Verification (`scripts/verify.sh`):** **16/16 PASS**
- **Windows 11 PowerShell 7 Verification (`scripts/windows/verify.ps1` via `pwsh` 7.5.0):** **12/12 PASS**
- **PSScriptAnalyzer Static Analysis:** **0 findings**
- **Automated Security Checklist (`scripts/security-checklist.py`):** **12/12 PASS**
- **Auth & Cryptographic Signature Enforcement:** **6/6 PASS** (valid GitHub HMAC-SHA256 & GitLab token = 200; tampered/wrong/missing = 401)
- **Delivery-ID Replay Idempotency:** **5/5 PASS** (0 extra rows, 0 extra comments)
- **Commit-SHA Deduplication:** **3/3 PASS** (3 distinct deliveries for same PR+SHA → 1 review, 1 comment, 0 duplicates)
- **Risk-Flag Accuracy (8 labeled PRs: 4 safe + 4 risky):** **8/8 PASS** (TP=4, FP=0, TN=4, FN=0 → **100.0% precision, 100.0% recall**; **0 secrets leaked to LLM**)
- **Mixed Concurrent Load Benchmark (120 PR events: 60 GitHub + 60 GitLab, 4 workers):**
  - Capture Rate: **120/120 (100.0%)** in **5.12 s**
  - Throughput: **23.44 events/sec**
  - HTTP Latency: **p50 182.51 ms | p95 225.76 ms | p99 245.12 ms**
  - PostgreSQL Atomic Ingest Latency: **p50 0.32 ms | p95 0.43 ms**
  - Local AI Review Latency: **p50 6.0 ms | p95 11.0 ms** (**100.0% valid JSON**)
  - Reviews Saved: **120** | High/Critical PRs: **96** | Risk Flags: **168** | Secrets/PII Redacted: **48**
  - Comments Posted: **120** | Unique Comments: **120** | **Duplicate Comments: 0** | **Secrets Leaked to LLM: 0**
- **HTTP 503 Outage Recovery:** 4/4 PRs queued during 503 outage → automatically recovered by 15s watchdog (`PR - 05`) in **12.44 s** → **+4 comments, 0 duplicates**

## Live Container Memory Footprint (`docker stats`)
- `pr-review-postgres` (PostgreSQL 16 Alpine, internal only): **39.46 MiB** / 512 MiB limit
- `pr-review-mock-hub` (Python 3.12 Slim, read-only rootfs, `127.0.0.1:8101`): **16.96 MiB** / 128 MiB limit
- `pr-review-grafana` (Grafana OSS 13.0.2, `127.0.0.1:3003`): **148.9 MiB** / 384 MiB limit
- **Total Project 11 Stack Footprint:** **205.32 MiB** (shared Project 1 `n8n`: 425 MiB)

## Real Defects Caught & Fixed Live
1. **Duplicate-Replay Empty Response (`PR - 01` / `PR - 02`):** Replayed deliveries had `queued=false`, causing `PR - 03` to return 0 items and skip `Respond 200 OK`. Fixed by adding a `Newly Queued?` IF branch so duplicates return immediate JSON 200.
2. **Concurrent Batch-Claim Empty Sub-Workflow Output & Watchdog Stall (`PR - 03` / `PR - 04`):** Under 4 concurrent workers, Worker A's `claim_pending_prs(10)` claimed Worker B's PR, leaving Worker B's `PR - 03` FALSE branch with 0 items (dropping capture rate to 60% and blocking `PR - 05` from reaching `PR - 04` during 503 recovery). Fixed by adding explicit `Return NoOp` pass-through nodes on FALSE branches — lifting capture rate from **60.0% to 100.0% (120/120)** and restoring **12.44 s** 503 recovery.
3. **PowerShell Parse & Static Analysis Findings (`scripts/windows/`):** `PSScriptAnalyzer` flagged 6 issues including an unbraced `$c:` variable reference in `start.ps1`. Fixed all 6 to reach **0 findings**.
4. **PR Inbox Risk Badge Markdown Regex (`mock/mock_hub.py`):** Bold markdown `**Risk Level:** **CRITICAL**` caused the UI counter to read 0 high/critical comments. Fixed regex to `Risk Level:\**\s*\**(CRITICAL|HIGH|MEDIUM|LOW)` so all 96 high/critical comments display dark monochrome badges accurately.

## Honest Untested Limitations
- Physical Windows 11 Docker Desktop GUI (PowerShell 7 scripts verified live via `pwsh` 7.5.0 on Linux + `PSScriptAnalyzer` 0 findings).
- Live cloud GitHub.com PR Comments API & GitLab.com MR Notes API (`PR_MODE=real` is implemented; live tests ran against local `pr-review-mock-hub`).
- Live external LLM / local Ollama inference latency (live benchmarks used the deterministic OpenAI-compatible local AI endpoint on `pr-review-mock-hub`; real Ollama/cloud LLM latency will scale with model size and GPU/CPU hardware).
- Public internet webhook ingress (home/self-hosted deployments require Cloudflare Tunnel or Tailscale Funnel).

## Exact Visual Asset Paths for Slide Deck
- `/workspace/n8n-pr-review-summaries/docs/diagrams/n8n-pr-review-workflow.png` (2400×1350)
- `/workspace/n8n-pr-review-summaries/docs/diagrams/system-architecture.png` (2400×1350)
- `/workspace/n8n-pr-review-summaries/docs/diagrams/windows11-architecture.png` (2400×1350)
- `/workspace/n8n-pr-review-summaries/demo/01-pr-inbox-overview.png` (1280×720)
- `/workspace/n8n-pr-review-summaries/demo/02-high-risk-review-comment.png` (1280×720)
- `/workspace/n8n-pr-review-summaries/demo/03-workflow-diagram.png` (1280×720)
- `/workspace/n8n-pr-review-summaries/demo/04-grafana-dashboard.png` (1280×720)
- `/workspace/n8n-pr-review-summaries/demo/05-outage-503-recovery.png` (1280×720)
- `/workspace/n8n-pr-review-summaries/demo/demo.mp4` & `/workspace/n8n-pr-review-summaries/demo/demo.gif`
