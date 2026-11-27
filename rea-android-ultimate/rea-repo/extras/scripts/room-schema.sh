#!/usr/bin/env bash
# Extract Room/SQLite schemas from an APK
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <apk> [out_dir]"; exit 1; fi
APK="$1"; OUT="${2:-./room_out}"; mkdir -p "$OUT"
TMP=$(mktemp -d)
unzip -o "$APK" -d "$TMP" >/dev/null 2>&1
echo "=== Room-related classes ===" > "$OUT/room_classes.txt"
find "$TMP" -name '*.dex' -o -name '*.class' 2>/dev/null | xargs -I{} basename {} 2>/dev/null | grep -iE 'Dao|Entity|Database' | sort -u >> "$OUT/room_classes.txt" || true
echo "=== Databases ===" > "$OUT/databases.txt"
find "$TMP" -type f \( -name '*.db' -o -name '*.sqlite' -o -path '*/databases/*' \) 2>/dev/null | while read -r db; do
  echo "--- $db ---" >> "$OUT/databases.txt"
  sqlite3 "$db" ".schema" >> "$OUT/databases.txt" 2>&1 || true
  base=$(basename "$db"); sqlite3 -header -csv "$db" "SELECT name,sql FROM sqlite_master WHERE type='table';" > "$OUT/${base}_tables.csv" 2>/dev/null || true
done
cp -r "$TMP/assets" "$OUT/" 2>/dev/null || true
rm -rf "$TMP"
echo "Room extraction complete: $OUT"
