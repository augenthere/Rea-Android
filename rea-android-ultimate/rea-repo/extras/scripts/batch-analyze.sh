#!/usr/bin/env bash
# Batch analyze a folder of APKs: runs rea analyze + rea-scan, writes per-app reports
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <apk_dir> [out_dir]"; exit 1; fi
APKDIR="$1"; OUT="${2:-./batch_reports}"; mkdir -p "$OUT"
for apk in "$APKDIR"/*.apk; do
  [ -e "$apk" ] || continue
  name=$(basename "$apk" .apk)
  echo "=== $name ==="
  ./rea analyze "$apk" > "$OUT/$name.analyze.txt" 2>&1 || true
  ./rea-scan "$apk" > "$OUT/$name.scan.txt" 2>&1 || true
done
echo "Batch complete: $OUT"
