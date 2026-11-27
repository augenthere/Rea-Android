#!/usr/bin/env bash
# Batch analysis: analyze multiple APKs/binaries in parallel
# Usage: bash batch-analyze.sh <directory> [output_dir] [--jobs N]
set -euo pipefail

INDIR="$1"
OUTDIR="${2:-./batch_output}"
JOBS="${3:-2}"
mkdir -p "$OUTDIR"

# Collect targets
TARGETS=()
while IFS= read -r -d '' f; do
    TARGETS+=("$f")
done < <(find "$INDIR" -type f \( -name "*.apk" -o -name "*.so" -o -name "*.bin" -o -name "*.elf" \) -print0 2>/dev/null)

echo "=== Batch Analysis: ${#TARGETS[@]} targets, $JOBS parallel jobs ==="
echo ""

# Process function
analyze_one() {
    local target="$1"
    local outdir="$2"
    local name=$(basename "$target")
    local safe_name=$(echo "$name" | tr ' /' '__')
    local tdir="$outdir/$safe_name"
    mkdir -p "$tdir"
    
    echo "[$(date +%H:%M:%S)] Starting: $name"
    
    # Run triage
    python3 /storage/emulated/0/Rea\ V5/triage.py "$target" "$tdir" >/dev/null 2>&1 || true
    
    # Run Ghidra if native binary
    if file "$target" 2>/dev/null | grep -qi "ELF\|shared object\|executable"; then
        bash /storage/emulated/0/Rea\ V5/ghidra-decompile.sh "$target" "$tdir/${name}_decompiled.txt" 2>/dev/null || true
    fi
    
    # Run crypto extract if decompiled
    if [ -f "$tdir/${name}_decompiled.txt" ]; then
        python3 /storage/emulated/0/Rea\ V5/crypto-extract.py "$tdir/${name}_decompiled.txt" "$tdir/crypto.json" 2>/dev/null || true
    fi
    
    echo "[$(date +%H:%M:%S)] Done: $name"
}

export -f analyze_one
export OUTDIR

# Run in parallel using background jobs
RUNNING=0
for target in "${TARGETS[@]}"; do
    if [ "$RUNNING" -ge "$JOBS" ]; then
        wait -n 2>/dev/null || true
        RUNNING=$((RUNNING - 1))
    fi
    analyze_one "$target" "$OUTDIR" &
    RUNNING=$((RUNNING + 1))
done
wait

echo ""
echo "=== Batch complete ==="
echo "Results: $OUTDIR/"
echo "Targets analyzed: ${#TARGETS[@]}"
# Summary
python3 - "$OUTDIR" <<'PY'
import json, os, sys, glob
outdir = sys.argv[1]
total_findings = 0
total_critical = 0
for d in os.listdir(outdir):
    rp = os.path.join(outdir, d, 'triage_report.json')
    if os.path.exists(rp):
        data = json.load(open(rp))
        s = data.get('summary', {})
        total_findings += s.get('total', 0)
        total_critical += s.get('critical', 0)
print(f"Total findings: {total_findings}")
print(f"Critical: {total_critical}")
PY
