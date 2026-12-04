#!/usr/bin/env bash
# Ghidra headless decompiler wrapper with rizin fallback for Android
# Usage: bash ghidra-decompile.sh <binary> [output.txt] [--timeout SECONDS] [--functions-only] [--heap-size SIZE]
#
# On Android, Ghidra's decompiler binary cannot be launched via Java's ProcessBuilder
# due to Android's fork/exec restrictions. This script uses a patched DecompileProcess.class
# that calls DecompileLauncher.start() via JNI posix_spawn, bypassing the restriction.
# The -Xverify:none flag is required to skip bytecode verification of the patched class.
set -euo pipefail

# ── V6 paths ──────────────────────────────────────────────────────────────
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$ROOT/.."
SCRATCH="/data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port"
GHIDRA_DIR="$SCRATCH/ghidra/ghidra_11.0_DEV"
JAVA_HOME="$SCRATCH/.harness/lib/jvm/java-17-openjdk"
TMPDIR="$SCRATCH/ghidra/tmp"
HOME_DIR="$SCRATCH/ghidra/home"
FONTCONFIG="$SCRATCH/ghidra/fontconfig/fonts.conf"
SCRIPTS_DIR="$WS/ghidra/scripts"
TIMEOUT=300
FUNCTIONS_ONLY=0

# ── RAM configuration ─────────────────────────────────────────────────────
JAVA_HEAP_LIMIT="${JAVA_HEAP_LIMIT:-512m}"
JAVA_INITIAL_HEAP="${JAVA_INITIAL_HEAP:-128m}"
MALLOC_ARENA_MAX="${MALLOC_ARENA_MAX:-1}"

# ── parse args ────────────────────────────────────────────────────────────
BINARY=""
OUTPUT=""
while [[ $# -gt 0 ]]; do
    case "$1" in
        --timeout) TIMEOUT="$2"; shift 2 ;;
        --functions-only) FUNCTIONS_ONLY=1; shift ;;
        --heap-size) JAVA_HEAP_LIMIT="$2"; shift 2 ;;
        *)
            if [ -z "$BINARY" ]; then BINARY="$1"
            elif [ -z "$OUTPUT" ]; then OUTPUT="$1"
            fi
            shift ;;
    esac
done

[ -z "$BINARY" ] && { echo "Usage: bash ghidra-decompile.sh <binary> [output.txt] [--timeout SECONDS] [--functions-only] [--heap-size SIZE]"; exit 1; }
[ -f "$BINARY" ] || { echo "ERROR: Binary not found: $BINARY"; exit 1; }

BASENAME="$(basename "$BINARY")"
OUTPUT="${OUTPUT:-${BASENAME}_decompiled.txt}"

mkdir -p "$TMPDIR" "$HOME_DIR"

# ── Memory optimization environment ───────────────────────────────────────
export MALLOC_ARENA_MAX="$MALLOC_ARENA_MAX"
export JAVA_HOME
export PATH="$JAVA_HOME/bin:$SCRATCH/.harness/bin:$PATH"
export LD_LIBRARY_PATH="/tmp:/data/local/tmp/androidharness/com.androidharness.app/linux/lib:$SCRATCH/.harness/lib:$JAVA_HOME/lib:$JAVA_HOME/lib/server:$JAVA_HOME/lib/jli:/data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/ghidra/ghidra_11.0_DEV/Ghidra/Features/Decompiler/os/linux_arm_64:$SCRATCH/.harness/lib"
export HOME="$HOME_DIR"
export TMPDIR="$TMPDIR"
export FONTCONFIG_FILE="$FONTCONFIG"

# JVM options optimized for low-memory Android:
#   -Xmx: Max heap size (default 512m)
#   -Xms: Initial heap size (default 128m)
#   -XX:+UseSerialGC: Single-threaded GC, lower overhead on mobile
#   -Xverify:none: Skip bytecode verification (required for patched class)
export JAVA_TOOL_OPTIONS="-Duser.home=$HOME_DIR -Djava.io.tmpdir=$TMPDIR -Djava.awt.headless=true -Xmx${JAVA_HEAP_LIMIT} -Xms${JAVA_INITIAL_HEAP} -XX:+UseSerialGC -Xverify:none"
export _JAVA_OPTIONS=""

