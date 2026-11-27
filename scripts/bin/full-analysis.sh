#!/usr/bin/env bash
# Full analysis pipeline: REA + Ghidra + extras
# Usage: bash bin/full-analysis.sh <apk_or_binary>
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$ROOT/.."

TARGET="$1"
[ -f "$TARGET" ] || { echo "File not found: $TARGET"; exit 1; }

echo "=== 1. Identify ==="
bash "$WS/scripts/rea6.sh" identify "$TARGET" 2>/dev/null || true

echo ""
echo "=== 2. Analyze ==="
bash "$WS/scripts/rea6.sh" analyze "$TARGET" 2>/dev/null || true

echo ""
echo "=== 3. Ghidra decompile (if native binary) ==="
if file "$TARGET" 2>/dev/null | grep -qi "ELF\|shared object\|executable"; then
    bash "$WS/scripts/ghidra-decompile.sh" "$TARGET" 2>/dev/null || true
else
    echo "  Not a native binary — skipping Ghidra"
fi

echo ""
echo "=== Done ==="
