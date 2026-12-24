#!/usr/bin/env python3
"""Build formal 10+ page monochrome PDF documentation for Project 11 via WeasyPrint."""
import os
import weasyprint

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_PDF = os.path.join(ROOT, "docs", "n8n-PR-Review-Summaries-Documentation.pdf")

def img_uri(rel_path):
    return "file://" + os.path.join(ROOT, rel_path)

HTML = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>n8n AI Pull Request Review Summaries (v1.0.0) — Technical Documentation</title>
<style>
  @page {{
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
    @bottom-left {{ content: "n8n AI Pull Request Review Summaries (v1.0.0)"; font-family: "DejaVu Sans", Arial, sans-serif; font-size: 8.5pt; color: #555555; }}
    @bottom-right {{ content: "Page " counter(page) " of " counter(pages); font-family: "DejaVu Sans", Arial, sans-serif; font-size: 8.5pt; color: #555555; }}
  }}
  @page :first {{
    @bottom-left {{ content: none; }}
    @bottom-right {{ content: none; }}
  }}
  body {{ font-family: "DejaVu Sans", Arial, sans-serif; font-size: 9.5pt; line-height: 1.48; color: #111111; margin: 0; }}
  .cover {{ page-break-after: always; padding-top: 22mm; }}
  .cover-bar {{ height: 6px; background: #111111; margin-bottom: 18mm; }}
  .cover-kicker {{ font-size: 10pt; font-weight: 700; letter-spacing: 1.6px; text-transform: uppercase; color: #444444; }}
  .cover h1 {{ font-size: 28pt; line-height: 1.15; margin: 10px 0 14px 0; letter-spacing: -0.5px; }}
  .cover .subtitle {{ font-size: 12pt; color: #333333; margin-bottom: 18mm; }}
  .meta-box {{ border: 1.5px solid #111111; padding: 14px 18px; background: #fafafa; margin-bottom: 14mm; }}
  .meta-grid {{ width: 100%; border-collapse: collapse; }}
  .meta-grid td {{ padding: 4px 8px; font-size: 9.5pt; border-bottom: 1px solid #e0e0e0; }}
  .meta-grid tr:last-child td {{ border-bottom: none; }}
  .kpi-strip {{ width: 100%; border-collapse: collapse; margin-top: 8mm; }}
  .kpi-strip td {{ width: 25%; border: 1.5px solid #111111; padding: 10px; text-align: center; background: #ffffff; }}
  .kpi-val {{ font-size: 16pt; font-weight: 700; color: #111111; }}
  .kpi-lbl {{ font-size: 7.5pt; text-transform: uppercase; letter-spacing: 0.5px; color: #555555; margin-top: 3px; }}
  h2 {{ font-size: 14.5pt; border-bottom: 2px solid #111111; padding-bottom: 4px; margin: 16px 0 10px 0; page-break-after: avoid; }}
  h3 {{ font-size: 11pt; margin: 12px 0 6px 0; page-break-after: avoid; }}
  p {{ margin: 0 0 8px 0; text-align: justify; }}
  ul, ol {{ margin: 4px 0 10px 18px; padding: 0; }}
  li {{ margin-bottom: 4px; }}
  table.data {{ width: 100%; border-collapse: collapse; margin: 8px 0 12px 0; font-size: 8.6pt; }}
  table.data th {{ background: #111111; color: #ffffff; text-align: left; padding: 6px 8px; font-weight: 700; border: 1px solid #111111; }}
  table.data td {{ padding: 5px 8px; border: 1px solid #cccccc; vertical-align: top; }}
  table.data tr:nth-child(even) td {{ background: #f7f7f7; }}
  pre {{ background: #f4f4f4; border: 1px solid #cccccc; padding: 8px 10px; font-family: "DejaVu Sans Mono", monospace; font-size: 8pt; line-height: 1.38; white-space: pre-wrap; margin: 6px 0 10px 0; }}
  code {{ font-family: "DejaVu Sans Mono", monospace; font-size: 8.5pt; background: #f0f0f0; padding: 1px 3px; }}
  .fig {{ margin: 10px 0 14px 0; text-align: center; page-break-inside: avoid; }}
  .fig img {{ width: 100%; border: 1px solid #222222; }}
  .fig-cap {{ font-size: 8.2pt; color: #444444; margin-top: 4px; font-style: italic; }}
  .callout {{ border-left: 4px solid #111111; background: #f6f6f6; padding: 9px 12px; margin: 10px 0; font-size: 9pt; }}
  .pb {{ page-break-before: always; }}
</style>
</head>
<body>

<!-- PAGE 1: COVER -->
<div class="cover">
  <div class="cover-bar"></div>
  <div class="cover-kicker">Portfolio Project 11 · Formal Engineering Documentation</div>
  <h1>n8n AI Pull Request Review Summaries</h1>
  <div class="subtitle">Self-Hosted, Zero-Cost Automated Diff Summarization, Pre-LLM Secret Redaction, Risky-Change Flagging, and Atomic PR Comment Dispatch for GitHub &amp; GitLab</div>

  <div class="meta-box">
    <table class="meta-grid">
      <tr><td><strong>Author</strong></td><td>Jhaycee Anthony P. Acain (AI Automation Engineer &amp; Full-Stack Developer)</td></tr>
      <tr><td><strong>Version &amp; Release Date</strong></td><td>v1.0.0 — December 24, 2026 (Asia/Manila / PHT)</td></tr>
      <tr><td><strong>Stack</strong></td><td>n8n, PostgreSQL 16 (pgcrypto), Python 3.12 Slim, Grafana OSS 13.0.2, Docker Compose</td></tr>
      <tr><td><strong>Deployment Modes</strong></td><td>Attach to Project 1 n8n (:8443) OR Standalone Profile (:5681) — Linux &amp; Windows 11</td></tr>
      <tr><td><strong>Monthly Cost</strong></td><td>₱0 / $0 per month (100% open-source, self-hosted; optional local Ollama or OpenAI-compatible LLM)</td></tr>
    </table>
  </div>

  <table class="kpi-strip">
    <tr>
      <td><div class="kpi-val">120 / 120</div><div class="kpi-lbl">100.0% Load Capture (23.44 eps)</div></td>
      <td><div class="kpi-val">100% / 100%</div><div class="kpi-lbl">Risk Precision &amp; Recall (8/8)</div></td>
      <td><div class="kpi-val">0 Leaks</div><div class="kpi-lbl">48 Secrets Redacted Pre-LLM</div></td>
      <td><div class="kpi-val">205.3 MiB</div><div class="kpi-lbl">Stack RAM · ₱0/Month</div></td>
    </tr>
  </table>
</div>

<!-- PAGE 2: EXECUTIVE SUMMARY & PREREQUISITES -->
<h2>1. Executive Summary &amp; Problem Statement</h2>
<p>Code review bottlenecks are a primary source of delivery delay and production regressions. Senior engineers spend hours skimming repetitive pull request (PR) diffs while high-risk changes—hardcoded credentials, disabled authentication checks, destructive SQL migrations, or privileged Dockerfiles—slip past fatigued reviewers. Commercial AI PR review bots charge $15–$40 per developer seat per month and transmit raw proprietary source code (and accidentally committed secrets) to third-party SaaS clouds.</p>
<p><strong>n8n AI Pull Request Review Summaries (v1.0.0)</strong> solves this with a 100% self-hosted, zero-cost (₱0/month) architecture built on six modular n8n workflows, PostgreSQL 16, a local OpenAI-compatible AI &amp; PR inbox service (<code>pr-review-mock-hub</code>), and a 12-panel light monochrome Grafana OSS dashboard. Every webhook is cryptographically verified inside PostgreSQL using <code>pgcrypto</code>, deduplicated by delivery ID and commit SHA, scrubbed of secrets and PII <em>before</em> any LLM call, scanned across six deterministic risk categories plus structured JSON AI review, and posted back to GitHub or GitLab via an atomic <code>FOR UPDATE SKIP LOCKED</code> outbox with automatic HTTP 503 outage recovery.</p>

<h2>2. Prerequisites &amp; Required Dependencies</h2>
<p>Before deploying or replicating Project 11 on Windows 11 or Linux, ensure the following dependencies and tools are installed:</p>
<table class="data">
  <thead><tr><th>Category</th><th>Requirement</th><th>Minimum Version / Notes</th></tr></thead>
  <tbody>
    <tr><td>Operating System</td><td>Windows 11 (64-bit) with WSL2 enabled, or Linux (Debian/Ubuntu)</td><td>Tested live on Debian 13 + PowerShell 7.5.0</td></tr>
    <tr><td>Container Runtime</td><td>Docker Desktop (Windows 11) or Docker Engine + Compose v2 (Linux)</td><td>Docker 26.x+, Compose v2.20+</td></tr>
    <tr><td>Scripting Shell</td><td>PowerShell 7 (<code>pwsh</code>) on Windows 11; Bash + Python 3.10+ on Linux</td><td><code>pwsh 7.5.0</code> verified with 0 <code>PSScriptAnalyzer</code> findings</td></tr>
    <tr><td>Source Control</td><td>Git CLI</td><td>For cloning repository and tracking configuration</td></tr>
    <tr><td>n8n Server</td><td>Project 1 self-hosted n8n (Attach Mode) OR built-in Standalone profile</td><td><code>n8nio/n8n:latest</code> (no Project 1 required in Standalone mode)</td></tr>
    <tr><td>Docker Images (auto-pulled)</td><td><code>postgres:16-alpine</code>, <code>python:3.12-slim</code>, <code>grafana/grafana-oss:13.0.2</code></td><td>~600 MB disk total; 205.32 MiB live RAM</td></tr>
    <tr><td>Optional Local LLM</td><td>Ollama for Windows/Linux (e.g., <code>qwen2.5-coder:7b</code> or <code>llama3.2</code>)</td><td>Only needed when switching <code>AI_PROVIDER=ollama</code></td></tr>
    <tr><td>Optional Public Ingress</td><td>Cloudflare Tunnel (<code>cloudflared</code>) or Tailscale Funnel</td><td>Required only for live GitHub.com/GitLab.com webhooks to a home PC</td></tr>
  </tbody>
</table>

<!-- PAGE 3: SYSTEM ARCHITECTURE -->
<div class="pb"></div>
<h2>3. System Architecture &amp; Port Hygiene</h2>
<p>All services run inside an isolated Docker bridge network (<code>n8n-pr-review-summaries_net</code>). Every host-published port binds strictly to <code>127.0.0.1</code> and avoids all ports used by earlier portfolio stacks (Projects 6, 9, and 10). PostgreSQL is never exposed to the host network.</p>
<div class="fig">
  <img src="{img_uri('docs/diagrams/system-architecture.png')}" alt="System Architecture Diagram"/>
  <div class="fig-cap">Figure 1: System architecture showing dual-mode n8n integration, loopback-only bindings, least-privilege Grafana role, and optional Ollama / real GitHub &amp; GitLab APIs.</div>
</div>
<table class="data">
  <thead><tr><th>Service / Container</th><th>Image</th><th>Host Port (127.0.0.1)</th><th>Memory Limit / Live</th><th>Purpose</th></tr></thead>
  <tbody>
    <tr><td><code>pr-review-postgres</code></td><td><code>postgres:16-alpine</code></td><td>Internal only (5432)</td><td>512 MiB / 39.46 MiB</td><td><code>pr_review</code> schema, <code>pgcrypto</code> HMAC, atomic outbox, 5 Grafana views</td></tr>
    <tr><td><code>pr-review-mock-hub</code></td><td><code>python:3.12-slim</code> (RO rootfs)</td><td><code>127.0.0.1:8101</code></td><td>128 MiB / 16.96 MiB</td><td>GitHub/GitLab diff &amp; comment stand-in, local OpenAI-compat AI, Inbox UI, 503 toggle</td></tr>
    <tr><td><code>pr-review-grafana</code></td><td><code>grafana/grafana-oss:13.0.2</code></td><td><code>127.0.0.1:3003</code></td><td>384 MiB / 148.9 MiB</td><td>12-panel light monochrome observability dashboard (via <code>grafana_ro</code>)</td></tr>
    <tr><td><code>pr-review-n8n</code> (optional)</td><td><code>n8nio/n8n:latest</code></td><td><code>127.0.0.1:5681</code></td><td>768 MiB / profile only</td><td>Optional standalone n8n when not attaching to Project 1's <code>n8n</code> (:8443)</td></tr>
  </tbody>
</table>

<!-- PAGE 4: 6-WORKFLOW PIPELINE DIAGRAM -->
<div class="pb"></div>
<h2>4. n8n Six-Workflow Pipeline Design</h2>
<p>Rather than a brittle monolithic workflow, Project 11 decomposes PR review automation into six modular workflows imported in two passes and published in strict dependency order (<code>PR - 04 → PR - 03 → PR - 05 → PR - 06 → PR - 01 → PR - 02</code>).</p>
<div class="fig">
  <img src="{img_uri('docs/diagrams/n8n-pr-review-workflow.png')}" alt="n8n 6-Workflow Diagram"/>
  <div class="fig-cap">Figure 2: End-to-end six-workflow n8n pipeline from signed GitHub/GitLab webhook ingress through pre-LLM secret redaction, risk scanning, AI summarization, and atomic outbox commenting.</div>
</div>
<table class="data">
  <thead><tr><th>Workflow</th><th>Trigger / Endpoint</th><th>Core Responsibility</th></tr></thead>
  <tbody>
    <tr><td><strong>PR - 01</strong> GitHub PR Webhook</td><td><code>POST /webhook/pr-github</code></td><td>Captures raw bytes, verifies <code>X-Hub-Signature-256</code> via <code>pgcrypto</code>, deduplicates by <code>X-GitHub-Delivery</code> and <code>commit_sha</code>, calls <code>PR - 03</code> if newly queued, returns 200 or 401.</td></tr>
    <tr><td><strong>PR - 02</strong> GitLab MR Webhook</td><td><code>POST /webhook/pr-gitlab</code></td><td>Verifies <code>X-Gitlab-Token</code> via SHA-256 digest in Postgres, deduplicates by <code>X-Gitlab-Event-UUID</code> and <code>commit_sha</code>, calls <code>PR - 03</code> if newly queued, returns 200 or 401.</td></tr>
    <tr><td><strong>PR - 03</strong> Diff Redactor &amp; AI Review</td><td>Sub-workflow + <code>/webhook/pr-review-run</code></td><td>Claims pending PRs (<code>FOR UPDATE SKIP LOCKED</code>), fetches diff, redacts 9 secret/PII patterns, runs 6 deterministic risk rules, calls AI endpoint with redacted diff only, validates JSON, saves review &amp; enqueues outbox.</td></tr>
    <tr><td><strong>PR - 04</strong> Outbox Comment Dispatcher</td><td>Sub-workflow + <code>/webhook/pr-dispatch</code></td><td>Claims up to 25 pending/retryable outbox rows with a 60s <code>'processing'</code> lease, posts Markdown PR comments, and records delivery or exponential backoff on 5xx errors.</td></tr>
    <tr><td><strong>PR - 05</strong> Outage Recovery Watchdog</td><td>Schedule: Every 15 seconds</td><td>Polls for pending PRs or retryable outbox comments, reclaims stale leases, and invokes <code>PR - 03</code> and <code>PR - 04</code> so downstream outages recover automatically with 0 duplicates.</td></tr>
    <tr><td><strong>PR - 06</strong> Daily PR Risk Digest</td><td>Daily 08:00 PHT + <code>/webhook/pr-digest</code></td><td>Computes 24-hour PR review volume, High/Critical counts, risk flag totals, and secret redaction metrics into <code>pr_review.daily_digests</code>.</td></tr>
  </tbody>
</table>

<!-- PAGE 5: CORE ENGINEERING -->
<div class="pb"></div>
<h2>5. Core Engineering: Redaction, Risk Engine &amp; Atomic Outbox</h2>
<h3>5.1 Pre-LLM Secret &amp; PII Redaction (Zero-Leak Guarantee)</h3>
<p>Before any unified diff is transmitted to the configured AI endpoint (local mock, Ollama, or OpenAI-compatible API), <code>PR - 03</code> runs nine deterministic regex redaction passes replacing sensitive values with typed placeholders (<code>[REDACTED_AWS_KEY]</code>, <code>[REDACTED_GITHUB_TOKEN]</code>, <code>[REDACTED_PRIVATE_KEY]</code>, <code>[REDACTED_API_KEY]</code>, <code>[REDACTED_JWT]</code>, <code>[REDACTED_TOKEN]</code>, <code>[REDACTED_EMAIL]</code>, and <code>[REDACTED_IP]</code>, while preserving <code>0.0.0.0</code> and <code>127.0.0.1</code> so wildcard-bind risk rules remain active). Each redaction increments <code>redacted_count</code> in PostgreSQL. In addition, <code>pr-review-mock-hub</code> independently scans every incoming <code>/v1/chat/completions</code> prompt for unredacted secret signatures and exposes <code>leaked_secrets_seen</code>—empirically proving <strong>0 leaks</strong> across all live runs.</p>

<h3>5.2 Hybrid Deterministic + AI Risky-Change Detection</h3>
<p>Relying purely on an LLM for security flags introduces nondeterminism. Project 11 therefore combines a deterministic 6-category diff scanner with structured JSON AI review, merging both flag sets (deduplicated by <code>category + file</code>) and scoring risk from <code>0</code> to <code>100</code>:</p>
<table class="data">
  <thead><tr><th>Risk Category</th><th>Severity</th><th>Weight</th><th>Concrete Trigger Patterns</th></tr></thead>
  <tbody>
    <tr><td><code>hardcoded_secret</code></td><td>CRITICAL</td><td>+45</td><td>Any <code>[REDACTED_*]</code> token or added <code>api_key=</code>, <code>secret_key=</code>, <code>password=</code>, <code>private_key</code> assignment</td></tr>
    <tr><td><code>auth_permission_change</code></td><td>HIGH</td><td>+30</td><td><code>verify=False</code>, <code>skip_auth</code>, <code>bypass_auth</code>, <code>allow_all</code>, <code>jwt.decode(</code>, <code>role='admin'</code>, <code>disable_csrf</code>, RBAC edits</td></tr>
    <tr><td><code>destructive_sql</code></td><td>HIGH</td><td>+30</td><td><code>DROP TABLE</code>, <code>TRUNCATE TABLE</code>, <code>DELETE FROM</code>, <code>ALTER TABLE</code>, raw f-string SQL <code>execute(f"...")</code></td></tr>
    <tr><td><code>privileged_infra_ci</code></td><td>HIGH</td><td>+30</td><td><code>privileged: true</code>, <code>USER root</code>, <code>chmod 777</code>, <code>0.0.0.0</code>, <code>cap_add: [SYS_ADMIN]</code>, <code>curl | bash</code></td></tr>
    <tr><td><code>sensitive_file_touch</code></td><td>MEDIUM</td><td>+15</td><td>Modifications to <code>.env</code>, <code>Dockerfile</code>, <code>docker-compose</code>, <code>.github/workflows</code>, <code>auth/</code>, <code>security/</code>, <code>migrations/</code></td></tr>
    <tr><td><code>large_untested_diff</code></td><td>MEDIUM</td><td>+15</td><td>80+ added lines in a PR with zero accompanying test file changes</td></tr>
  </tbody>
</table>

<h3>5.3 Atomic Concurrency &amp; Zero-Duplicate Outbox Pattern</h3>
<p>Under concurrent webhook bursts, naive polling workers post duplicate PR comments. Project 11 enforces structural deduplication at three layers: (1) <code>webhook_deliveries(delivery_id)</code> primary key stops exact webhook retries; (2) <code>UNIQUE(provider, repo, pr_number, commit_sha)</code> on both <code>pull_requests</code> and <code>comment_outbox</code> stops redundant deliveries for the same commit; and (3) <code>claim_outbox(25)</code> uses <code>FOR UPDATE SKIP LOCKED</code> with a 60-second <code>'processing'</code> lease so parallel workers never claim the same row.</p>

<!-- PAGE 6: WINDOWS 11 REPLICATION GUIDE -->
<div class="pb"></div>
<h2>6. Step-by-Step Windows 11 + Docker Desktop Replication Guide</h2>
<p>Project 11 is engineered to replicate cleanly on Windows 11 + Docker Desktop (WSL2 backend) using PowerShell 7 (<code>pwsh</code>), with zero Linux-only dependencies.</p>
<div class="fig">
  <img src="{img_uri('docs/diagrams/windows11-architecture.png')}" alt="Windows 11 Replication Architecture"/>
  <div class="fig-cap">Figure 3: Dual-mode Windows 11 + Docker Desktop deployment (Mode A attaches to Project 1 n8n; Mode B launches a standalone n8n container on port 5681).</div>
</div>
<h3>Step-by-Step Instructions (Windows 11)</h3>
<ol>
  <li><strong>Install Prerequisites:</strong> Install Docker Desktop for Windows (enable WSL2 integration), PowerShell 7 (<code>winget install Microsoft.PowerShell</code>), and Git for Windows.</li>
  <li><strong>Clone or Unzip Repository:</strong> Extract <code>n8n-pr-review-summaries.zip</code> (or <code>git clone</code>) to a local folder such as <code>C:\Projects\\n8n-pr-review-summaries</code> and open PowerShell 7 inside that directory.</li>
  <li><strong>Start the Stack:</strong>
    <ul>
      <li><em>Mode A (Attach to Project 1's n8n on https://localhost:8443):</em> Run <code>pwsh -NoProfile -File scripts/windows/start.ps1</code>. This generates <code>.env</code> with CSPRNG secrets, starts Postgres + Mock/AI Hub + Grafana, connects <code>n8n</code> to <code>n8n-pr-review-summaries_net</code>, imports and publishes all 6 workflows, syncs <code>reviewer_config</code>, and restarts <code>n8n</code>.</li>
      <li><em>Mode B (Standalone without Project 1):</em> Edit <code>.env</code> (after running <code>setup.ps1</code>) to set <code>N8N_CONTAINER=pr-review-n8n</code> and <code>N8N_WEBHOOK_BASE=http://localhost:5681</code>, then run <code>pwsh -NoProfile -File scripts/windows/start.ps1 -Standalone</code>.</li>
    </ul>
  </li>
  <li><strong>Run Live Verification:</strong> Execute <code>pwsh -NoProfile -File scripts/windows/verify.ps1</code> and confirm <code>12 passed, 0 failed</code>.</li>
  <li><strong>Open Dashboards:</strong> Run <code>pwsh -NoProfile -File scripts/windows/open-dashboard.ps1</code> to launch the PR Review Inbox (<code>http://127.0.0.1:8101/</code>) and Grafana OSS (<code>http://127.0.0.1:3003/</code>).</li>
  <li><strong>Optional — Switch to Local Ollama or Real GitHub/GitLab APIs:</strong> Update <code>AI_PROVIDER=ollama</code> / <code>AI_ENDPOINT_URL=http://host.docker.internal:11434/v1/chat/completions</code> or <code>PR_MODE=real</code> + API tokens in <code>.env</code>, then run <code>pwsh -NoProfile -File scripts/windows/apply-config.ps1</code>.</li>
</ol>

<!-- PAGE 7: LIVE VERIFICATION & QUANTIFIED BENCHMARKS -->
<div class="pb"></div>
<h2>7. Live Verification &amp; Quantified Benchmark Results</h2>
<p>All metrics below were measured live on December 21, 2026 against the running Docker stack and saved in <code>test-evidence/benchmark-results.json</code>.</p>
<table class="data">
  <thead><tr><th>Test Suite / Benchmark</th><th>Target / Workload</th><th>Measured Live Result</th><th>Status</th></tr></thead>
  <tbody>
    <tr><td>Linux End-to-End Verification (<code>verify.sh</code>)</td><td>16 live stack, DB, auth &amp; webhook checks</td><td><strong>16 / 16 passed</strong> (0 failed)</td><td>PASS</td></tr>
    <tr><td>Windows PowerShell 7 Verification (<code>verify.ps1</code>)</td><td>12 live checks via <code>pwsh 7.5.0</code></td><td><strong>12 / 12 passed</strong> (0 failed)</td><td>PASS</td></tr>
    <tr><td>PowerShell Static Analysis (<code>PSScriptAnalyzer</code>)</td><td>All 8 scripts in <code>scripts/windows/</code></td><td><strong>0 findings</strong></td><td>PASS</td></tr>
    <tr><td>Auth &amp; Signature Enforcement</td><td>Valid vs tampered/wrong/missing (GH + GL)</td><td><strong>6 / 6 passed</strong> (valid=200; invalid=401)</td><td>PASS</td></tr>
    <tr><td>Delivery-ID Replay Idempotency</td><td>5 replays of identical <code>X-GitHub-Delivery</code></td><td><strong>5 / 5 passed</strong> (0 extra rows/comments)</td><td>PASS</td></tr>
    <tr><td>Commit-SHA Deduplication</td><td>3 distinct deliveries for same PR + SHA</td><td><strong>1 review / 1 comment</strong> (0 duplicates)</td><td>PASS</td></tr>
    <tr><td>Risk-Flag Accuracy &amp; Secret Redaction</td><td>8 labeled PRs (4 safe + 4 risky)</td><td><strong>8 / 8 passed</strong> (100% precision, 100% recall, 0 leaks)</td><td>PASS</td></tr>
    <tr><td>Mixed Concurrent Load (4 workers)</td><td>60 GitHub PRs + 60 GitLab MRs = 120 PRs</td><td><strong>120 / 120 (100.0%)</strong> in <strong>5.12 s</strong> (<strong>23.44 eps</strong>)</td><td>PASS</td></tr>
    <tr><td>HTTP / Postgres / AI Latency (p50 / p95)</td><td>Measured across 120 concurrent PRs</td><td>HTTP <strong>182.51 / 225.76 ms</strong> · DB <strong>0.32 / 0.43 ms</strong> · AI <strong>6.0 / 11.0 ms</strong></td><td>PASS</td></tr>
    <tr><td>AI Structured JSON Validity &amp; Comment Integrity</td><td>120 AI reviews &amp; 120 posted comments</td><td><strong>100.0% valid JSON</strong> · <strong>0 duplicate comments</strong> · <strong>0 leaked secrets</strong></td><td>PASS</td></tr>
    <tr><td>HTTP 503 Outage Recovery</td><td>4 PRs during injected 503 → 15s watchdog</td><td><strong>Recovered in 12.44 s</strong> (+4 comments, <strong>0 duplicates</strong>)</td><td>PASS</td></tr>
    <tr><td>Automated Security Checklist</td><td>12 container, port, role &amp; secret checks</td><td><strong>12 / 12 passed</strong></td><td>PASS</td></tr>
  </tbody>
</table>

<h3>Real Engineering Defects Caught &amp; Fixed During Live Verification</h3>
<ol>
  <li><strong>Duplicate-Replay Empty Webhook Body (<code>PR - 01</code>/<code>PR - 02</code>):</strong> Replayed deliveries set <code>queued=false</code>, causing <code>PR - 03</code> to emit 0 items and bypass <code>Respond 200 OK</code>. Fixed with an explicit <code>Newly Queued?</code> IF branch.</li>
  <li><strong>Concurrent Batch-Claim Empty Output &amp; Watchdog Stall (<code>PR - 03</code>/<code>PR - 04</code>):</strong> Under 4 concurrent workers, Worker A's <code>claim_pending_prs(10)</code> claimed Worker B's PR, causing Worker B's <code>PR - 03</code> FALSE branch to emit 0 items (initial capture rate was 60.0% and 503 recovery stalled before reaching <code>PR - 04</code>). Adding <code>Return NoOp</code> pass-through nodes lifted capture to <strong>100.0% (120/120)</strong> and restored <strong>12.44 s</strong> 503 recovery.</li>
  <li><strong>PowerShell Variable Parse Error &amp; Lint (<code>scripts/windows/</code>):</strong> <code>PSScriptAnalyzer</code> caught 6 issues including unbraced <code>$c:</code> in <code>start.ps1</code>; all 6 were fixed to reach <strong>0 findings</strong>.</li>
  <li><strong>Inbox UI Bold-Markdown Risk Badge Regex (<code>mock_hub.py</code>):</strong> Markdown <code>**Risk Level:** **CRITICAL**</code> missed the initial regex, showing 0 high/critical badges. Fixed to accurately display all 96 high/critical reviews.</li>
</ol>

<!-- PAGE 8: LIVE DEMO & OBSERVABILITY -->
<div class="pb"></div>
<h2>8. Live Portfolio Demo &amp; Observability Gallery</h2>
<p>The Playwright demo (<code>demo/demo.mp4</code> and <code>demo/demo.gif</code>) captures the live PR Review Inbox, high-risk redacted review comments, the 6-workflow architecture diagram, the 12-panel monochrome Grafana dashboard, and live HTTP 503 fault injection &amp; recovery.</p>
<div class="fig">
  <img src="{img_uri('demo/01-pr-inbox-overview.png')}" alt="Live PR Review Inbox"/>
  <div class="fig-cap">Figure 4: Live Monochrome PR Review Inbox (http://127.0.0.1:8101/) displaying KPI counters (124 posted comments, 124 unique PR commits, 0 secret leaks to LLM) and formatted AI review comments.</div>
</div>
<div class="fig">
  <img src="{img_uri('demo/04-grafana-dashboard.png')}" alt="12-Panel Monochrome Grafana Dashboard"/>
  <div class="fig-cap">Figure 5: Provisioned 12-panel light monochrome Grafana OSS dashboard (http://127.0.0.1:3003/) powered exclusively by least-privilege role grafana_ro.</div>
</div>

<!-- PAGE 9: FINDINGS, PRACTICAL USAGE, HARDWARE & COST, SECURITY -->
<div class="pb"></div>
<h2>9. Findings, Interpretation &amp; Practical Usage</h2>
<ul>
  <li><strong>Sub-Millisecond Database Verification Scales Cleanly:</strong> Moving HMAC-SHA256 verification and idempotency checks into a single PostgreSQL <code>plpgsql</code> function (<code>ingest_webhook_b64</code>) keeps database write latency at <strong>0.32 ms p50 / 0.43 ms p95</strong>, leaving almost all wall time for n8n orchestration and AI inference.</li>
  <li><strong>Pre-LLM Redaction Eliminates Accidental Credential Exposure:</strong> Across 120 mixed PRs, 48 embedded credentials and PII tokens were stripped before hitting <code>/v1/chat/completions</code> with <strong>0 leaks</strong>, while still triggering the <code>hardcoded_secret</code> CRITICAL risk flag so reviewers immediately block the PR.</li>
  <li><strong>Hybrid Rules Beat Pure LLM Prompts:</strong> Combining deterministic regex risk rules with AI summarization ensures <strong>100% recall</strong> on known critical anti-patterns (<code>DROP TABLE</code>, <code>privileged: true</code>, <code>verify=False</code>, secrets) even when using smaller local models like Ollama <code>qwen2.5-coder:7b</code>.</li>
  <li><strong>Practical Team Usage:</strong> Ideal for solo developers, academic labs, startups, and security-conscious teams wanting instant first-pass PR triage on GitHub or GitLab without per-seat SaaS fees or sending raw code to third-party vendors.</li>
</ul>

<h2>10. Hardware Footprint, Cost Table &amp; Security Checklist</h2>
<table class="data">
  <thead><tr><th>Component</th><th>Measured RAM</th><th>Recommended Host Hardware</th><th>Monthly Cost (PHP / USD)</th></tr></thead>
  <tbody>
    <tr><td><code>pr-review-postgres</code></td><td>39.46 MiB</td><td>Any dual-core PC / laptop (4+ GB RAM)</td><td>₱0 / $0 (PostgreSQL OSS)</td></tr>
    <tr><td><code>pr-review-mock-hub</code></td><td>16.96 MiB</td><td>Included above (read-only rootfs)</td><td>₱0 / $0 (Python 3.12 stdlib)</td></tr>
    <tr><td><code>pr-review-grafana</code></td><td>148.9 MiB</td><td>Included above</td><td>₱0 / $0 (Grafana OSS)</td></tr>
    <tr><td><code>n8n</code> (Attach or Standalone)</td><td>425 MiB (shared)</td><td>2 vCPU, 2 GB free RAM</td><td>₱0 / $0 (n8n Community)</td></tr>
    <tr><td>Optional Local Ollama LLM</td><td>4–8 GB VRAM/RAM</td><td>8+ GB RAM (CPU) or 6+ GB GPU</td><td>₱0 / $0 (local inference)</td></tr>
    <tr><td><strong>Total Project 11 Stack</strong></td><td><strong>205.32 MiB (+ n8n)</strong></td><td><strong>Runs comfortably on a standard Windows 11 laptop</strong></td><td><strong>₱0 / $0 per month</strong></td></tr>
  </tbody>
</table>

<div class="callout">
  <strong>Automated Security Checklist (12/12 PASS):</strong> All ports bound to <code>127.0.0.1</code> only · PostgreSQL internal-only · <code>.env</code> mode <code>0600</code> and gitignored · 0 <code>$env</code> references in workflows · <code>N8N_BLOCK_ENV_ACCESS_IN_NODE=true</code> · <code>no-new-privileges:true</code> and <code>mem_limit</code> on all 4 services · <code>read_only: true</code> on mock hub · <code>grafana_ro</code> restricted to 5 views (denied <code>reviewer_config</code>) · 0 unredacted secrets leaked to AI endpoint.
</div>

<!-- PAGE 10: PROS/CONS, LIMITATIONS, POTENTIAL, TROUBLESHOOTING & CHANGELOG -->
<div class="pb"></div>
<h2>11. Pros, Cons &amp; Honest Untested Limitations</h2>
<table class="data">
  <thead><tr><th>Strengths (Pros)</th><th>Trade-offs &amp; Limitations (Cons)</th></tr></thead>
  <tbody>
    <tr><td><strong>₱0/month</strong> self-hosted stack with 205.32 MiB footprint.</td><td>Deterministic local AI summarizes structure/risks accurately but lacks deep semantic reasoning compared to a 7B–70B LLM.</td></tr>
    <tr><td><strong>Zero-leak pre-LLM redaction</strong> verified empirically (0 leaks).</td><td>Regex redaction can occasionally mask benign strings resembling emails or IPs; tune rules for domain needs.</td></tr>
    <tr><td><strong>Zero duplicate comments</strong> under concurrent bursts and 503 outages.</td><td>Very large monorepo diffs (&gt;24,000 chars) are truncated to protect LLM context windows.</td></tr>
    <tr><td><strong>Dual-mode deployment</strong> works with or without Project 1.</td><td>Public GitHub/GitLab webhooks to a home PC require Cloudflare Tunnel or Tailscale Funnel.</td></tr>
  </tbody>
</table>

<div class="callout">
  <strong>Honest Scope — Not Tested Live in This Build:</strong> (1) Physical Windows 11 Docker Desktop GUI (all PowerShell 7 scripts were verified live via <code>pwsh 7.5.0</code> on Linux with 12/12 PASS and 0 <code>PSScriptAnalyzer</code> findings); (2) Live cloud GitHub.com PR Comments API &amp; GitLab.com MR Notes API (<code>PR_MODE=real</code> is implemented; live tests ran against local <code>pr-review-mock-hub</code>); (3) Live Ollama / external GPU LLM inference latency; (4) Public internet webhook ingress via Cloudflare Tunnel / Tailscale Funnel.
</div>

<h2>12. Project Potential &amp; Next Steps</h2>
<ul>
  <li><strong>Line-Level Inline Review Comments:</strong> Extend <code>PR - 04</code> to post GitHub Pull Request Review line comments (<code>POST /pulls/{{number}}/reviews</code>) anchored to exact diff hunk line numbers.</li>
  <li><strong>Comment Update-in-Place on Force-Push:</strong> Store <code>external_comment_id</code> per <code>(repo, pr_number)</code> and use <code>PATCH</code>/<code>PUT</code> so force-pushes refresh a single sticky summary comment.</li>
  <li><strong>Repository-Specific Policy YAML:</strong> Read a <code>.pr-review-policy.yml</code> from the target repository to customize risk weights, ignored paths, and auto-label rules.</li>
  <li><strong>Slack / Microsoft Teams High-Risk Escalation:</strong> Route <code>CRITICAL</code> risk PRs (e.g., leaked secret or destructive SQL) directly to a security triage channel.</li>
</ul>

<h2>13. Troubleshooting FAQ &amp; Changelog (v1.0.0)</h2>
<ul>
  <li><strong>HTTP 401 on webhook:</strong> Re-run <code>apply-config.sh</code> / <code>apply-config.ps1</code> to sync <code>.env</code> secrets into <code>pr_review.reviewer_config</code>.</li>
  <li><strong><code>$env</code> blocked in n8n:</strong> Intentional security hardening; always configure runtime values via <code>.env</code> + <code>apply-config</code>.</li>
  <li><strong>Port conflict (3003/8101/5681):</strong> Override <code>GRAFANA_HOST_PORT</code>, <code>MOCK_HOST_PORT</code>, or <code>STANDALONE_N8N_PORT</code> in <code>.env</code>.</li>
  <li><strong>Changelog <code>v1.0.0</code> (2026-12-24):</strong> Initial verified release — dual-mode Compose stack, PostgreSQL 16 <code>pr_review</code> schema, <code>pr-review-mock-hub</code>, 12-panel monochrome Grafana dashboard, 6 n8n workflows, Linux &amp; Windows 11 scripts, live benchmarks, Playwright demo, and formal documentation.</li>
</ul>

</body>
</html>
"""

def main():
    doc = weasyprint.HTML(string=HTML).render()
    doc.write_pdf(OUT_PDF)
    print(f"Built {OUT_PDF}: {len(doc.pages)} pages, {os.path.getsize(OUT_PDF)} bytes")

if __name__ == "__main__":
    main()
