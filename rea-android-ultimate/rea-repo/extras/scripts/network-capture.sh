#!/usr/bin/env bash
# Network capture helper: run mitmproxy and an app scenario, then save pcap
set -euo pipefail
echo "Start mitmproxy on port 8080, install its CA on device, then run:"
echo "  adb shell am start -n <package>/<activity>"
echo "  tcpdump -i any -w /sdcard/capture.pcap &"
echo "Stop capture with Ctrl+C, then pull: adb pull /sdcard/capture.pcap ."
