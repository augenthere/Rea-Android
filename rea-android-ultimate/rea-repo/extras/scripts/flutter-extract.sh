#!/usr/bin/env bash
# Extract Flutter snapshot from APK
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <apk> [out_dir]"; exit 1; fi
APK="$1"; OUT="${2:-./flutter_out}"; mkdir -p "$OUT"
unzip -o "$APK" "lib/arm64-v8a/libapp.so" -d "$OUT" 2>/dev/null || true
./rea identify-flutter-build "$APK" 2>&1 | tee "$OUT/flutter_identify.txt"
