#!/usr/bin/env bash
# REA Cleanup Tool — removes temporary/accumulated files, keeps toolchain intact
# Usage: bash rea-clean.sh [--list|--scratch|--logs|--ghidra-cache|--all] [--dry-run] [--yes]
#
# SAFETY: Deletion requires --yes flag. Without it, only shows what would be deleted.
#         Use --dry-run for explicit preview.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$ROOT/.."
SCRATCH="/data/local/tmp/androidharness-scratch"
DRY_RUN=0
AUTO_YES=0

log() { echo -e "\033[0;32m$*\033[0m"; }
warn() { echo -e "\033[0;33m$*\033[0m"; }
err() { echo -e "\033[0;31m$*\033[0m" >&2; }

size_of() { du -sh "$1" 2>/dev/null | cut -f1 || echo "0"; }

safe_rm() {
    [ -e "$1" ] || return 0
    local sz; sz=$(size_of "$1")
    if [ "$DRY_RUN" -eq 1 ] || [ "$AUTO_YES" -ne 1 ]; then
        echo "  [dry-run] would remove: $1 ($sz)"
    else
        rm -rf "$1" 2>/dev/null && echo "  removed: $1 ($sz)" || warn "  failed: $1"
    fi
}

list_cleanable() {
    echo "=== REA Cleanup — Cleanable items ==="
    echo ""
    echo "Scratch temp (in /data/local/tmp/androidharness-scratch/):"
    for d in "$SCRATCH"/*; do
        [ -e "$d" ] || continue
        base=$(basename "$d")
        case "$base" in
            rea_port|ghidra|rish|rish_shizuku.dex) echo "  KEEP: $base ($(size_of "$d"))" ;;
            *) echo "  CLEAN: $base ($(size_of "$d"))" ;;
        esac
    done
    echo ""
    echo "Workspace build artifacts:"
    for d in "$WS/port/work" "$WS/port/out" "$WS/port/idx"; do
        [ -e "$d" ] && echo "  CLEAN: $d ($(size_of "$d"))"
    done
    echo ""
    echo "Background logs:"
    local bg_count=0
    for f in "$WS"/.harness/bg/*.log; do [ -f "$f" ] && bg_count=$((bg_count+1)); done
    [ "$bg_count" -gt 0 ] && echo "  CLEAN: $bg_count log files ($(size_of "$WS/.harness/bg"))"
    echo ""
    echo "Analysis output:"
    for f in "$WS"/decompiled_*.txt "$WS"/inspect.json "$WS"/arch.mmd; do
        [ -f "$f" ] && echo "  CLEAN: $(basename "$f") ($(size_of "$f"))"
    done
    echo ""
    echo "Ghidra cache:"
    for d in "$SCRATCH/ghidra/tmp" "$SCRATCH/ghidra/home/.ghidra/.ghidra_11.0_DEV/fscache"; do
        [ -e "$d" ] && echo "  CLEAN: $d ($(size_of "$d"))"
    done
    echo ""
    echo "Protected (never cleaned): rea_port/, ghidra/, rish, rea-android-ultimate/, port/patches/, port/tools/, port/keys/"
    echo ""
    echo "NOTE: Deletion requires --yes flag (or use --dry-run for preview)."
}

clean_scratch() {
    echo "Cleaning scratch temp (keeping rea_port, ghidra, rish)..."
    for d in "$SCRATCH"/*; do
        [ -e "$d" ] || continue
        base=$(basename "$d")
        case "$base" in
            rea_port|ghidra|rish|rish_shizuku.dex) ;;
            *) safe_rm "$d" ;;
        esac
    done
}

clean_logs() {
    echo "Cleaning background logs..."
    for f in "$WS"/.harness/bg/*.log "$WS"/.harness/bg/*.exit; do
        [ -f "$f" ] && safe_rm "$f"
    done
    echo "Cleaning analysis output..."
    for f in "$WS"/decompiled_*.txt "$WS"/inspect.json "$WS"/arch.mmd; do
        [ -f "$f" ] && safe_rm "$f"
    done
}

clean_builds() {
    echo "Cleaning build artifacts..."
    safe_rm "$WS/port/work"
    safe_rm "$WS/port/out"
    safe_rm "$WS/port/idx"
}

clean_ghidra_cache() {
    echo "Cleaning Ghidra cache..."
    safe_rm "$SCRATCH/ghidra/tmp"
    safe_rm "$SCRATCH/ghidra/home/.ghidra/.ghidra_11.0_DEV/fscache"
}

# Parse args
ACTION="list"
for arg in "$@"; do
    case "$arg" in
        --list)         ACTION="list" ;;
        --scratch)      ACTION="scratch" ;;
        --logs)         ACTION="logs" ;;
        --builds)       ACTION="builds" ;;
        --ghidra-cache) ACTION="ghidra-cache" ;;
        --all)          ACTION="all" ;;
        --dry-run)      DRY_RUN=1 ;;
        --yes)          AUTO_YES=1 ;;
        -h|--help)      ACTION="help" ;;
    esac
done

case "$ACTION" in
    help)
        echo "REA Cleanup Tool"
        echo ""
        echo "Usage: bash rea-clean.sh [options]"
        echo ""
        echo "Options:"
        echo "  --list          Show cleanable items with sizes"
        echo "  --scratch       Clean scratch temp (keep rea_port + ghidra)"
        echo "  --logs          Clean bg logs + analysis output"
        echo "  --builds        Clean build artifacts (port/work, port/out)"
        echo "  --ghidra-cache  Clean Ghidra temp/cache"
        echo "  --all           Clean everything safe"
        echo "  --dry-run       Preview without deleting (default if no --yes)"
        echo "  --yes           Confirm deletion (required for actual deletion)"
        echo "  -h, --help      Show this help"
        echo ""
        echo "SAFETY: Without --yes, only shows what would be deleted (dry-run)."
        ;;
    list) list_cleanable ;;
    scratch)
        clean_scratch
        ;;
    logs)
        clean_logs
        ;;
    builds)
        clean_builds
        ;;
    ghidra-cache)
        clean_ghidra_cache
        ;;
    all)
        clean_scratch
        clean_logs
        clean_builds
        clean_ghidra_cache
        echo "Cleanup complete."
        ;;
esac
