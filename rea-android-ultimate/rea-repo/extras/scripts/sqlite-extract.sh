#!/usr/bin/env bash
# Extract SQLite/Room databases: schema, rows (text), CSV, and JSON summary
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <app_data_dir> [out_dir]"; exit 1; fi
APPDIR="$1"; OUT="${2:-./sqlite_dump}"; mkdir -p "$OUT"
SUMMARY="$OUT/summary.json"; echo '{"databases":[]}' > "$SUMMARY"
find "$APPDIR" -type f \( -name '*.db' -o -name '*.sqlite' -o -name '*.sqlite3' \) | while read -r db; do
  rel="${db#$APPDIR/}"; mkdir -p "$OUT/$(dirname "$rel")"
  echo "=== $rel ===" > "$OUT/$rel.txt"
  sqlite3 "$db" ".schema" >> "$OUT/$rel.txt" 2>&1 || true
  tables=$(sqlite3 "$db" "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';" 2>/dev/null || true)
  for t in $tables; do
    echo "--- table: $t ---" >> "$OUT/$rel.txt"
    sqlite3 -header -column "$db" "SELECT * FROM $t;" >> "$OUT/$rel.txt" 2>&1 || true
    sqlite3 -header -csv "$db" "SELECT * FROM $t;" > "$OUT/$(dirname "$rel")/${t}.csv" 2>/dev/null || true
  done
  cp "$db" "$OUT/$rel" 2>/dev/null || true
  echo "Extracted: $rel ($(echo "$tables" | wc -w) tables)"
done
echo "Done: $OUT"
