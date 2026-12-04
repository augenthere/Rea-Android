#!/usr/bin/env bash
# BLA budget raising shell wrapper.
set -euo pipefail

CONFIDENCE="${1:-0.0}"
THRESHOLD="${2:-0.4}"

if ! [[ "$CONFIDENCE" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
  echo "ERROR: confidence must be numeric" >&2
  exit 2
fi

python3 - "$CONFIDENCE" "$THRESHOLD" <<'PY'
import json, sys
confidence = float(sys.argv[1])
threshold = float(sys.argv[2])
raised = confidence >= threshold
budget = {
  "maxStrings": 100000 if raised else 10000,
  "maxFunctions": 50000 if raised else 5000,
  "maxDepth": 256 if raised else 64,
  "maxMemoryMb": 1024 if raised else 256,
  "maxTimeMs": 300000 if raised else 30000,
  "raised": raised,
  "reason": f"confidence {confidence:.3f} >= {threshold}" if raised else "base budget retained",
}
print(json.dumps(budget, indent=2))
PY
