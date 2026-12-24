#!/usr/bin/env bash
source "$(dirname "$0")/lib.sh"

PASS=0
FAIL=0
check() {
  local name="$1"
  shift
  if "$@"; then
    echo "[PASS] $name"
    PASS=$((PASS + 1))
  else
    echo "[FAIL] $name"
    FAIL=$((FAIL + 1))
  fi
}

check "01. pr-review-postgres healthy" test "$($DK inspect pr-review-postgres --format '{{.State.Health.Status}}')" = "healthy"
check "02. pr-review-mock-hub healthy" test "$($DK inspect pr-review-mock-hub --format '{{.State.Health.Status}}')" = "healthy"
check "03. pr-review-grafana healthy" test "$($DK inspect pr-review-grafana --format '{{.State.Health.Status}}')" = "healthy"
check "04. n8n container healthy" test "$($DK inspect "$N8N_CONTAINER" --format '{{.State.Health.Status}}')" = "healthy"
check "05. Mock PR Hub /health responds 200" sh -c "curl -fsS http://127.0.0.1:$MOCK_HOST_PORT/health >/dev/null"
check "06. Grafana /api/health responds ok" sh -c "curl -fsS http://127.0.0.1:$GRAFANA_HOST_PORT/api/health | grep -q ok"
check "07. Grafana monochrome dashboard provisioned" sh -c "curl -fsS http://127.0.0.1:$GRAFANA_HOST_PORT/api/dashboards/uid/pr-review-summaries-v1 | grep -q 'n8n AI Pull Request Review Summaries'"
check "08. grafana_ro can read v_kpis" sh -c "$DK exec -e PGPASSWORD=\"$GRAFANA_DB_PASSWORD\" pr-review-postgres psql -U grafana_ro -d \"$PR_DB\" -tAc \"SELECT total_prs FROM pr_review.v_kpis;\" >/dev/null"
check "09. grafana_ro denied access to reviewer_config" sh -c "! $DK exec -e PGPASSWORD="$GRAFANA_DB_PASSWORD" pr-review-postgres psql -U grafana_ro -d "$PR_DB" -tAc 'SELECT * FROM pr_review.reviewer_config;' >/dev/null 2>&1"

# End-to-end webhook, signature, idempotency, secret redaction, and digest checks via Python
python3 - <<'PY'
import hashlib, hmac, json, os, ssl, time, urllib.error, urllib.request

env = {}
for l in open(".env", encoding="utf-8"):
    l = l.strip()
    if l and not l.startswith("#") and "=" in l:
        k, v = l.split("=", 1)
        env[k] = v

BASE = env.get("N8N_WEBHOOK_BASE", "https://localhost:8443").rstrip("/")
MOCK = f"http://127.0.0.1:{env.get('MOCK_HOST_PORT', '8101')}"
GH_SEC = env["GITHUB_WEBHOOK_SECRET"]
GL_TOK = env["GITLAB_WEBHOOK_TOKEN"]
SIM_KEY = env["SIM_API_KEY"]

ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE

