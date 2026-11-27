#!/usr/bin/env bash
# Extract React Native bundle from APK and decompile with rea
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <apk> [out_dir]"; exit 1; fi
APK="$1"; OUT="${2:-./rn_out}"; mkdir -p "$OUT"
unzip -o "$APK" "assets/index.android.bundle" -d "$OUT" 2>/dev/null || true
if [ -f "$OUT/assets/index.android.bundle" ]; then
  ./rea analyze-javascript-application "$OUT/assets/index.android.bundle" 2>&1 | tee "$OUT/rn_analysis.txt"
else
  echo "No RN bundle found"
fi
