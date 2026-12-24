#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
if [ -f .env ]; then
  echo ".env already exists (keeping existing secrets)."
  exit 0
fi
python3 - <<'PY'
import os, secrets
tpl = open(".env.example", encoding="utf-8").read()
rep = {
    "REPLACE_WITH_32_CHAR_SECRET": lambda: secrets.token_urlsafe(24),
    "REPLACE_WITH_24_CHAR_SECRET": lambda: secrets.token_urlsafe(18),
    "REPLACE_WITH_64_HEX_CHARS": lambda: secrets.token_hex(32),
    "REPLACE_WITH_48_HEX_CHARS": lambda: secrets.token_hex(24),
}
lines = []
for line in tpl.splitlines():
    for k, fn in rep.items():
        if k in line:
            line = line.replace(k, fn(), 1)
    lines.append(line)
fd = os.open(".env", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
with os.fdopen(fd, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("Generated .env with CSPRNG secrets (mode 0600).")
PY
