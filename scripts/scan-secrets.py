#!/usr/bin/env python3
"""Scan tracked repo files and release zip for any leaked .env secrets or unredacted real credentials."""
import os
import re
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ZIP_PATH = os.path.join(os.path.dirname(ROOT), "n8n-pr-review-summaries.zip")

# Load actual local .env secret values so we verify ZERO of them leaked into repo or zip
env_secrets = {}
env_file = os.path.join(ROOT, ".env")
if os.path.exists(env_file):
    for line in open(env_file, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            if len(v) >= 16 and any(w in k for w in ("PASSWORD", "SECRET", "TOKEN", "KEY")):
                env_secrets[k] = v

GENERIC_PATTERNS = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("real_aws_key", re.compile(r"AKIA(?!IOSFODNN7EXAMPLE)[0-9A-Z]{16}")),
    ("real_gh_pat", re.compile(r"ghp_(?!1234567890abcdefghij123456)[A-Za-z0-9]{20,}")),
    ("real_sk_key", re.compile(r"sk-[A-Za-z0-9]{32,}")),
]

TEXT_EXTS = {".py", ".sh", ".ps1", ".sql", ".json", ".yml", ".yaml", ".md", ".txt", ".example", ".svg"}

def scan_bytes(name, raw):
    hits = []
    try:
        txt = raw.decode("utf-8", errors="ignore")
    except Exception:
        return hits
    for k, val in env_secrets.items():
        if val in txt:
            hits.append(f"{name}: leaked .env value for {k}")
    for pname, rx in GENERIC_PATTERNS:
        if rx.search(txt):
            hits.append(f"{name}: matched {pname}")
    return hits

# 1. Scan repo (excluding .git, .env, __pycache__, binary files)
repo_hits = []
repo_files = 0
for dirpath, dirnames, filenames in os.walk(ROOT):
    dirnames[:] = [d for d in dirnames if d not in {".git", "__pycache__", ".generated"}]
    for fn in filenames:
        if fn in {".env", ".env.local"}:
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext not in TEXT_EXTS and fn not in {"VERSION", "LICENSE", ".gitignore", ".gitattributes"}:
            continue
        full = os.path.join(dirpath, fn)
        rel = os.path.relpath(full, ROOT)
        repo_files += 1
        repo_hits.extend(scan_bytes(rel, open(full, "rb").read()))

repo_rep = f"Repo secret scan: {repo_files} text files scanned, {len(repo_hits)} hits\n" + ("\n".join(repo_hits) + "\n" if repo_hits else "STATUS: PASS (0 hits)\n")
open(os.path.join(ROOT, "test-evidence", "secret-scan-repo.txt"), "w", encoding="utf-8").write(repo_rep)
print(repo_rep.strip())

# 2. Scan release zip
zip_hits = []
zip_files = 0
if os.path.exists(ZIP_PATH):
    with zipfile.ZipFile(ZIP_PATH, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            zip_files += 1
            if os.path.basename(info.filename) in {".env", ".env.local"}:
                zip_hits.append(f"{info.filename}: .env file must NOT be in release zip")
                continue
            ext = os.path.splitext(info.filename)[1].lower()
            if ext in TEXT_EXTS or os.path.basename(info.filename) in {"VERSION", "LICENSE", ".gitignore", ".gitattributes"}:
                zip_hits.extend(scan_bytes(info.filename, zf.read(info.filename)))
zip_rep = f"Zip secret scan: {zip_files} archive entries checked, {len(zip_hits)} hits\n" + ("\n".join(zip_hits) + "\n" if zip_hits else "STATUS: PASS (0 hits)\n")
open(os.path.join(ROOT, "test-evidence", "secret-scan-zip.txt"), "w", encoding="utf-8").write(zip_rep)
print(zip_rep.strip())

if repo_hits or zip_hits:
    sys.exit(1)