def req(url, method="GET", body=None, headers=None):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode("utf-8") if body is not None else None)
    hdrs = dict(headers or {})
    if data is not None and "Content-Type" not in hdrs:
        hdrs["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    try:
        with urllib.request.urlopen(r, context=ctx, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, {"raw": raw}

def sign_gh(raw_bytes):
    return "sha256=" + hmac.new(GH_SEC.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()

ts = int(time.time())
results = []

# 10. Valid GitHub PR webhook with secret + auth risk -> 200 & redacts secret
gh_diff = (
    "diff --git a/src/auth.py b/src/auth.py\n"
    "--- a/src/auth.py\n+++ b/src/auth.py\n"
    "@@ -1,3 +1,6 @@\n"
    "+AWS_KEY = 'AKIAIOSFODNN7EXAMPLE'\n"
    "+SKIP_AUTH = True\n"
    "+ADMIN_EMAIL = 'ops@example.com'\n"
)
gh_payload = {
    "action": "opened",
    "repository": {"full_name": "acme/payments-api"},
    "pull_request": {
        "number": 9001,
        "title": "Verify smoke PR with secret and auth change",
        "html_url": "https://github.com/acme/payments-api/pull/9001",
        "user": {"login": "jhaycee"},
        "head": {"sha": f"{ts:08x}aaaa1111", "ref": "feat/auth"},
        "base": {"ref": "main"},
    },
    "inline_diff": gh_diff,
}
raw_gh = json.dumps(gh_payload).encode("utf-8")
code, resp = req(f"{BASE}/webhook/pr-github", "POST", raw_gh, {
    "X-Hub-Signature-256": sign_gh(raw_gh),
    "X-GitHub-Delivery": f"verify-gh-{ts}",
})
results.append(("10. Valid GitHub PR webhook -> 200 + queued", code == 200 and resp.get("ok") is True and resp.get("queued") is True))

# 11. Tampered GitHub signature -> 401
code_bad, _ = req(f"{BASE}/webhook/pr-github", "POST", raw_gh, {
    "X-Hub-Signature-256": "sha256=" + "0" * 64,
    "X-GitHub-Delivery": f"verify-gh-bad-{ts}",
})
results.append(("11. Tampered GitHub signature -> 401", code_bad == 401))

# 12. Valid GitLab MR webhook -> 200 + queued
gl_payload = {
    "object_kind": "merge_request",
    "project": {"path_with_namespace": "acme/infra-deploy"},
    "user": {"username": "jhaycee"},
    "object_attributes": {
        "iid": 9002,
        "title": "Verify smoke MR with clean diff",
        "source_branch": "chore/docs",
        "target_branch": "main",
        "url": "https://gitlab.com/acme/infra-deploy/-/merge_requests/9002",
        "last_commit": {"id": f"{ts:08x}bbbb2222"},
    },
    "inline_diff": "diff --git a/README.md b/README.md\n+++ b/README.md\n+Updated setup notes.\n",
}
raw_gl = json.dumps(gl_payload).encode("utf-8")
code_gl, resp_gl = req(f"{BASE}/webhook/pr-gitlab", "POST", raw_gl, {
    "X-Gitlab-Token": GL_TOK,
    "X-Gitlab-Event-UUID": f"verify-gl-{ts}",
})
results.append(("12. Valid GitLab MR webhook -> 200 + queued", code_gl == 200 and resp_gl.get("ok") is True and resp_gl.get("queued") is True))

# 13. Wrong GitLab token -> 401
code_gl_bad, _ = req(f"{BASE}/webhook/pr-gitlab", "POST", raw_gl, {
    "X-Gitlab-Token": "wrong-token",
    "X-Gitlab-Event-UUID": f"verify-gl-bad-{ts}",
})
results.append(("13. Wrong GitLab token -> 401", code_gl_bad == 401))

# 14. Delivery-ID replay idempotency -> duplicate=true, queued=false
code_dup, resp_dup = req(f"{BASE}/webhook/pr-github", "POST", raw_gh, {
    "X-Hub-Signature-256": sign_gh(raw_gh),
    "X-GitHub-Delivery": f"verify-gh-{ts}",
})
results.append(("14. Replay delivery_id -> idempotent (duplicate=true)", code_dup == 200 and resp_dup.get("duplicate") is True and resp_dup.get("queued") is False))

# 15. Secret redaction & comment delivery verified on Mock PR Hub (0 leaks to LLM)
_, st = req(f"{MOCK}/api/state")
results.append(("15. Comments posted & 0 secrets leaked to LLM", st.get("comments_count", 0) >= 2 and st.get("leaked_secrets_seen", 1) == 0))

# 16. Daily digest webhook -> 200
code_dig, _ = req(f"{BASE}/webhook/pr-digest", "POST", {}, {"X-Sim-Key": SIM_KEY})
results.append(("16. Daily PR Risk Digest webhook -> 200", code_dig == 200))

fails = 0
for name, ok in results:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if not ok:
        fails += 1
raise SystemExit(1 if fails else 0)
PY
PY_RC=$?
if [ $PY_RC -ne 0 ]; then
  FAIL=$((FAIL + 1))
else
  PASS=$((PASS + 7))
fi

echo "=== SUMMARY: $PASS passed, $FAIL failed ==="
[ $FAIL -eq 0 ]
