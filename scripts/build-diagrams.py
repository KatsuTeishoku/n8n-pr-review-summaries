#!/usr/bin/env python3
"""Generate 3 crisp 16:9 black-and-white monochrome SVG diagrams and render 2400x1350 PNGs via rsvg-convert."""
import html
import os
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "docs", "diagrams")
os.makedirs(OUT, exist_ok=True)

STYLE = """
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#111111"/>
    </marker>
    <style>
      .bg { fill: #ffffff; }
      .title { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 24px; font-weight: 700; fill: #111111; }
      .sub { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 13px; fill: #555555; }
      .sec { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 12px; font-weight: 700; fill: #333333; letter-spacing: 0.8px; }
      .box { fill: #ffffff; stroke: #111111; stroke-width: 2; rx: 6; }
      .box-dark { fill: #111111; stroke: #111111; stroke-width: 2; rx: 6; }
      .box-soft { fill: #f5f5f5; stroke: #222222; stroke-width: 1.8; rx: 6; }
      .group { fill: #fafafa; stroke: #888888; stroke-width: 1.5; stroke-dasharray: 6 4; rx: 8; }
      .bt { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 13px; font-weight: 700; fill: #111111; }
      .bt-w { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 14px; font-weight: 700; fill: #ffffff; }
      .bs { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 11.5px; fill: #444444; }
      .bs-w { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 11.5px; fill: #dddddd; }
      .line { stroke: #111111; stroke-width: 2; fill: none; marker-end: url(#arrow); }
      .line-dash { stroke: #444444; stroke-width: 1.6; stroke-dasharray: 5 4; fill: none; marker-end: url(#arrow); }
      .lbl { font-family: "DejaVu Sans", Arial, sans-serif; font-size: 11px; font-weight: 600; fill: #222222; }
    </style>
  </defs>
"""


def svg_wrap(title, subtitle, body):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 675" width="1200" height="675">
{STYLE}
  <rect class="bg" x="0" y="0" width="1200" height="675"/>
  <rect x="0" y="0" width="1200" height="4" fill="#111111"/>
  <text class="title" x="40" y="48">{html.escape(title)}</text>
  <text class="sub" x="40" y="70">{html.escape(subtitle)}</text>
  <line x1="40" y1="84" x2="1160" y2="84" stroke="#dddddd" stroke-width="1.5"/>
{body}
  <text class="sub" x="40" y="655">Project 11: n8n AI Pull Request Review Summaries (v1.0.0) — Monochrome Technical Diagram</text>
