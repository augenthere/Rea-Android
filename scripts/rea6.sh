#!/usr/bin/env bash
# REA Android V6 — Unified launcher (standalone, no REA source changes)
# Usage: bash rea6.sh <command> [args]
# Chains REA + Ghidra + rizin + extras as needed
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WS="$ROOT/.."
REA="node $WS/rea-android-ultimate/rea-repo/scripts/rea.mjs"
EXTRAS="$WS/rea-android-ultimate/rea-repo/extras/scripts"
FISSION="$WS/rea-android-ultimate/rea-repo/scripts/fission.sh"

cmd="${1:-help}"; shift 2>/dev/null || true

case "$cmd" in
    analyze)
        # BLA detection (anti-BLA mode)
        TARGET="${1:-}"
        if [[ -f "$TARGET" ]]; then
            if bash "$EXTRAS/bla-detect.sh" "$TARGET" 2>/dev/null | grep -qi "BLA_CANARY\|BLA_BUDGET\|BLA_SEAL"; then
                echo "⚠️  BLA hardening detected — enabling anti-BLA mode"
                export REA_ANTI_BLA=1
            fi
        fi
        # Full multi-engine analysis
        bash "$ROOT/full-analysis.sh" "$@"
        ;;
    decompile-native)
        # Ghidra headless decompilation
        bash "$ROOT/ghidra-decompile.sh" "$@"
        ;;
    decompile)
        # Decompile native binary (Ghidra or Fission)
        TARGET="${1:-}"
        DECOMPILER="${2:-ghidra}"  # ghidra or fission
        if [[ "$DECOMPILER" == "fission" ]]; then
            $REA fission-decomp "$TARGET" 2>/dev/null || true
        else
            bash "$ROOT/ghidra-decompile.sh" "$TARGET" 2>/dev/null || true
        fi
        ;;
    identify)
        # REA identify + aapt2
        $REA inspect-android-package "$@" --format json 2>/dev/null | python3 -c "
import sys,json
d=json.load(sys.stdin)
raw=d.get('raw_result',{})
loaded=raw.get('loaded',{})
print('classes:', loaded.get('class_count'))
print('resources:', loaded.get('resource_count'))
for c in raw.get('calls',[]):
    if c['operation']=='get_app_info':
        info=__import__('json').loads(c['response']['content'][0]['text'])
        print('package:', info.get('package'))
        print('version:', info.get('version_name'))
        print('minSdk:', info.get('min_sdk'), 'targetSdk:', info.get('target_sdk'))
