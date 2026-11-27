#!/usr/bin/env bash
# Environment verification script for REA Android V6
set -euo pipefail

# Source REA env if available
REA_ENV="${REA_TMP:-/data/local/tmp/androidharness-scratch/rea_port}/rea-env.sh"
[ -f "$REA_ENV" ] && source "$REA_ENV" 2>/dev/null || true
export FONTCONFIG_FILE="${FONTCONFIG_FILE:-/data/local/tmp/androidharness-scratch/ghidra/fontconfig/fonts.conf}"

PASS=0; FAIL=0

check() {
    local name="$1"; local cmd="$2"
    if eval "$cmd" >/dev/null 2>&1; then
        echo "  PASS  $name"; PASS=$((PASS+1))
    else
        echo "  FAIL  $name"; FAIL=$((FAIL+1))
    fi
}

echo "=== REA Android V6 Environment Verification ==="
echo ""

echo "Core tools:"
check "java (JDK 21)" "java -version 2>&1 | grep -q '21\.'"
check "java (JDK 17)" "/data/local/tmp/androidharness/com.androidharness.app/linux/lib/jvm/java-17-openjdk/bin/java -version 2>&1 | grep -q '17\.'"
check "rizin" "rizin -v 2>&1 | grep -q 'rizin'"
check "aapt2" "aapt2 version 2>&1 | grep -q 'aapt'"
check "node" "node --version 2>&1 | grep -q 'v2[4-6]'"
check "python3" "python3 --version 2>&1 | grep -q 'Python 3'"
check "xmlstarlet" "command -v xmlstarlet >/dev/null 2>&1"
check "curl" "curl --version 2>&1 | grep -q 'curl'"
check "unzip" "command -v unzip >/dev/null 2>&1"
check "git" "git --version 2>&1 | grep -q 'git version'"

echo ""
echo "Ghidra:"
check "Ghidra dir exists" "test -d /data/local/tmp/androidharness-scratch/ghidra/ghidra_11.0_DEV"
check "analyzeHeadless exists" "test -x /data/local/tmp/androidharness-scratch/ghidra/ghidra_11.0_DEV/support/analyzeHeadless"
check "ExportAllDecompiled.java" "test -f /data/local/tmp/androidharness-scratch/ghidra/ghidra_11.0_DEV/Ghidra/Features/Base/ghidra_scripts/ExportAllDecompiled.java"
check "fontconfig" "FONTCONFIG_FILE=/data/local/tmp/androidharness-scratch/ghidra/fontconfig/fonts.conf fc-list 2>&1 | grep -q '.'"
check "Ghidra tmpdir writable" "test -w /data/local/tmp/androidharness-scratch/ghidra/tmp"

echo ""
echo "REA:"
check "RE script exists" "test -d /storage/emulated/0/Rea*V5/rea-android-ultimate/rea-repo"

echo ""
echo "Scratch:"
check "rea_port exists" "test -d /data/local/tmp/androidharness-scratch/rea_port"
check "scratch writable" "test -w /data/local/tmp/androidharness-scratch"

echo ""
echo "Shizuku:"
IS_ANDROID=0
if [ -f /system/bin/getprop ]; then IS_ANDROID=1; fi
if [ "$IS_ANDROID" -eq 1 ]; then
    check "Shizuku connected" "test -f /data/local/tmp/androidharness-scratch/rish"
else
    echo "  SKIP  Shizuku not on Android"
fi

echo ""
echo "Results: $PASS PASS, $FAIL FAIL"
if [ "$FAIL" -eq 0 ]; then echo "All checks passed!"; else echo "Some checks failed."; fi
