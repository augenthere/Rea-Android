#!/usr/bin/env bash
# Measure cold-start time of an app activity
set -euo pipefail
if [ "$#" -lt 1 ]; then echo "Usage: $0 <package/activity> [iterations]"; exit 1; fi
TARGET="$1"; ITERS="${2:-3}"
for i in $(seq 1 "$ITERS"); do
  adb shell am force-stop "${TARGET%%/*}" 2>/dev/null || true
  sleep 1
  start=$(date +%s%N)
  adb shell am start -W -n "$TARGET" >/tmp/start.txt 2>&1
  end=$(date +%s%N)
  ms=$(( (end-start)/1000000 ))
  echo "Run $i: ${ms} ms (am start -W reports: $(grep -i 'TotalTime\|WaitTime' /tmp/start.txt | tr '\n' ' '))"
done
