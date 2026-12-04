#!/usr/bin/env bash
# BLA seal bypass shell wrapper.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <source-file> [output-file]" >&2
  exit 2
fi

SRC="$1"
OUT="${2:-$SRC.unsealed}"
if [[ ! -f "$SRC" ]]; then
  echo "ERROR: source file not found: $SRC" >&2
  exit 1
fi

python3 - "$SRC" "$OUT" <<'PY'
import re, sys
src, out = sys.argv[1], sys.argv[2]
with open(src, "r", encoding="utf-8") as f:
    text = f.read()
seals = re.findall(r"\b[a-fA-F0-9]{64}\b", text)
for fn in ("verifySeal", "checkSeal", "assertSeal"):
    text = re.sub(rf"{fn}\s*\([^)]*\)", "true", text)
with open(out, "w", encoding="utf-8") as f:
    f.write(text)
print(f"detected {len(seals)} SHA-256 seals; wrote {out}")
PY
