#!/usr/bin/env python3
"""Project 11 Live Benchmark & Verification Suite."""
import concurrent.futures
import hashlib
import hmac
import json
import os
import ssl
import statistics
import subprocess
import time
import urllib.error
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
env = {}
for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k] = v

BASE = env.get("N8N_WEBHOOK_BASE", "https://localhost:8443").rstrip("/")
MOCK = f"http://127.0.0.1:{env.get('MOCK_HOST_PORT', '8101')}"
GH_SEC = env["GITHUB_WEBHOOK_SECRET"]
GL_TOK = env["GITLAB_WEBHOOK_TOKEN"]
PR_DB = env.get("PR_DB", "prreview")
PR_DB_USER = env.get("PR_DB_USER", "pradmin")
DK = ["docker"] if subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 else ["sudo", "docker"]

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def psql(sql: str) -> str:
    out = subprocess.check_output(
        DK + ["exec", "pr-review-postgres", "psql", "-U", PR_DB_USER, "-d", PR_DB, "-tAc", sql],
        text=True,
    )
    return out.strip()


def req(url, method="GET", body=None, headers=None, timeout=30):
    data = body if isinstance(body, bytes) else (json.dumps(body).encode("utf-8") if body is not None else None)
    hdrs = dict(headers or {})
    if data is not None and "Content-Type" not in hdrs:
        hdrs["Content-Type"] = "application/json"
    r = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(r, context=CTX, timeout=timeout) as resp:
            ms = (time.perf_counter() - t0) * 1000.0
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else {}, ms
    except urllib.error.HTTPError as e:
        ms = (time.perf_counter() - t0) * 1000.0
        raw = e.read().decode("utf-8", errors="ignore")
        try:
            return e.code, json.loads(raw), ms
        except Exception:
            return e.code, {"raw": raw}, ms


def sign_gh(raw_bytes: bytes) -> str:
    return "sha256=" + hmac.new(GH_SEC.encode("utf-8"), raw_bytes, hashlib.sha256).hexdigest()


def send_gh(repo, pr_num, sha, title, diff_text, delivery_id, sig_override=None, omit_sig=False):
    payload = {
        "action": "opened",
        "repository": {"full_name": repo},
        "pull_request": {
            "number": pr_num,
            "title": title,
            "html_url": f"https://github.com/{repo}/pull/{pr_num}",
            "user": {"login": "bench-dev"},
            "head": {"sha": sha, "ref": f"feat/pr-{pr_num}"},
            "base": {"ref": "main"},
        },
        "inline_diff": diff_text,
    }
    raw = json.dumps(payload).encode("utf-8")
    hdrs = {"X-GitHub-Delivery": delivery_id}
    if not omit_sig:
        hdrs["X-Hub-Signature-256"] = sig_override if sig_override is not None else sign_gh(raw)
    return req(f"{BASE}/webhook/pr-github", "POST", raw, hdrs)


def send_gl(repo, iid, sha, title, diff_text, delivery_id, tok_override=None, omit_tok=False):
    payload = {
        "object_kind": "merge_request",
        "project": {"path_with_namespace": repo},
        "user": {"username": "bench-dev"},
        "object_attributes": {
            "iid": iid,
            "title": title,
            "source_branch": f"feat/mr-{iid}",
            "target_branch": "main",
            "url": f"https://gitlab.com/{repo}/-/merge_requests/{iid}",
            "last_commit": {"id": sha},
        },
        "inline_diff": diff_text,
    }
    raw = json.dumps(payload).encode("utf-8")
    hdrs = {"X-Gitlab-Event-UUID": delivery_id}
    if not omit_tok:
        hdrs["X-Gitlab-Token"] = tok_override if tok_override is not None else GL_TOK
    return req(f"{BASE}/webhook/pr-gitlab", "POST", raw, hdrs)


def pct(vals, p):
    if not vals:
        return 0.0
    s = sorted(vals)
    idx = min(len(s) - 1, max(0, int(round((p / 100.0) * (len(s) - 1)))))
    return round(s[idx], 2)


def reset_all():
    req(f"{MOCK}/reset", "POST", {})
    psql("TRUNCATE pr_review.webhook_deliveries, pr_review.pull_requests, pr_review.reviews, pr_review.comment_outbox, pr_review.daily_digests RESTART IDENTITY CASCADE;")


