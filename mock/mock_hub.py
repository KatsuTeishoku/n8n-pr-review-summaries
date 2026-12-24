#!/usr/bin/env python3
"""Project 11: pr-review-mock-hub
Local GitHub PR / GitLab MR stand-in + OpenAI-compatible local AI review endpoint + monochrome PR Review Inbox UI.
Runs on Python 3.12 stdlib only, read-only rootfs, SQLite state in /data/mock_pr_hub.db.
"""
import html
import json
import os
import re
import sqlite3
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("MOCK_PORT", "8101"))
DB_PATH = os.environ.get("MOCK_DB_PATH", "/data/mock_pr_hub.db")
LOCK = threading.Lock()
FAULT_503 = False

SECRET_LEAK_PATTERNS = [
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"sk-[A-Za-z0-9]{24,}"),
]


def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    with LOCK:
        conn = get_db()
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS comments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                provider TEXT NOT NULL,
                repo TEXT NOT NULL,
                pr_number INTEGER NOT NULL,
                commit_sha TEXT NOT NULL DEFAULT '',
                risk_level TEXT NOT NULL DEFAULT 'low',
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS seeded_diffs (
                key TEXT PRIMARY KEY,
                diff_text TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS ai_metrics (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                calls INTEGER NOT NULL DEFAULT 0,
                leaked_secrets_seen INTEGER NOT NULL DEFAULT 0
            );
            INSERT OR IGNORE INTO ai_metrics (id, calls, leaked_secrets_seen) VALUES (1, 0, 0);
            """
        )
        conn.commit()
        conn.close()


def analyze_diff_locally(diff_text: str, pr_title: str = "", repo: str = "") -> dict:
    """Deterministic local AI PR reviewer returning structured JSON at 0 cost."""
    files = []
    cur_file = "unknown"
    added_lines = []
    removed_count = 0
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            if cur_file not in files:
                files.append(cur_file)
        elif line.startswith("+") and not line.startswith("+++"):
            added_lines.append((cur_file, line[1:]))
        elif line.startswith("-") and not line.startswith("---"):
            removed_count += 1

    if not files:
        files = ["src/app.py"]

    flags = []
    seen_cats = set()

    def add_flag(cat, sev, fpath, detail):
        key = (cat, fpath)
        if key not in seen_cats:
            seen_cats.add(key)
            flags.append({"category": cat, "severity": sev, "file": fpath, "detail": detail})

    for fpath, text in added_lines:
        low = text.lower()
        if "[redacted_" in low or any(k in low for k in ["api_key =", "secret_key =", "password =", "private_key"]):
            add_flag("hardcoded_secret", "critical", fpath, "Potential secret or credential assignment detected in added lines.")
        if any(k in low for k in ["verify=false", "skip_auth", "allow_all", "jwt.decode(", "role = 'admin'", "rbac", "bypass_auth", "disable_csrf"]):
            add_flag("auth_permission_change", "high", fpath, "Authentication, authorization, or TLS verification logic modified.")
        if any(k in low for k in ["drop table", "truncate table", "delete from ", "alter table ", 'execute(f"', "execute(f'"]):
            add_flag("destructive_sql", "high", fpath, "Destructive SQL migration or raw string-interpolated SQL query detected.")
        if any(k in low for k in ["privileged: true", "user root", "chmod 777", "0.0.0.0", "cap_add: [sys_admin]", "curl | bash"]):
            add_flag("privileged_infra_ci", "high", fpath, "Privileged container, wildcard bind, or unsafe shell pipe in infra/CI.")

    for fpath in files:
        flow = fpath.lower()
        if any(s in flow for s in [".env", "dockerfile", "docker-compose", ".github/workflows", "auth", "security", "migrations/"]):
            add_flag("sensitive_file_touch", "medium", fpath, f"Sensitive infrastructure, auth, or migration file modified ({fpath}).")

    if len(added_lines) >= 80 and not any("test" in f.lower() for f in files):
        add_flag("large_untested_diff", "medium", files[0], f"Large diff ({len(added_lines)} added lines) with no accompanying test file changes.")

    sev_weight = {"critical": 45, "high": 30, "medium": 15, "low": 5}
    score = min(100, sum(sev_weight.get(f["severity"], 10) for f in flags))
    if any(f["severity"] == "critical" for f in flags) or score >= 75:
        risk_level = "critical"
        rec = "request_changes"
    elif any(f["severity"] == "high" for f in flags) or score >= 45:
        risk_level = "high"
        rec = "request_changes"
    elif flags or score >= 15:
        risk_level = "medium"
        rec = "comment"
    else:
        risk_level = "low"
        rec = "approve"

    file_notes = []
    for fpath in files[:6]:
        f_adds = sum(1 for f, _ in added_lines if f == fpath)
        f_flags = [fl["category"] for fl in flags if fl["file"] == fpath]
        note = f"+{f_adds} lines" + (f"; flagged: {', '.join(f_flags)}" if f_flags else "; no risky patterns detected")
        file_notes.append({"file": fpath, "note": note})

    title_str = pr_title or "Pull Request"
    if flags:
        cats = sorted({f["category"] for f in flags})
        summary = (
            f"Reviewed '{title_str}' across {len(files)} file(s) (+{len(added_lines)}/-{removed_count} lines). "
            f"Identified {len(flags)} risk flag(s) ({', '.join(cats)}) resulting in {risk_level.upper()} risk (score {score}/100)."
        )
    else:
        summary = (
            f"Reviewed '{title_str}' across {len(files)} file(s) (+{len(added_lines)}/-{removed_count} lines). "
            f"Changes appear scoped and low risk with no security, auth, SQL, or infrastructure red flags detected."
        )

    return {
        "summary": summary,
        "risk_level": risk_level,
        "risk_score": score,
        "approval_recommendation": rec,
        "risk_flags": flags,
        "file_notes": file_notes,
    }


def extract_risk_from_body(body: str) -> str:
    m = re.search(r"Risk Level:\**\s*\**(CRITICAL|HIGH|MEDIUM|LOW)", body, re.IGNORECASE)
    return m.group(1).lower() if m else "low"


def extract_sha_from_body(body: str) -> str:
    m = re.search(r"Commit:\s*[^0-9a-fA-F]*([0-9a-fA-F]{7,40})", body)
    return m.group(1) if m else ""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send_json(self, code, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _send_text(self, code, text, ctype="text/plain; charset=utf-8"):
        data = text.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        ln = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(ln) if ln > 0 else b"{}"
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/health":
            return self._send_json(200, {"ok": True, "service": "pr-review-mock-hub", "fault_503": FAULT_503})

        if path == "/api/state":
            with LOCK:
                conn = get_db()
                rows = conn.execute("SELECT * FROM comments ORDER BY id DESC LIMIT 100").fetchall()
                total = conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
                uniq = conn.execute(
                    "SELECT COUNT(*) FROM (SELECT DISTINCT provider, repo, pr_number, commit_sha FROM comments)"
                ).fetchone()[0]
                metrics = conn.execute("SELECT calls, leaked_secrets_seen FROM ai_metrics WHERE id = 1").fetchone()
                conn.close()
            recent = [dict(r) for r in rows[:20]]
            return self._send_json(
                200,
                {
                    "comments_count": total,
                    "unique_comment_keys": uniq,
                    "duplicate_comments": max(0, total - uniq),
                    "ai_calls": metrics["calls"] if metrics else 0,
                    "leaked_secrets_seen": metrics["leaked_secrets_seen"] if metrics else 0,
                    "fault_503": FAULT_503,
                    "recent_comments": recent,
                },
            )

        if path == "/api/comments":
            with LOCK:
                conn = get_db()
                rows = [dict(r) for r in conn.execute("SELECT * FROM comments ORDER BY id DESC LIMIT 200").fetchall()]
                conn.close()
            return self._send_json(200, {"comments": rows})

        m_gh = re.match(r"^/api/github/repos/([^/]+/[^/]+)/pulls/(\d+)/diff$", path)
        if m_gh:
            repo, pr_num = m_gh.group(1), m_gh.group(2)
            key = f"github:{repo}:{pr_num}"
            with LOCK:
                conn = get_db()
                row = conn.execute("SELECT diff_text FROM seeded_diffs WHERE key = ?", (key,)).fetchone()
                conn.close()
            diff_text = row["diff_text"] if row else (
                f"diff --git a/src/service.py b/src/service.py\n"
                f"--- a/src/service.py\n+++ b/src/service.py\n"
                f"@@ -1,3 +1,5 @@\n def health():\n-    return 'ok'\n+    return {{'status': 'ok', 'pr': {pr_num}}}\n"
            )
            return self._send_text(200, diff_text)

        m_gl = re.match(r"^/api/gitlab/projects/([^/]+)/merge_requests/(\d+)/changes$", path)
        if m_gl:
            repo = urllib.parse.unquote(m_gl.group(1))
            pr_num = m_gl.group(2)
            key = f"gitlab:{repo}:{pr_num}"
            with LOCK:
                conn = get_db()
                row = conn.execute("SELECT diff_text FROM seeded_diffs WHERE key = ?", (key,)).fetchone()
                conn.close()
            diff_text = row["diff_text"] if row else (
                f"diff --git a/app/handler.py b/app/handler.py\n"
                f"--- a/app/handler.py\n+++ b/app/handler.py\n"
                f"@@ -1,3 +1,4 @@\n def ping():\n+    return 'pong-{pr_num}'\n"
            )
            return self._send_json(200, {"iid": int(pr_num), "diff": diff_text, "changes": [{"new_path": "app/handler.py", "diff": diff_text}]})

        if path == "/" or path == "/index.html":
            return self._render_ui()

        return self._send_json(404, {"error": "not_found", "path": path})

    def do_POST(self):
        global FAULT_503
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        data = self._read_json()

        if path == "/fault":
            FAULT_503 = bool(data.get("enabled", not FAULT_503))
            return self._send_json(200, {"ok": True, "fault_503": FAULT_503})

        if path == "/reset":
            FAULT_503 = False
            with LOCK:
                conn = get_db()
                conn.executescript("DELETE FROM comments; DELETE FROM seeded_diffs; UPDATE ai_metrics SET calls=0, leaked_secrets_seen=0 WHERE id=1;")
                conn.commit()
                conn.close()
            return self._send_json(200, {"ok": True, "reset": True})

        if path == "/api/seed-diff":
            key = f"{data.get('provider','github')}:{data.get('repo','org/app')}:{data.get('pr_number',1)}"
            with LOCK:
                conn = get_db()
                conn.execute(
                    "INSERT OR REPLACE INTO seeded_diffs (key, diff_text, created_at) VALUES (?, ?, ?)",
                    (key, data.get("diff", ""), time.strftime("%Y-%m-%d %H:%M:%S")),
                )
                conn.commit()
                conn.close()
            return self._send_json(200, {"ok": True, "key": key})

        if path in ("/v1/chat/completions", "/api/review"):
            t0 = time.perf_counter()
            if path == "/v1/chat/completions":
                msgs = data.get("messages", [])
                user_text = "\n".join(str(m.get("content", "")) for m in msgs if m.get("role") == "user")
                pr_title = ""
                m_t = re.search(r"PR Title:\s*(.+)", user_text)
                if m_t:
                    pr_title = m_t.group(1).strip()
                diff_text = user_text
                m_d = re.search(r"DIFF_START\n(.*)", user_text, re.DOTALL)
                if m_d:
                    diff_text = m_d.group(1)
            else:
                diff_text = str(data.get("diff", ""))
                pr_title = str(data.get("title", ""))

            leaked = sum(len(p.findall(diff_text)) for p in SECRET_LEAK_PATTERNS)
            result = analyze_diff_locally(diff_text, pr_title=pr_title)
            with LOCK:
                conn = get_db()
                conn.execute(
                    "UPDATE ai_metrics SET calls = calls + 1, leaked_secrets_seen = leaked_secrets_seen + ? WHERE id = 1",
                    (leaked,),
                )
                conn.commit()
                conn.close()
            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
            if path == "/api/review":
                return self._send_json(200, {"ok": True, "latency_ms": elapsed_ms, "review": result})
            return self._send_json(
                200,
                {
                    "id": f"chatcmpl-local-{int(time.time()*1000)}",
                    "object": "chat.completion",
                    "model": data.get("model", "local-pr-reviewer-v1"),
                    "choices": [
                        {
                            "index": 0,
                            "message": {"role": "assistant", "content": json.dumps(result)},
                            "finish_reason": "stop",
                        }
                    ],
                    "usage": {"prompt_tokens": max(1, len(diff_text) // 4), "completion_tokens": 120, "total_tokens": max(1, len(diff_text) // 4) + 120},
                },
            )

        m_gh = re.match(r"^/api/github/repos/([^/]+/[^/]+)/issues/(\d+)/comments$", path)
        if m_gh:
            if FAULT_503:
                return self._send_json(503, {"error": "injected_503_outage", "message": "Simulated GitHub API 503"})
            repo, pr_num = m_gh.group(1), int(m_gh.group(2))
            body = str(data.get("body", ""))
            sha = str(data.get("commit_sha", "")) or extract_sha_from_body(body)
            risk = extract_risk_from_body(body)
            with LOCK:
                conn = get_db()
                cur = conn.execute(
                    "INSERT INTO comments (provider, repo, pr_number, commit_sha, risk_level, body, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("github", repo, pr_num, sha, risk, body, time.strftime("%Y-%m-%d %H:%M:%S PHT")),
                )
                cid = cur.lastrowid
                conn.commit()
                conn.close()
            return self._send_json(201, {"id": cid, "html_url": f"http://127.0.0.1:{PORT}/#comment-{cid}"})

        m_gl = re.match(r"^/api/gitlab/projects/([^/]+)/merge_requests/(\d+)/notes$", path)
        if m_gl:
            if FAULT_503:
                return self._send_json(503, {"error": "injected_503_outage", "message": "Simulated GitLab API 503"})
            repo = urllib.parse.unquote(m_gl.group(1))
            pr_num = int(m_gl.group(2))
            body = str(data.get("body", ""))
            sha = str(data.get("commit_sha", "")) or extract_sha_from_body(body)
            risk = extract_risk_from_body(body)
            with LOCK:
                conn = get_db()
                cur = conn.execute(
                    "INSERT INTO comments (provider, repo, pr_number, commit_sha, risk_level, body, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                    ("gitlab", repo, pr_num, sha, risk, body, time.strftime("%Y-%m-%d %H:%M:%S PHT")),
                )
                cid = cur.lastrowid
                conn.commit()
                conn.close()
            return self._send_json(201, {"id": cid, "noteable_iid": pr_num})

        return self._send_json(404, {"error": "not_found", "path": path})

    def _render_ui(self):
        with LOCK:
            conn = get_db()
            rows = conn.execute("SELECT * FROM comments ORDER BY id DESC LIMIT 40").fetchall()
            total = conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0]
            uniq = conn.execute(
                "SELECT COUNT(*) FROM (SELECT DISTINCT provider, repo, pr_number, commit_sha FROM comments)"
            ).fetchone()[0]
            high_crit = conn.execute("SELECT COUNT(*) FROM comments WHERE risk_level IN ('high', 'critical')").fetchone()[0]
            metrics = conn.execute("SELECT calls, leaked_secrets_seen FROM ai_metrics WHERE id = 1").fetchone()
            conn.close()

        cards = []
        for r in rows:
            risk = str(r["risk_level"]).upper()
            badge_cls = "badge-dark" if risk in ("CRITICAL", "HIGH") else "badge-light"
            cards.append(
                f"""<div class="card" id="comment-{r['id']}">
                  <div class="card-head">
                    <div>
                      <span class="prov">{html.escape(r['provider'].upper())}</span>
                      <strong>{html.escape(r['repo'])} #{r['pr_number']}</strong>
                      <span class="sha">{html.escape((r['commit_sha'] or '')[:8])}</span>
                    </div>
                    <div>
                      <span class="badge {badge_cls}">{risk} RISK</span>
                      <span class="ts">{html.escape(r['created_at'])}</span>
                    </div>
                  </div>
                  <pre class="body">{html.escape(r['body'])}</pre>
                </div>"""
            )
        cards_html = "\n".join(cards) if cards else '<div class="empty">No PR review comments posted yet. Trigger a GitHub PR or GitLab MR webhook to see live AI summaries.</div>'
        fault_label = "FAULT 503: ON" if FAULT_503 else "API STATUS: HEALTHY"
        btn_label = "Restore Healthy (200)" if FAULT_503 else "Inject 503 Outage"
        pill_style = "#111111; color:#ffffff;" if FAULT_503 else "#f4f4f4; color:#111111;"
        next_fault = "false" if FAULT_503 else "true"
        doc = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>PR Review Inbox — n8n AI PR Review Summaries</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #ffffff; color: #111111; }}
  header {{ border-bottom: 2px solid #111111; padding: 18px 28px; display: flex; justify-content: space-between; align-items: center; }}
  h1 {{ margin: 0; font-size: 20px; letter-spacing: -0.3px; }}
  .sub {{ font-size: 12px; color: #555555; margin-top: 3px; }}
  .controls {{ display: flex; gap: 10px; align-items: center; }}
  button {{ background: #111111; color: #ffffff; border: 1px solid #111111; padding: 8px 14px; font-size: 12px; font-weight: 600; cursor: pointer; }}
  button.sec {{ background: #ffffff; color: #111111; }}
  .status-pill {{ font-size: 11px; font-weight: 700; padding: 5px 10px; border: 1px solid #111111; background: {pill_style} }}
  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; padding: 18px 28px; border-bottom: 1px solid #dddddd; background: #fafafa; }}
  .kpi {{ border: 1px solid #222222; background: #ffffff; padding: 12px 14px; }}
  .kpi .lbl {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; color: #555555; }}
  .kpi .val {{ font-size: 24px; font-weight: 700; margin-top: 4px; }}
  main {{ padding: 20px 28px; max-width: 1160px; }}
  .card {{ border: 1px solid #222222; margin-bottom: 14px; background: #ffffff; }}
  .card-head {{ display: flex; justify-content: space-between; align-items: center; padding: 10px 14px; border-bottom: 1px solid #e0e0e0; background: #f6f6f6; font-size: 13px; }}
  .prov {{ display: inline-block; border: 1px solid #111111; padding: 2px 6px; font-size: 10px; font-weight: 700; margin-right: 8px; background: #ffffff; }}
  .sha {{ font-family: monospace; color: #555555; margin-left: 8px; font-size: 12px; }}
  .badge {{ display: inline-block; padding: 2px 8px; font-size: 11px; font-weight: 700; border: 1px solid #111111; }}
  .badge-dark {{ background: #111111; color: #ffffff; }}
  .badge-light {{ background: #ffffff; color: #111111; }}
  .ts {{ font-size: 11px; color: #666666; margin-left: 10px; }}
  pre.body {{ margin: 0; padding: 14px; white-space: pre-wrap; font-family: "SFMono-Regular", Consolas, monospace; font-size: 12px; line-height: 1.45; color: #1a1a1a; }}
  .empty {{ border: 1px dashed #888888; padding: 32px; text-align: center; color: #555555; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>n8n AI Pull Request Review Summaries — Live PR Inbox</h1>
    <div class="sub">Local GitHub PR / GitLab MR Comment Receiver &amp; OpenAI-Compatible Local AI Reviewer (₱0/month)</div>
  </div>
  <div class="controls">
    <span class="status-pill">{fault_label}</span>
    <button onclick="toggleFault()">{btn_label}</button>
    <button class="sec" onclick="location.reload()">Refresh</button>
  </div>
</header>
<section class="kpis">
  <div class="kpi"><div class="lbl">Comments Posted</div><div class="val">{total}</div></div>
  <div class="kpi"><div class="lbl">Unique PR Commits</div><div class="val">{uniq}</div></div>
  <div class="kpi"><div class="lbl">High / Critical</div><div class="val">{high_crit}</div></div>
  <div class="kpi"><div class="lbl">AI Reviews Run</div><div class="val">{metrics['calls'] if metrics else 0}</div></div>
  <div class="kpi"><div class="lbl">Secret Leaks to LLM</div><div class="val">{metrics['leaked_secrets_seen'] if metrics else 0}</div></div>
</section>
<main>{cards_html}</main>
<script>
async function toggleFault() {{
  await fetch('/fault', {{ method: 'POST', headers: {{'Content-Type': 'application/json'}}, body: JSON.stringify({{ enabled: {next_fault} }}) }});
  location.reload();
}}
</script>
</body>
</html>"""
        return self._send_text(200, doc, "text/html; charset=utf-8")


if __name__ == "__main__":
    init_db()
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"pr-review-mock-hub listening on 0.0.0.0:{PORT}", flush=True)
    srv.serve_forever()
