#!/usr/bin/env bash
# Run unified Frida runtime tracer on a package
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <package> [duration_sec] [out_file]"; exit 1; fi
PKG="$1"; DUR="${2:-30}"; OUT="${3:-trace.jsonl}"
echo "Tracing $PKG for ${DUR}s -> $OUT"
timeout "$DUR" frida -U -f "$PKG" -l "$(dirname "$0")/../frida-presets/trace-runtime.js" --no-pause > "$OUT" 2>&1 || true
echo "Saved $OUT"