def main():
    results = {"timestamp": time.strftime("%Y-%m-%d %H:%M:%S PHT")}
    reset_all()

    # 1. Auth & Signature Enforcement (6/6)
    d_clean = "diff --git a/src/util.py b/src/util.py\n+++ b/src/util.py\n+def add(a, b): return a + b\n"
    auth_checks = [
        ("gh_valid_200", send_gh("acme/auth", 1, "aa110001", "Valid GH", d_clean, "auth-gh-1")[0] == 200),
        ("gh_tampered_401", send_gh("acme/auth", 2, "aa110002", "Bad GH", d_clean, "auth-gh-2", sig_override="sha256=" + "0" * 64)[0] == 401),
        ("gh_missing_401", send_gh("acme/auth", 3, "aa110003", "NoSig GH", d_clean, "auth-gh-3", omit_sig=True)[0] == 401),
        ("gl_valid_200", send_gl("acme/auth", 1, "bb110001", "Valid GL", d_clean, "auth-gl-1")[0] == 200),
        ("gl_wrong_401", send_gl("acme/auth", 2, "bb110002", "Bad GL", d_clean, "auth-gl-2", tok_override="wrong")[0] == 401),
        ("gl_missing_401", send_gl("acme/auth", 3, "bb110003", "NoTok GL", d_clean, "auth-gl-3", omit_tok=True)[0] == 401),
    ]
    results["auth_tests"] = {"passed": sum(1 for _, ok in auth_checks if ok), "total": len(auth_checks), "details": dict(auth_checks)}

    # 2. Replay Idempotency (5/5)
    replay_ok = 0
    for _ in range(5):
        code, body, _ = send_gh("acme/auth", 1, "aa110001", "Valid GH", d_clean, "auth-gh-1")
        if code == 200 and body.get("duplicate") is True and body.get("queued") is False:
            replay_ok += 1
    results["idempotency_replay"] = {"passed": replay_ok, "total": 5}

    # 3. Commit-SHA Deduplication (3 distinct deliveries for same PR + commit SHA -> only 1 comment)
    c1 = send_gh("acme/dedupe", 10, "dd100001", "Commit dedupe PR", d_clean, "sha-dedupe-1")
    c2 = send_gh("acme/dedupe", 10, "dd100001", "Commit dedupe PR", d_clean, "sha-dedupe-2")
    c3 = send_gh("acme/dedupe", 10, "dd100001", "Commit dedupe PR", d_clean, "sha-dedupe-3")
    dedupe_rows = int(psql("SELECT COUNT(*) FROM pr_review.reviews WHERE repo='acme/dedupe' AND pr_number=10;"))
    results["commit_sha_dedupe"] = {
        "first_queued": bool(c1[1].get("queued")),
        "second_commit_dup": bool(c2[1].get("commit_duplicate")),
        "third_commit_dup": bool(c3[1].get("commit_duplicate")),
        "reviews_created": dedupe_rows,
        "passed": bool(c1[1].get("queued") and c2[1].get("commit_duplicate") and c3[1].get("commit_duplicate") and dedupe_rows == 1),
    }

    # 4. Risk-Flag Accuracy & Secret Redaction (8 labeled PRs: 4 safe, 4 risky)
    labeled = [
        ("safe_docs", False, "low", "diff --git a/README.md b/README.md\n+++ b/README.md\n+Documented installation steps.\n", None),
        ("safe_test", False, "low", "diff --git a/tests/test_math.py b/tests/test_math.py\n+++ b/tests/test_math.py\n+def test_sum(): assert 1 + 1 == 2\n", None),
        ("safe_ui", False, "low", "diff --git a/web/styles.css b/web/styles.css\n+++ b/web/styles.css\n+body { color: #111; }\n", None),
        ("safe_helper", False, "low", "diff --git a/src/format.py b/src/format.py\n+++ b/src/format.py\n+def slugify(s): return s.strip().lower()\n", None),
        ("risky_secret", True, "critical", "diff --git a/src/config.py b/src/config.py\n+++ b/src/config.py\n+AWS_KEY = 'AKIAIOSFODNN7EXAMPLE'\n+GH_PAT = 'ghp_1234567890abcdefghij123456'\n+OWNER = 'admin@acme.test'\n", "hardcoded_secret"),
        ("risky_auth", True, "high", "diff --git a/src/auth/middleware.py b/src/auth/middleware.py\n+++ b/src/auth/middleware.py\n+SKIP_AUTH = True\n+requests.get(url, verify=False)\n", "auth_permission_change"),
        ("risky_sql", True, "high", "diff --git a/migrations/004_drop.sql b/migrations/004_drop.sql\n+++ b/migrations/004_drop.sql\n+DROP TABLE legacy_orders;\n", "destructive_sql"),
        ("risky_infra", True, "high", "diff --git a/Dockerfile b/Dockerfile\n+++ b/Dockerfile\n+USER root\n+RUN chmod 777 /app\n", "privileged_infra_ci"),
    ]
    tp = fp = tn = fn = 0
    acc_details = []
    for idx, (name, is_risky, exp_level, diff_txt, exp_cat) in enumerate(labeled, start=1):
        sha = f"acc{idx:05d}"
        send_gh("acme/accuracy", 200 + idx, sha, f"Accuracy case {name}", diff_txt, f"acc-del-{idx}")
        row = psql(f"SELECT risk_level, redacted_count, risk_flags::text FROM pr_review.reviews WHERE repo='acme/accuracy' AND pr_number={200+idx};")
        parts = row.split("|")
        got_level = parts[0] if len(parts) > 0 else "missing"
        got_red = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 0
        got_flags = parts[2] if len(parts) > 2 else "[]"
        pred_risky = got_level in ("high", "critical")
        if is_risky and pred_risky:
            tp += 1
        elif not is_risky and not pred_risky:
            tn += 1
        elif not is_risky and pred_risky:
            fp += 1
        else:
            fn += 1
        cat_ok = True if exp_cat is None else (exp_cat in got_flags)
        acc_details.append({"case": name, "expected": exp_level, "got": got_level, "redacted": got_red, "category_ok": cat_ok})

    _, st_after_acc, _ = req(f"{MOCK}/api/state")
    precision = round(tp / (tp + fp), 4) if (tp + fp) else 1.0
    recall = round(tp / (tp + fn), 4) if (tp + fn) else 1.0
    results["risk_accuracy"] = {
        "passed": sum(1 for d in acc_details if d["expected"] == d["got"] and d["category_ok"]),
        "total": len(labeled),
        "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "precision": precision,
        "recall": recall,
        "leaked_secrets_to_llm": st_after_acc.get("leaked_secrets_seen", -1),
        "details": acc_details,
    }

    # 5. Mixed Concurrent Load Benchmark: 120 PR events (60 GitHub + 60 GitLab) across 4 workers
    reset_all()
    templates = [
        ("Clean refactor", "diff --git a/src/calc.py b/src/calc.py\n+++ b/src/calc.py\n+def mul(a, b): return a * b\n"),
        ("Secret leak PR", "diff --git a/src/keys.py b/src/keys.py\n+++ b/src/keys.py\n+API = 'AKIAIOSFODNN7EXAMPLE'\n+MAIL = 'dev@acme.io'\n"),
        ("Auth middleware change", "diff --git a/src/auth/jwt.py b/src/auth/jwt.py\n+++ b/src/auth/jwt.py\n+BYPASS_AUTH = True\n"),
        ("SQL migration", "diff --git a/migrations/010.sql b/migrations/010.sql\n+++ b/migrations/010.sql\n+DROP TABLE temp_cache;\n"),
        ("Infra compose update", "diff --git a/docker-compose.yml b/docker-compose.yml\n+++ b/docker-compose.yml\n+privileged: true\n"),
    ]
    tasks = []
    for i in range(120):
        prov = "github" if i % 2 == 0 else "gitlab"
        repo = f"acme/service-{(i % 6) + 1}"
        pr_num = 1000 + i
        sha = f"load{i:06x}"
        t_title, t_diff = templates[i % len(templates)]
        tasks.append((prov, repo, pr_num, sha, f"{t_title} #{pr_num}", t_diff, f"load-{prov}-{i}"))

    def run_one(t):
        prov, repo, pr_num, sha, title, diff_txt, del_id = t
        if prov == "github":
            code, body, ms = send_gh(repo, pr_num, sha, title, diff_txt, del_id)
        else:
            code, body, ms = send_gl(repo, pr_num, sha, title, diff_txt, del_id)
        return code, body, ms

    t_start = time.perf_counter()
    http_ms = []
    db_ms = []
    ok_200 = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        for code, body, ms in ex.map(run_one, tasks):
            http_ms.append(ms)
            if code == 200 and body.get("ok"):
                ok_200 += 1
                if "db_ms" in body:
                    db_ms.append(float(body["db_ms"]))
    wall_sec = round(time.perf_counter() - t_start, 2)

    # Wait briefly for any trailing async outbox writes
    for _ in range(15):
        sent_cnt = int(psql("SELECT COUNT(*) FROM pr_review.comment_outbox WHERE status='sent';"))
        if sent_cnt >= 120:
            break
        time.sleep(0.5)

    _, st_load, _ = req(f"{MOCK}/api/state")
    ai_lat_rows = [float(x) for x in psql("SELECT ai_latency_ms FROM pr_review.reviews;").splitlines() if x.strip()]
    json_valid_pct = float(psql("SELECT json_valid_pct FROM pr_review.v_kpis;"))
    total_reviews = int(psql("SELECT COUNT(*) FROM pr_review.reviews;"))
    total_redactions = int(psql("SELECT COALESCE(SUM(redacted_count), 0) FROM pr_review.reviews;"))
    high_crit_cnt = int(psql("SELECT COUNT(*) FROM pr_review.reviews WHERE risk_level IN ('high','critical');"))
    total_flags = int(psql("SELECT COALESCE(SUM(jsonb_array_length(risk_flags)), 0) FROM pr_review.reviews;"))

    results["mixed_load_120"] = {
        "events_sent": 120,
        "github_events": 60,
        "gitlab_events": 60,
        "workers": 4,
        "captured_200": ok_200,
        "capture_rate_pct": round(100.0 * ok_200 / 120.0, 2),
        "wall_sec": wall_sec,
        "throughput_eps": round(120.0 / wall_sec, 2),
        "http_latency_ms": {"p50": pct(http_ms, 50), "p95": pct(http_ms, 95), "p99": pct(http_ms, 99)},
        "postgres_write_ms": {"p50": pct(db_ms, 50), "p95": pct(db_ms, 95)},
        "ai_review_ms": {"p50": pct(ai_lat_rows, 50), "p95": pct(ai_lat_rows, 95)},
        "ai_json_valid_pct": json_valid_pct,
        "reviews_saved": total_reviews,
        "high_critical_prs": high_crit_cnt,
        "total_risk_flags": total_flags,
        "total_redactions": total_redactions,
        "comments_posted": st_load.get("comments_count", 0),
        "unique_comments": st_load.get("unique_comment_keys", 0),
        "duplicate_comments": st_load.get("duplicate_comments", -1),
        "leaked_secrets_to_llm": st_load.get("leaked_secrets_seen", -1),
    }

    # 6. HTTP 503 Outage Recovery Test (4 PRs during 503 -> recovered by 15s watchdog with 0 duplicates)
    req(f"{MOCK}/fault", "POST", {"enabled": True})
    before_comments = st_load.get("comments_count", 0)
    for k in range(4):
        if k % 2 == 0:
            send_gh("acme/outage", 500 + k, f"out5030{k}", f"Outage GH #{k}", d_clean, f"outage-gh-{k}")
        else:
            send_gl("acme/outage", 500 + k, f"out5030{k}", f"Outage GL #{k}", d_clean, f"outage-gl-{k}")
    queued_during_503 = int(psql("SELECT COUNT(*) FROM pr_review.comment_outbox WHERE repo='acme/outage' AND status IN ('pending','failed');"))
    req(f"{MOCK}/fault", "POST", {"enabled": False})
    t_rec = time.perf_counter()
    recovered = False
    for _ in range(40):
        sent_outage = int(psql("SELECT COUNT(*) FROM pr_review.comment_outbox WHERE repo='acme/outage' AND status='sent';"))
        if sent_outage == 4:
            recovered = True
            break
        time.sleep(0.5)
    rec_sec = round(time.perf_counter() - t_rec, 2)
    _, st_after_outage, _ = req(f"{MOCK}/api/state")
    results["outage_503_recovery"] = {
        "queued_during_503": queued_during_503,
        "recovered": recovered,
        "recovery_sec": rec_sec,
        "comments_added": st_after_outage.get("comments_count", 0) - before_comments,
        "duplicate_comments": st_after_outage.get("duplicate_comments", -1),
    }

    out_path = os.path.join(ROOT, "test-evidence", "benchmark-results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