</svg>
"""


# 1. n8n 6-Workflow Diagram
wf_body = """
  <!-- Ingress Group -->
  <rect class="group" x="40" y="106" width="270" height="310"/>
  <text class="sec" x="56" y="128">1. WEBHOOK INGRESS</text>

  <rect class="box" x="58" y="148" width="234" height="108"/>
  <text class="bt" x="72" y="174">PR - 01 GitHub PR Webhook</text>
  <text class="bs" x="72" y="195">POST /webhook/pr-github</text>
  <text class="bs" x="72" y="213">pgcrypto HMAC-SHA256 (401 on fail)</text>
  <text class="bs" x="72" y="231">Delivery-ID + Commit-SHA dedupe</text>

  <rect class="box" x="58" y="282" width="234" height="108"/>
  <text class="bt" x="72" y="308">PR - 02 GitLab MR Webhook</text>
  <text class="bs" x="72" y="329">POST /webhook/pr-gitlab</text>
  <text class="bs" x="72" y="347">X-Gitlab-Token SHA-256 verify</text>
  <text class="bs" x="72" y="365">Delivery-ID + Commit-SHA dedupe</text>

  <!-- Core Review Sub-Workflow -->
  <rect class="group" x="355" y="106" width="380" height="310"/>
  <text class="sec" x="371" y="128">2. REDACT, RISK-SCAN &amp; AI REVIEW</text>

  <rect class="box-dark" x="373" y="148" width="344" height="242"/>
  <text class="bt-w" x="391" y="178">PR - 03 Diff Redactor &amp; AI Reviewer</text>
  <text class="bs-w" x="391" y="202">1. Claim pending PRs (FOR UPDATE SKIP LOCKED)</text>
  <text class="bs-w" x="391" y="224">2. Fetch unified diff (inline / GitHub / GitLab API)</text>
  <text class="bs-w" x="391" y="246">3. Redact secrets &amp; PII (AWS, PAT, JWT, email, IP)</text>
  <text class="bs-w" x="391" y="268">4. Deterministic Risk Scanner (6 categories)</text>
  <text class="bs-w" x="391" y="290">5. Call AI (/v1/chat/completions) on redacted diff</text>
  <text class="bs-w" x="391" y="312">6. Validate JSON, merge flags, score 0-100</text>
  <text class="bs-w" x="391" y="334">7. Save review + enqueue comment_outbox</text>
  <text class="bs-w" x="391" y="360">0 unredacted secrets ever reach the LLM</text>

  <!-- Outbox Dispatcher -->
  <rect class="group" x="780" y="106" width="380" height="310"/>
  <text class="sec" x="796" y="128">3. ATOMIC COMMENT DISPATCH</text>

  <rect class="box" x="798" y="148" width="344" height="122"/>
  <text class="bt" x="814" y="176">PR - 04 Outbox Comment Dispatcher</text>
  <text class="bs" x="814" y="198">claim_outbox(25) with 'processing' lease</text>
  <text class="bs" x="814" y="216">FOR UPDATE SKIP LOCKED -> 0 duplicates</text>
  <text class="bs" x="814" y="234">POST GitHub PR Comment / GitLab MR Note</text>
  <text class="bs" x="814" y="252">Exponential backoff on HTTP 503 / network error</text>

  <rect class="box-soft" x="798" y="292" width="344" height="98"/>
  <text class="bt" x="814" y="320">Targets (PR_MODE=mock or real)</text>
  <text class="bs" x="814" y="342">Mock: pr-review-mock-hub:8101 (Live Inbox UI)</text>
  <text class="bs" x="814" y="360">Real: api.github.com / gitlab.com/api/v4</text>
  <text class="bs" x="814" y="378">Config stored in pr_review.reviewer_config</text>

  <!-- Bottom Background Workflows + Postgres -->
  <rect class="box" x="40" y="458" width="350" height="146"/>
  <text class="bt" x="58" y="486">PR - 05 Outage Recovery Watchdog</text>
  <text class="bs" x="58" y="508">Schedule Trigger: Every 15 seconds</text>
  <text class="bs" x="58" y="528">Checks pending PRs &amp; failed/retryable outbox rows</text>
  <text class="bs" x="58" y="548">Reclaims stale leases &amp; invokes PR - 03 / PR - 04</text>
  <text class="bs" x="58" y="568">Verified live: 503 outage recovered in 12.44 s</text>

  <rect class="box-soft" x="425" y="458" width="350" height="146"/>
  <text class="bt" x="443" y="486">PostgreSQL 16 (pr_review schema)</text>
  <text class="bs" x="443" y="508">Tables: webhook_deliveries, pull_requests, reviews,</text>
  <text class="bs" x="443" y="526">comment_outbox, reviewer_config, daily_digests</text>
  <text class="bs" x="443" y="548">Read-only role grafana_ro -> 5 views -> Grafana</text>
  <text class="bs" x="443" y="568">Atomic ingest p50: 0.32 ms | p95: 0.43 ms</text>

  <rect class="box" x="810" y="458" width="350" height="146"/>
  <text class="bt" x="828" y="486">PR - 06 Daily PR Risk Digest</text>
  <text class="bs" x="828" y="508">Schedule: Daily 08:00 PHT + POST /webhook/pr-digest</text>
  <text class="bs" x="828" y="528">Aggregates 24h PRs, High/Critical count, risk flags,</text>
  <text class="bs" x="828" y="548">and redacted secret counts into daily_digests</text>
  <text class="bs" x="828" y="568">Protected by X-Sim-Key header authentication</text>

  <!-- Arrows -->
  <path class="line" d="M 292 202 L 373 202"/>
  <path class="line" d="M 292 336 L 373 336"/>
  <path class="line" d="M 717 209 L 798 209"/>
  <path class="line" d="M 970 270 L 970 292"/>
  <path class="line-dash" d="M 215 458 L 215 432 L 545 432 L 545 390"/>
  <path class="line-dash" d="M 545 390 L 545 458"/>
  <path class="line-dash" d="M 810 531 L 775 531"/>
