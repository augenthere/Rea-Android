#!/usr/bin/env bash
# RAM optimization script for REA Android V6
# Run this before Ghidra/native analysis to free up memory
# Usage: bash ram-optimize.sh [--aggressive]
#
# What this does:
#   1. Sets JVM heap limits for Ghidra (default 512m)
#   2. Sets MALLOC_ARENA_MAX=1 to reduce glibc fragmentation
#   3. Drops page cache if permission allows
#   4. Sets swappiness lower to reduce swap pressure
#   5. Provides memory usage report before/after
#
# Note: Some operations require root/shizuku. Run with shizuku for best results.

set -euo pipefail

SCRATCH="/data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port"
JAVA_HOME="$SCRATCH/.harness/lib/jvm/java-17-openjdk"

# ── Configuration ─────────────────────────────────────────────────────────
JAVA_HEAP_LIMIT="${JAVA_HEAP_LIMIT:-512m}"
JAVA_INITIAL_HEAP="${JAVA_INITIAL_HEAP:-128m}"
AGGRESSIVE="${1:-}"

echo "╔════════════════════════════════════════════════════════════════════════╗"
echo "║  REA Android V6 - RAM Optimization                                    ║"
echo "╚════════════════════════════════════════════════════════════════════════╝"
echo ""

# ── Memory before ─────────────────────────────────────────────────────────
echo "📊 Memory BEFORE optimization:"
free -h 2>/dev/null || cat /proc/meminfo | head -5
echo ""

# ── Set environment variables for current session ─────────────────────────
export MALLOC_ARENA_MAX=1
export JAVA_HEAP_LIMIT="$JAVA_HEAP_LIMIT"
export JAVA_INITIAL_HEAP="$JAVA_INITIAL_HEAP"
export JAVA_GC_MODE="serial"

echo "✓ Set MALLOC_ARENA_MAX=1 (reduced glibc fragmentation)"
echo "✓ Set JAVA_HEAP_LIMIT=$JAVA_HEAP_LIMIT (JVM heap cap)"
echo "✓ Set JAVA_INITIAL_HEAP=$JAVA_INITIAL_HEAP (initial JVM heap)"
echo "✓ Set JAVA_GC_MODE=serial (lower-overhead garbage collector)"
echo ""

# ── Drop caches if possible ───────────────────────────────────────────────
if [ -w /proc/sys/vm/drop_caches ] 2>/dev/null; then
    echo 3 > /proc/sys/vm/drop_caches 2>/dev/null && echo "✓ Dropped page cache, dentries, and inodes"
else
    echo "⚠️  Cannot drop caches (no write permission to /proc/sys/vm/drop_caches)"
    echo "   Run with shizuku/root for cache dropping"
fi

# ── Adjust swappiness if possible ─────────────────────────────────────────
if [ -w /proc/sys/vm/swappiness ] 2>/dev/null; then
    echo 30 > /proc/sys/vm/swappiness 2>/dev/null && echo "✓ Set swappiness to 30 (reduced swap pressure)"
else
    echo "⚠️  Cannot adjust swappiness (no write permission)"
fi

# ── Adjust vfs_cache_pressure if possible ─────────────────────────────────
if [ -w /proc/sys/vm/vfs_cache_pressure ] 2>/dev/null; then
    echo 100 > /proc/sys/vm/vfs_cache_pressure 2>/dev/null && echo "✓ Set vfs_cache_pressure to 100 (retain inode/dentry cache less)"
else
    echo "⚠️  Cannot adjust vfs_cache_pressure (no write permission)"
fi

# ── Aggressive mode: kill unnecessary processes ───────────────────────────
if [ "$AGGRESSIVE" = "--aggressive" ] || [ "$AGGRESSIVE" = "-a" ]; then
    echo ""
    echo "🔥 Aggressive mode: Killing non-essential processes..."
    echo "   (Only processes owned by current user can be killed)"
    # Note: Can't kill other users' processes without root
    echo "   Skipped - Android restricts process killing without root"
fi

# ── Memory after ──────────────────────────────────────────────────────────
echo ""
echo "📊 Memory AFTER optimization:"
free -h 2>/dev/null || cat /proc/meminfo | head -5
echo ""

# ── Recommendations ───────────────────────────────────────────────────────
echo "💡 Recommendations for Ghidra on Android:"
echo "   1. Close other apps before running Ghidra (YouTube, Discord, etc.)"
echo "   2. Use --heap-size 256m for small binaries"
echo "   3. Use --heap-size 512m for medium binaries"
echo "   4. Use --heap-size 1g only on devices with 8GB+ RAM"
echo "   5. Run 'bash scripts/ram-optimize.sh' before each Ghidra session"
echo ""
echo "✓ RAM optimization complete"
