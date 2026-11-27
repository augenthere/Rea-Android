#!/usr/bin/env bash
# Native binary analysis pipeline: REA + Ghidra + rizin
# Usage: bash native-analysis.sh <binary_or_apk> [output_dir]
#
# Uses Ghidra for decompilation when available, automatically falls back
# to rizin if Ghidra is not functional (e.g., missing libc++_shared.so).
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$ROOT/.."
SCRATCH="/data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port"
export PATH="$SCRATCH/.harness/bin:$PATH"

TARGET="${1}"
OUTDIR="${2:-./native_analysis}"
mkdir -p "$OUTDIR"

echo "═══════════════════════════════════════════════════════════════════════════"
echo "  Native Analysis: $(basename "${TARGET}")"
echo "════════════════════════════════════════════════════════════════════════════"

# ── if APK/archive, extract native libs ───────────────────────────────────
# Check by file extension only (file output includes the filename path,
# which can falsely match e.g. "libzip.so" contains "zip")
IS_ARCHIVE=0
case "$(basename "$TARGET" | tr '[:upper:]' '[:lower:]')" in
    *.apk|*.zip|*.aar|*.pak) IS_ARCHIVE=1 ;;
esac

if [ $IS_ARCHIVE -eq 1 ]; then
    LIBDIR="$OUTDIR/native_libs"
    mkdir -p "$LIBDIR"
    unzip -j "$TARGET" "lib/arm64-v8a/*.so" -d "$LIBDIR" 2>/dev/null || true
    unzip -j "$TARGET" "lib/armeabi-v7a/*.so" -d "$LIBDIR" 2>/dev/null || true
    LIB_COUNT=$(find "$LIBDIR" -name '*.so' | wc -l)
    echo "Extracted $LIB_COUNT native libs from APK"

    for so in "$LIBDIR"/*.so; do
        [ -f "$so" ] || continue
        name=$(basename "$so" .so)
        echo ""
        echo "--- Analyzing: $name ---"

        # Ghidra decompile (with rizin fallback inside)
        bash "$WS/scripts/ghidra-decompile.sh" "$so" "$OUTDIR/${name}_decompiled.txt" || true

        # rizin standalone summary
        if command -v rizin >/dev/null 2>&1; then
            echo "  Exports:"
            rizin -q -c "iE" "$so" 2>/dev/null | head -5 || true
            echo "  Imports:"
            rizin -q -c "ii" "$so" 2>/dev/null | head -10 || true
            echo "  Functions:"
            rizin -q -c "afl" "$so" 2>/dev/null | wc -l || true
        fi
    done
else
    # Direct binary
    name=$(basename "$TARGET")
    echo "Direct binary analysis: $name"

    # Ghidra decompile (with rizin fallback inside)
    bash "$WS/scripts/ghidra-decompile.sh" "$TARGET" "$OUTDIR/${name}_decompiled.txt" || true

    if command -v rizin >/dev/null 2>&1; then
        echo "  Exports:"; rizin -q -c "iE" "$TARGET" 2>/dev/null | head -10 || true
        echo "  Imports:"; rizin -q -c "ii" "$TARGET" 2>/dev/null | head -15 || true
    fi
fi

echo ""
echo "═══════════════════════════════════════════════════════════════════════════"
echo "  Analysis complete"
echo "════════════════════════════════════════════════════════════════════════════"
echo "Output: $OUTDIR/"
ls -la "$OUTDIR"/ 2>/dev/null | tail -n +2 | while read line; do echo "  $line"; done