"""

# 2. System Architecture Diagram
sys_body = """
  <!-- Left: Git Providers -->
  <rect class="box" x="40" y="130" width="210" height="110"/>
  <text class="bt" x="58" y="160">GitHub Pull Requests</text>
  <text class="bs" x="58" y="182">Webhook: pull_request</text>
  <text class="bs" x="58" y="200">X-Hub-Signature-256</text>
  <text class="bs" x="58" y="218">X-GitHub-Delivery</text>

  <rect class="box" x="40" y="275" width="210" height="110"/>
  <text class="bt" x="58" y="305">GitLab Merge Requests</text>
  <text class="bs" x="58" y="327">Webhook: Merge Request</text>
  <text class="bs" x="58" y="345">X-Gitlab-Token</text>
  <text class="bs" x="58" y="363">X-Gitlab-Event-UUID</text>

  <!-- Center: Docker Network -->
  <rect class="group" x="295" y="108" width="600" height="510"/>
  <text class="sec" x="315" y="132">DOCKER BRIDGE NETWORK: n8n-pr-review-summaries_net (127.0.0.1-ONLY)</text>

  <rect class="box-dark" x="325" y="156" width="250" height="140"/>
  <text class="bt-w" x="343" y="186">n8n Workflow Engine</text>
  <text class="bs-w" x="343" y="208">Attach: Project 1 n8n (:8443)</text>
  <text class="bs-w" x="343" y="226">Standalone: pr-review-n8n (:5681)</text>
  <text class="bs-w" x="343" y="246">6 workflows (PR-01 .. PR-06)</text>
  <text class="bs-w" x="343" y="264">N8N_BLOCK_ENV_ACCESS=true</text>
  <text class="bs-w" x="343" y="282">No $env; SQL config table</text>

  <rect class="box" x="620" y="156" width="250" height="140"/>
  <text class="bt" x="638" y="186">pr-review-mock-hub</text>
  <text class="bs" x="638" y="208">127.0.0.1:8101 | 16.96 MiB RAM</text>
  <text class="bs" x="638" y="226">Python 3.12 Slim, read-only rootfs</text>
  <text class="bs" x="638" y="246">/v1/chat/completions (Local AI)</text>
  <text class="bs" x="638" y="264">PR Comment API + 503 Fault Toggle</text>
  <text class="bs" x="638" y="282">Monochrome PR Review Inbox UI</text>

  <rect class="box-soft" x="325" y="346" width="250" height="140"/>
  <text class="bt" x="343" y="376">pr-review-postgres</text>
  <text class="bs" x="343" y="398">PostgreSQL 16 Alpine (internal only)</text>
  <text class="bs" x="343" y="416">39.46 MiB RAM | limit 512 MiB</text>
  <text class="bs" x="343" y="436">pgcrypto HMAC + SKIP LOCKED</text>
  <text class="bs" x="343" y="454">Schema: pr_review + 5 views</text>
  <text class="bs" x="343" y="472">Role: grafana_ro (SELECT views only)</text>

  <rect class="box" x="620" y="346" width="250" height="140"/>
  <text class="bt" x="638" y="376">pr-review-grafana</text>
  <text class="bs" x="638" y="398">Grafana OSS 13.0.2 | 127.0.0.1:3003</text>
  <text class="bs" x="638" y="416">148.9 MiB RAM | limit 384 MiB</text>
  <text class="bs" x="638" y="436">12-panel light monochrome dashboard</text>
  <text class="bs" x="638" y="454">Reads via grafana_ro only</text>
  <text class="bs" x="638" y="472">Zero access to reviewer_config</text>

  <rect class="box-soft" x="325" y="514" width="545" height="80"/>
  <text class="bt" x="343" y="542">Security &amp; Footprint Summary (Verified Live)</text>
  <text class="bs" x="343" y="564">Total Project 11 stack: 205.32 MiB RAM | ₱0 / $0 per month | 12/12 security checks PASS</text>
  <text class="bs" x="343" y="582">no-new-privileges:true on all services | .env 0600 | 0 secrets leaked to LLM</text>

  <!-- Right: Optional External AI / Real APIs -->
  <rect class="box" x="940" y="130" width="220" height="120"/>
  <text class="bt" x="958" y="160">Optional Local Ollama</text>
  <text class="bs" x="958" y="182">AI_PROVIDER=ollama</text>
  <text class="bs" x="958" y="200">host.docker.internal:11434</text>
  <text class="bs" x="958" y="218">OpenAI-compatible JSON</text>
  <text class="bs" x="958" y="236">₱0/mo on local GPU/CPU</text>

  <rect class="box" x="940" y="280" width="220" height="120"/>
  <text class="bt" x="958" y="310">Optional Real Git APIs</text>
  <text class="bs" x="958" y="332">PR_MODE=real</text>
  <text class="bs" x="958" y="350">GitHub PR Comments API</text>
  <text class="bs" x="958" y="368">GitLab MR Notes API</text>
  <text class="bs" x="958" y="386">Ingress via Tunnel / Funnel</text>

  <rect class="box-soft" x="940" y="430" width="220" height="120"/>
  <text class="bt" x="958" y="460">Operator Browser</text>
  <text class="bs" x="958" y="482">Inbox: 127.0.0.1:8101</text>
  <text class="bs" x="958" y="500">Grafana: 127.0.0.1:3003</text>
  <text class="bs" x="958" y="518">n8n UI: localhost:8443</text>
  <text class="bs" x="958" y="536">(or localhost:5681)</text>

  <!-- Arrows -->
  <path class="line" d="M 250 185 L 325 205"/>
  <path class="line" d="M 250 330 L 325 250"/>
  <path class="line" d="M 575 215 L 620 215"/>
  <path class="line" d="M 450 296 L 450 346"/>
  <path class="line" d="M 620 416 L 575 416"/>
  <path class="line-dash" d="M 870 190 L 940 190"/>
  <path class="line-dash" d="M 870 250 L 940 330"/>
  <path class="line-dash" d="M 870 430 L 940 480"/>