PROJECT_DIR="$TMPDIR/ghidra_proj"
rm -rf "$PROJECT_DIR"
mkdir -p "$PROJECT_DIR"

# ── Memory warning ────────────────────────────────────────────────────────
AVAILABLE_MEM=$(grep MemAvailable /proc/meminfo 2>/dev/null | awk '{print $2}')
if [ -n "$AVAILABLE_MEM" ] && [ "$AVAILABLE_MEM" -lt 1048576 ]; then
    echo "⚠️  WARNING: Available memory is less than 1GB. Ghidra may be slow or fail."
    echo "   Consider closing other apps before running decompilation."
fi

echo "Running Ghidra decompilation with JNI posix_spawn bypass..."

# ── Run Ghidra decompilation ──────────────────────────────────────────────
# Bypass analyzeHeadless wrapper — call launch.sh directly with correct args
# analyzeHeadless wrapper doesn't pass -Djava.library.path, causing
# System.loadLibrary("decompile_jni") to fail, breaking the decompiler.
GHIDRA_LOG="$TMPDIR/ghidra_analyze.log"
if timeout "$TIMEOUT" "$GHIDRA_DIR/support/launch.sh" \
    fg jdk Ghidra-Headless 2G \
    "-Djava.system.class.loader=ghidra.GhidraClassLoader -Dfile.encoding=UTF8 -Duser.country=US -Duser.language=en -Duser.variant= -Dsun.java2d.opengl=false -Dsun.java2d.pmoffscreen=false -Dsun.java2d.xrender=true -Dsun.java2d.uiScale=1 -Dawt.useSystemAAFontSettings=on -Djdk.tls.client.protocols=TLSv1.2,TLSv1.3 -Xshare:off -Djava.io.tmpdir=$TMPDIR -Duser.home=$HOME_DIR -Xverify:none -Djava.library.path=$GHIDRA_DIR/Ghidra/Features/Decompiler/os/linux_arm_64" \
    ghidra.app.util.headless.AnalyzeHeadless \
    "$PROJECT_DIR" \
    "ghidra_proj" \
    -import "$BINARY" \
    -noanalysis \
    -scriptPath "$SCRIPTS_DIR" \
    -postScript "ExportAllDecompiled.java" "$OUTPUT" \
    > "$GHIDRA_LOG" 2>&1; then
    if [ -f "$OUTPUT" ] && [ -s "$OUTPUT" ]; then
        FUNC_COUNT=$(grep -c "=====" "$OUTPUT" 2>/dev/null || echo "0")
        FILE_SIZE=$(du -h "$OUTPUT" | cut -f1)
        echo "Done: $FUNC_COUNT functions → $OUTPUT ($FILE_SIZE)"
    else
        echo "Ghidra decompilation failed. Output file: $OUTPUT"
        ls -la "$OUTPUT" 2>/dev/null || echo "Output file does not exist"
        echo "Ghidra log: $GHIDRA_LOG"
        exit 1
    fi
else
    echo "Ghidra timed out or failed. Trying rizin fallback..."
    if command -v rizin >/dev/null 2>&1; then
        echo "Running rizin decompilation..."
        export PATH="$JAVA_HOME/bin:$SCRATCH/.harness/bin:$PATH"
        export LD_LIBRARY_PATH="/tmp:/data/local/tmp/androidharness/com.androidharness.app/linux/lib:$SCRATCH/.harness/lib:$JAVA_HOME/lib:$JAVA_HOME/lib/server:$JAVA_HOME/lib/jli"
        if rizin -q -c "aaa; pd" "$BINARY" > "$OUTPUT" 2>&1; then
            if [ -f "$OUTPUT" ] && [ -s "$OUTPUT" ]; then
                echo "Rizin fallback succeeded."
            else
                echo "Rizin fallback also failed. Output file: $OUTPUT"
                exit 1
            fi
        else
            echo "Rizin fallback also failed."
            exit 1
        fi
    else
        echo "ERROR: Neither Ghidra nor rizin available for decompilation."
        exit 1
    fi
fi
