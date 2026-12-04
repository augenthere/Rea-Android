#!/usr/bin/env bash
# BLA canary stripper shell wrapper.
set -euo pipefail

if [[ $# -lt 1 ]]; then
  echo "Usage: $0 <source-file> [output-file]" >&2
  exit 2
fi

SRC="$1"
OUT="${2:-$SRC.cleaned}"
if [[ ! -f "$SRC" ]]; then
  echo "ERROR: source file not found: $SRC" >&2
  exit 1
fi

python3 - "$SRC" "$OUT" <<'PY'
import re, sys
src, out = sys.argv[1], sys.argv[2]
with open(src, "r", encoding="utf-8") as f:
    text = f.read()
count = 0
patterns = [
    r".*__BLA_CANARY__.*\n?",
    r".*BLA_CANARY.*\n?",
    r"shadowState\s*=\s*[^;]+;",
    r"__shadow_[A-Za-z0-9_]+\s*=\s*[^;]+;",
    r"honeyToken\s*=\s*[^;]+;",
    r"__HONEY_[A-Za-z0-9_]+\s*=\s*[^;]+;",
]

# Remove entire BLA-injected function blocks (from ===== header to next ===== or EOF)
import re
# Pattern to match entire function blocks that are BLA canaries
bla_func_pattern = re.compile(
    r"===== (Java_com_enclave_|Java_com_tarpit_|.*tarpit_|.*shamir|.*quorum)[^\n]* =====\n.*?(?=\n===== |\Z)",
    re.DOTALL | re.IGNORECASE
)
bla_matches = bla_func_pattern.findall(text)
count += len(bla_matches)
text = bla_func_pattern.sub("", text)
for p in patterns:
    count += len(re.findall(p, text))
    text = re.sub(p, "", text)
with open(out, "w", encoding="utf-8") as f:
    f.write(text)
print(f"stripped {count} canary-related constructs -> {out}")
PY