"""

# 3. Windows 11 + Docker Desktop Replication Architecture
win_body = """
  <!-- Step 1 -->
  <rect class="group" x="40" y="108" width="1120" height="145"/>
  <text class="sec" x="58" y="132">WINDOWS 11 HOST (PowerShell 7 + Docker Desktop WSL2 Backend)</text>

  <rect class="box" x="62" y="150" width="240" height="84"/>
  <text class="bt" x="78" y="176">1. Prerequisites</text>
  <text class="bs" x="78" y="196">Docker Desktop (WSL2 enabled)</text>
  <text class="bs" x="78" y="214">PowerShell 7 (pwsh) + Git</text>

  <rect class="box" x="334" y="150" width="250" height="84"/>
  <text class="bt" x="350" y="176">2. Setup &amp; Start</text>
  <text class="bs" x="350" y="196">pwsh scripts/windows/start.ps1</text>
  <text class="bs" x="350" y="214">(add -Standalone without Project 1)</text>

  <rect class="box" x="616" y="150" width="250" height="84"/>
  <text class="bt" x="632" y="176">3. Live Verification</text>
  <text class="bs" x="632" y="196">pwsh scripts/windows/verify.ps1</text>
  <text class="bs" x="632" y="214">12/12 checks | PSScriptAnalyzer 0</text>

  <rect class="box-dark" x="898" y="150" width="240" height="84"/>
  <text class="bt-w" x="914" y="176">4. Open Dashboards</text>
  <text class="bs-w" x="914" y="196">Inbox: 127.0.0.1:8101</text>
  <text class="bs-w" x="914" y="214">Grafana: 127.0.0.1:3003</text>

  <path class="line" d="M 302 192 L 334 192"/>
  <path class="line" d="M 584 192 L 616 192"/>
  <path class="line" d="M 866 192 L 898 192"/>

  <!-- Two Deployment Modes -->
  <rect class="group" x="40" y="280" width="540" height="330"/>
  <text class="sec" x="58" y="304">MODE A (DEFAULT): ATTACH TO PROJECT 1 SELF-HOSTED n8n</text>

  <rect class="box-soft" x="62" y="324" width="496" height="76"/>
  <text class="bt" x="78" y="350">Command: pwsh scripts/windows/start.ps1</text>
  <text class="bs" x="78" y="370">Connects existing Project 1 container "n8n" to n8n-pr-review-summaries_net</text>
  <text class="bs" x="78" y="388">Webhooks served via Caddy HTTPS at https://localhost:8443/webhook/pr-*</text>

  <rect class="box" x="62" y="420" width="236" height="168"/>
  <text class="bt" x="78" y="446">Shared Services</text>
  <text class="bs" x="78" y="468">• n8n (Project 1)</text>
  <text class="bs" x="78" y="488">• n8n-caddy (:8443)</text>
  <text class="bs" x="78" y="508">• n8n-postgres</text>
  <text class="bs" x="78" y="534">Zero extra n8n RAM</text>
  <text class="bs" x="78" y="554">Project 11 adds 205 MiB</text>

  <rect class="box" x="322" y="420" width="236" height="168"/>
  <text class="bt" x="338" y="446">Project 11 Services</text>
  <text class="bs" x="338" y="468">• pr-review-postgres</text>
  <text class="bs" x="338" y="488">• pr-review-mock-hub (:8101)</text>
  <text class="bs" x="338" y="508">• pr-review-grafana (:3003)</text>
  <text class="bs" x="338" y="534">All ports 127.0.0.1-only</text>
  <text class="bs" x="338" y="554">Zero conflict w/ P6/P9/P10</text>

  <!-- Mode B -->
  <rect class="group" x="620" y="280" width="540" height="330"/>
  <text class="sec" x="638" y="304">MODE B (OPTIONAL): STANDALONE n8n (--profile standalone)</text>

  <rect class="box-soft" x="642" y="324" width="496" height="76"/>
  <text class="bt" x="658" y="350">Command: pwsh scripts/windows/start.ps1 -Standalone</text>
  <text class="bs" x="658" y="370">Starts dedicated pr-review-n8n container on 127.0.0.1:5681</text>
  <text class="bs" x="658" y="388" style="letter-spacing:-0.2px">Set N8N_CONTAINER=pr-review-n8n &amp; N8N_WEBHOOK_BASE=http://localhost:5681</text>

  <rect class="box" x="642" y="420" width="496" height="168"/>
  <text class="bt" x="658" y="448">Optional Public Ingress &amp; Local Ollama on Windows 11</text>
  <text class="bs" x="658" y="472">• Public GitHub/GitLab Webhooks: expose local webhook port via Cloudflare</text>
  <text class="bs" x="658" y="490">  Tunnel (cloudflared) or Tailscale Funnel — never open raw router ports.</text>
  <text class="bs" x="658" y="516">• Local LLM (₱0/mo): install Ollama for Windows, pull llama3.2 / qwen2.5-coder,</text>
  <text class="bs" x="658" y="534">  set AI_PROVIDER=ollama, and set AI_ENDPOINT_URL to</text>
  <text class="bs" x="658" y="552">  http://host.docker.internal:11434/v1/chat/completions.</text>
  <text class="bs" x="658" y="576">• Re-run pwsh scripts/windows/apply-config.ps1 to sync changes to Postgres.</text>
"""

diagrams = [
    ("n8n-pr-review-workflow", "n8n 6-Workflow Pipeline — AI Pull Request Review Summaries", "Signed GitHub/GitLab Ingress -> Secret Redaction & Risk Scan -> AI Review -> Atomic Outbox Commenting", wf_body),
    ("system-architecture", "System Architecture — n8n AI Pull Request Review Summaries", "100% Free Self-Hosted Stack (₱0/mo) | 205.32 MiB RAM | 127.0.0.1-Only Ports | Least-Privilege DB", sys_body),
    ("windows11-architecture", "Windows 11 + Docker Desktop Replication Architecture", "Dual-Mode Deployment: Attach to Project 1 n8n (:8443) or Standalone Profile (:5681) via PowerShell 7", win_body),
]

for name, title, sub, body in diagrams:
    svg_path = os.path.join(OUT, f"{name}.svg")
    png_path = os.path.join(OUT, f"{name}.png")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg_wrap(title, sub, body))
    subprocess.run(["rsvg-convert", "-w", "2400", "-h", "1350", svg_path, "-o", png_path], check=True)
    print(f"Rendered {png_path} ({os.path.getsize(png_path)} bytes)")
