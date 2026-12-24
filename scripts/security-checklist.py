#!/usr/bin/env python3
"""Project 11 Automated Security & Secrets Checklist (12 checks)."""
import glob
import json
import os
import stat
import subprocess
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
env = {}
for line in open(os.path.join(ROOT, ".env"), encoding="utf-8"):
    line = line.strip()
    if line and not line.startswith("#") and "=" in line:
        k, v = line.split("=", 1)
        env[k] = v

DK = ["docker"] if subprocess.run(["docker", "info"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0 else ["sudo", "docker"]
compose_txt = open(os.path.join(ROOT, "docker-compose.yml"), encoding="utf-8").read()
gitignore_txt = open(os.path.join(ROOT, ".gitignore"), encoding="utf-8").read()
env_mode = oct(stat.S_IMODE(os.stat(os.path.join(ROOT, ".env")).st_mode))
wf_texts = [open(p, encoding="utf-8").read() for p in glob.glob(os.path.join(ROOT, "workflows", "*.json"))]

def run_psql(user, pw, sql):
    return subprocess.run(
        DK + ["exec", "-e", f"PGPASSWORD={pw}", "pr-review-postgres", "psql", "-U", user, "-d", env.get("PR_DB", "prreview"), "-tAc", sql],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
    )

ro_ok = run_psql("grafana_ro", env["GRAFANA_DB_PASSWORD"], "SELECT total_prs FROM pr_review.v_kpis;").returncode == 0
ro_denied = run_psql("grafana_ro", env["GRAFANA_DB_PASSWORD"], "SELECT * FROM pr_review.reviewer_config;").returncode != 0
mock_state = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{env.get('MOCK_HOST_PORT','8101')}/api/state", timeout=5).read().decode())

checks = [
    ("01. All published ports bind strictly to 127.0.0.1", "0.0.0.0:" not in compose_txt and "127.0.0.1:" in compose_txt),
    ("02. PostgreSQL has no host port binding", "5432:5432" not in compose_txt),
    ("03. .env file permissions are 0600", env_mode == "0o600"),
    ("04. .env is listed in .gitignore", ".env" in gitignore_txt.splitlines()),
    ("05. Zero $env references in n8n workflows", all("$env" not in t for t in wf_texts)),
    ("06. Standalone n8n sets N8N_BLOCK_ENV_ACCESS_IN_NODE=true", 'N8N_BLOCK_ENV_ACCESS_IN_NODE: "true"' in compose_txt),
    ("07. All 4 compose services set no-new-privileges:true", compose_txt.count("no-new-privileges:true") >= 4),
    ("08. pr-review-mock-hub runs with read_only: true rootfs", "read_only: true" in compose_txt),
    ("09. All 4 compose services enforce mem_limit", compose_txt.count("mem_limit:") >= 4),
    ("10. grafana_ro can read v_kpis view", ro_ok),
    ("11. grafana_ro denied SELECT on reviewer_config secrets", ro_denied),
    ("12. Zero unredacted secrets leaked to AI endpoint", mock_state.get("leaked_secrets_seen", 1) == 0),
]

passed = sum(1 for _, ok in checks if ok)
lines = [f"[{'PASS' if ok else 'FAIL'}] {name}" for name, ok in checks]
lines.append(f"=== SECURITY CHECKLIST: {passed}/{len(checks)} PASS ===")
txt = "\n".join(lines) + "\n"
open(os.path.join(ROOT, "test-evidence", "security-checklist.txt"), "w", encoding="utf-8").write(txt)
open(os.path.join(ROOT, "test-evidence", "security-checklist.json"), "w", encoding="utf-8").write(
    json.dumps({"passed": passed, "total": len(checks), "checks": [{"name": n, "passed": ok} for n, ok in checks]}, indent=2) + "\n"
)
print(txt)
raise SystemExit(0 if passed == len(checks) else 1)
