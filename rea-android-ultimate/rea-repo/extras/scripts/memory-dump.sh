#!/usr/bin/env bash
# Memory dump helper: dump a process heap and extract strings
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <pid> [out_dir]"; exit 1; fi
PID="$1"; OUT="${2:-./memdump}"; mkdir -p "$OUT"
adb shell "run-as $(adb shell ps | grep $PID | awk '{print $9}' | head -1) cat /proc/$PID/maps" > "$OUT/maps.txt" 2>/dev/null || true
echo "Use frida or gdb to dump heap; then run: strings dump.bin > $OUT/strings.txt"
