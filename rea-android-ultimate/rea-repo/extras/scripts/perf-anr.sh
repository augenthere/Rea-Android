#!/usr/bin/env bash
# Check for ANR traces on device
set -euo pipefail
adb shell ls -la /data/anr/ 2>/dev/null || echo "No /data/anr access"
echo "--- Recent ANR traces ---"
adb shell cat /data/anr/traces.txt 2>/dev/null | head -40 || echo "No traces.txt"
