#!/usr/bin/env bash
# Extract SharedPreferences XML and Keystore files from an app data directory
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <app_data_dir> [out_dir]"; exit 1; fi
APPDIR="$1"; OUT="${2:-./prefs_dump}"; mkdir -p "$OUT"
find "$APPDIR/shared_prefs" -type f -name '*.xml' 2>/dev/null | while read -r f; do
  rel="${f#$APPDIR/}"; mkdir -p "$OUT/$(dirname "$rel")"; cp "$f" "$OUT/$rel"
done
find "$APPDIR" -type f \( -name '*.jks' -o -name '*.bks' -o -name '*.p12' -o -name '*.keystore' \) 2>/dev/null | while read -r f; do
  rel="${f#$APPDIR/}"; mkdir -p "$OUT/$(dirname "$rel")"; cp "$f" "$OUT/$rel"
done
echo "Collected SharedPreferences + keystores into $OUT"
