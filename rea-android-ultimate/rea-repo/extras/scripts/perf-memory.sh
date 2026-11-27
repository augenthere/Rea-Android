#!/usr/bin/env bash
# Sample memory usage of a running app
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <package> [samples] [interval_sec]"; exit 1; fi
PKG="$1"; N="${2:-5}"; IV="${3:-2}"
PID=$(adb shell pidof "$PKG" | tr -d '\r')
[ -z "$PID" ] && { echo "App not running"; exit 1; }
for i in $(seq 1 "$N"); do
  echo "=== Sample $i ==="
  adb shell dumpsys meminfo "$PKG" | grep -E "TOTAL|Native Heap|Dalvik Heap|Pss" | head -6
  sleep "$IV"
done