" 2>/dev/null || aapt2 dump badging "$1" 2>/dev/null | head -5
        ;;
    fission-available)
        source /data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/rea-env.sh 2>/dev/null || true
        export FISSION_HOME="/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android"
        export FISSION_RESOURCE_ROOT="$FISSION_HOME/share/fission"
        "$FISSION_HOME/bin/fission_cli" --resource-root "$FISSION_RESOURCE_ROOT" info /system/lib64/libc.so 2>/dev/null && echo "Fission installed" || echo "Fission not installed"
        ;;
    fission-info)
        source /data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/rea-env.sh 2>/dev/null || true
        export FISSION_HOME="/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android"
        export FISSION_RESOURCE_ROOT="$FISSION_HOME/share/fission"
        "$FISSION_HOME/bin/fission_cli" --resource-root "$FISSION_RESOURCE_ROOT" info /system/lib64/libc.so 2>/dev/null || true
        ;;
    fission-decomp)
        # Usage: rea6.sh fission-decomp <binary> [--addr <ADDR>] [--timeout <MS>]
        TARGET="${1:-}"
        shift
        ARGS=("$@")
        source /data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/rea-env.sh 2>/dev/null || true
        export FISSION_HOME="/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android"
        export FISSION_RESOURCE_ROOT="$FISSION_HOME/share/fission"
        "$FISSION_HOME/bin/fission_cli" --resource-root "$FISSION_RESOURCE_ROOT" decomp "$TARGET" "${ARGS[@]}" 2>&1 || true
        ;;
    fission-decomp-all)
        shift
        TARGET="${1:-}"
        shift
        ARGS=("$@")
        source /data/local/tmp/androidharness/com.androidharness.app/linux/tmp/rea_port/rea-env.sh 2>/dev/null || true
        export FISSION_HOME="/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android"
        export FISSION_RESOURCE_ROOT="$FISSION_HOME/share/fission"
        "$FISSION_HOME/bin/fission_cli" --resource-root "$FISSION_RESOURCE_ROOT" decomp "$TARGET" "${ARGS[@]}" --all 2>&1 || true
        ;;
    fission-choose)
        echo "Fission vs Ghidra comparison:"
        echo "  Ghidra: Mature, Java-based, full GUI, all architectures"
        echo "  Fission: Native Rust, CLI-first, JSON output, MCP-native"
        echo "Running fission-decomp on libc.so as demo..."
        $FISSION decomp /system/lib64/libc.so --addr 0x58040 2>/dev/null | head -30 || true
        ;;
    scan)
        # Security scan
        python3 "$EXTRAS/lib-detect.py" "$1" 2>/dev/null
        python3 "$EXTRAS/secret-scan.py" "$1" 2>/dev/null
        python3 "$EXTRAS/manifest-check.py" "$1" 2>/dev/null
        ;;
    clean)
        bash "$ROOT/rea-clean.sh" "$@"
        ;;
    cache)
        python3 "$ROOT/analysis-cache.py" "$@"
        ;;
    ghidra)
        bash "$ROOT/ghidra-decompile.sh" "$@"
        ;;
    native-analyze)
        bash "$ROOT/native-analysis.sh" "$@"
        ;;
    report)
        python3 "$ROOT/evidence-report.py" "$@"
        ;;
    triage)
        python3 "$ROOT/triage.py" "$@"
        ;;
    crypto)
        python3 "$ROOT/crypto-extract.py" "$@"
        ;;
    jni-bridge)
        python3 "$ROOT/jni-bridge.py" "$@"
        ;;
    diff)
        bash "$ROOT/binary-diff.sh" "$@"
        ;;
    vuln-scan)
        python3 "$ROOT/vuln-scan.py" "$@"
        ;;
    callgraph)
        python3 "$ROOT/callgraph.py" "$@"
        ;;
    symbol-recovery)
        python3 "$ROOT/symbol-recovery.py" "$@"
        ;;
    tui)
        python3 "$ROOT/rea-tui.py" "$@"
        ;;
    plugins)
        python3 "$ROOT/plugin-runner.py" "$@"
        ;;
    remote)
        bash "$ROOT/remote-analyze.sh" "$@"
        ;;
    batch)
        bash "$ROOT/batch-analyze.sh" "$@"
        ;;
    anti-bla)
        # Full anti-BLA countermeasure pipeline
        TARGET="${1:-}"
        OUTDIR="${2:-./bla_countermeasure}"
        mkdir -p "$OUTDIR"
        echo "=== B-Bla Countermeasure Pipeline ==="
        echo "Target: $TARGET"
        echo ""
        echo "[1/4] Detecting BLA signatures..."
        python3 "$EXTRAS/bla-detect.sh" "$TARGET" 2>/dev/null || true
        echo ""
        echo "[2/4] Raising budgets..."
        bash "$EXTRAS/bla-budget.sh" "0.9" 2>/dev/null || true
        echo ""
        echo "[3/4] Stripping canaries..."
        bash "$EXTRAS/bla-decanary.sh" "$TARGET" "$OUTDIR/cleaned.txt" 2>/dev/null || true
        echo ""
        echo "[4/4] Neutralizing seals..."
        bash "$EXTRAS/bla-unseal.sh" "$TARGET" 2>/dev/null || true
        echo ""
        echo "=== Anti-BLA complete. Results: $OUTDIR ==="
        ;;
    help|--help|-h)
        echo "REA Android V6 — Unified launcher"
        echo ""
        echo "Commands:"
        echo "  analyze <apk|binary> [outdir]  Full multi-engine analysis (REA + Ghidra + rizin)"
        echo "  decompile <binary> [ghidra|fission]  Decompile native binary (Ghidra or Fission)"
        echo "  identify <apk>                 Quick APK identification"
        echo "  scan <apk>                     Security scan (libs, secrets, manifest)"
        echo "  clean [--all|--scratch|--logs]  Cleanup temp files"
        echo "  cache <check|store|get|list|clean|stats>  Analysis cache management"
        echo "  ghidra <binary> [output]       Ghidra decompilation"
        echo "  fission-available             Check if Fission decompiler is available"
        echo "  fission-info                   Show decompiler options (Ghidra vs Fission)"
        echo "  fission-decomp <binary>       Decompile using Fission"
        echo "  fission-decomp-all <binary>   Decompile all functions using Fission"
        echo "  fission-choose <binary>       Interactive decompiler selection (Ghidra vs Fission)"
        echo "  native-analyze <binary|apk>    Native analysis pipeline (Ghidra + rizin)"
        echo "  triage <apk|binary> [outdir]   Automated triage with prioritized findings"
        echo "  crypto <decompiled.txt>        Extract crypto/secrets from native code"
        echo "  jni-bridge <apk> [output]      Reconstruct JNI bridge (Java↔native map)"
        echo "  vuln-scan <file_or_dir>        Vulnerability pattern scanner"
        echo "  callgraph <decompiled.txt>     Interactive HTML call graph"
        echo "  diff <file1> <file2>           Binary/APK diff analysis"
        echo "  batch <dir> [outdir]           Batch analyze multiple targets"
        echo "  anti-bla <file> [outdir]      Full anti-BLA countermeasure pipeline"
        echo "  report <output_dir> [--title]   Generate HTML evidence report"
        echo "  symbol-recovery <decompiled.txt>  Recover function names from stripped binaries"
        echo "  tui [analysis_dir]              Interactive terminal UI for browsing results"
        echo "  plugins <name> <target>         Run a community plugin"
        echo "  remote <file> <host> [port]     Remote analysis bridge"
        echo ""
        echo "Standalone tools:"
        echo "  bash ghidra-decompile.sh <binary>   Ghidra wrapper"
        echo "  bash rea-clean.sh --list            Show cleanable items"
        echo "  bash bin/full-analysis.sh <target>   Full analysis pipeline"
        echo ""
        echo "REA v5 commands: node rea-android-ultimate/rea-repo/scripts/rea.mjs <cmd>"
        ;;
    *)
        echo "Unknown command: $cmd. Run 'bash rea6.sh help' for usage."
        exit 1
        ;;
esac
