#!/usr/bin/env python3
"""Build clean release zip /workspace/n8n-pr-review-summaries.zip excluding .git, .env, caches."""
import os
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_ZIP = os.path.join(os.path.dirname(ROOT), "n8n-pr-review-summaries.zip")

EXCLUDE_DIRS = {".git", "__pycache__", ".generated", ".venv"}
EXCLUDE_FILES = {".env", ".env.local", ".DS_Store", "Thumbs.db"}

count = 0
with zipfile.ZipFile(OUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for fn in sorted(filenames):
            if fn in EXCLUDE_FILES or fn.endswith((".pyc", ".pyo", ".tmp")):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            zf.write(full, arcname=os.path.join("n8n-pr-review-summaries", rel))
            count += 1

print(f"Built {OUT_ZIP}: {count} files, {os.path.getsize(OUT_ZIP)} bytes ({os.path.getsize(OUT_ZIP)/(1024*1024):.2f} MiB)")
