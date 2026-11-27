#!/usr/bin/env bash
# Rust binary decompilation helper using rizin
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <binary_or_apk> [out_dir]"; exit 1; fi
INPUT="$1"; OUT="${2:-./rust_out}"; mkdir -p "$OUT"
if [[ "$INPUT" == *.apk ]]; then
  TMP=$(mktemp -d); unzip -o "$INPUT" -d "$TMP" >/dev/null 2>&1
  BIN=$(find "$TMP" -name '*.so' | head -1)
else
  BIN="$INPUT"; TMP=""
fi
[ -z "$BIN" ] && { echo "No binary found"; exit 1; }
echo "Analyzing $BIN"
source /data/local/tmp/androidharness-scratch/rea_full_extract/rea-env.sh 2>/dev/null || true
rizin -q -c "aaa; afl" "$BIN" > "$OUT/functions.txt" 2>&1 || true
rizin -q -c "aaa; pdf @main" "$BIN" > "$OUT/main.txt" 2>&1 || true
echo "Functions list: $OUT/functions.txt"
echo "Main decompilation: $OUT/main.txt"
[ -n "$TMP" ] && rm -rf "$TMP"
