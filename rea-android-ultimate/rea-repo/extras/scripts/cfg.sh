#!/usr/bin/env bash
# Control flow graph for a method using rizin
set -euo pipefail
if [ "$#" -lt 2 ]; then echo "Usage: $0 <binary_or_apk> <function_name> [out.dot]"; exit 1; fi
INPUT="$1"; FUNC="$2"; OUT="${3:-cfg.dot}"
if [[ "$INPUT" == *.apk ]]; then
  TMP=$(mktemp -d); unzip -o "$INPUT" -d "$TMP" >/dev/null 2>&1
  BIN=$(find "$TMP" -name '*.so' | head -1)
else
  BIN="$INPUT"; TMP=""
fi
[ -z "$BIN" ] && { echo "No binary found"; exit 1; }
source /data/local/tmp/androidharness-scratch/rea_full_extract/rea-env.sh 2>/dev/null || true
rizin -q -c "aaa; agfd @sym.$FUNC" "$BIN" > "$OUT" 2>&1 || rizin -q -c "aaa; agfd @$FUNC" "$BIN" > "$OUT" 2>&1 || true
echo "CFG written to $OUT (DOT format)"
[ -n "$TMP" ] && rm -rf "$TMP"
