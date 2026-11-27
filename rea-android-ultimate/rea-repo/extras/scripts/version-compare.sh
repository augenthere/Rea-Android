#!/usr/bin/env bash
# Compare two APKs: permissions, components, native libs, secrets
set -euo pipefail
if [ "$#" -ne 2 ]; then echo "Usage: $0 <apk1> <apk2>"; exit 1; fi
A="$1"; B="$2"
echo "=== Version Comparison ==="
echo "--- APK 1: $A ---"
./rea inspect-android-package "$A" 2>/dev/null | grep -iE "version|permission|sdk" | head -10
echo "--- APK 2: $B ---"
./rea inspect-android-package "$B" 2>/dev/null | grep -iE "version|permission|sdk" | head -10
echo "--- Diff (rea-diff) ---"
./rea-diff "$A" "$B" 2>&1 | head -40
