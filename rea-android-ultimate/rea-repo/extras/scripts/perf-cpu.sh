#!/usr/bin/env bash
# Sample CPU usage of a running app
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <package> [samples] [interval_sec]"; exit 1; fi
PKG="$1"; N="${2:-5}"; IV="${3:-2}"
for i in $(seq 1 "$N"); do
  echo "=== Sample $i ==="
  adb shell top -n 1 -b | grep "$PKG" | head -3
  sleep "$IV"
done
