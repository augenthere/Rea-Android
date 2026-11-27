#!/usr/bin/env bash
# Binary diff: compare two binaries/APKs
# Usage: bash binary-diff.sh <file1> <file2> [output_dir]
set -euo pipefail

F1="$1"; F2="$2"
OUTDIR="${3:-./bindiff_output}"
mkdir -p "$OUTDIR"

echo "=== Binary Diff: $(basename "$F1") vs $(basename "$F2") ==="

# ── 1. Basic info ───────────────────────────────────────────────────────────
echo ""
echo "=== File info ==="
file "$F1" 2>/dev/null || true
file "$F2" 2>/dev/null || true
echo "Size 1: $(stat -c%s "$F1" 2>/dev/null || wc -c < "$F1") bytes"
echo "Size 2: $(stat -c%s "$F2" 2>/dev/null || wc -c < "$F2") bytes"

# ── 2. rizin diff ───────────────────────────────────────────────────────────
if command -v rizin >/dev/null 2>&1; then
    echo ""
    echo "=== rizin function diff ==="
    rizin -q -c "afl" "$F1" 2>/dev/null > "$OUTDIR/funcs1.txt" || true
    rizin -q -c "afl" "$F2" 2>/dev/null > "$OUTDIR/funcs2.txt" || true
    echo "Functions in 1: $(wc -l < "$OUTDIR/funcs1.txt")"
    echo "Functions in 2: $(wc -l < "$OUTDIR/funcs2.txt")"
    
    # Compare function lists
    if [ -s "$OUTDIR/funcs1.txt" ] && [ -s "$OUTDIR/funcs2.txt" ]; then
        echo ""
        echo "=== Added functions (in 2, not in 1) ==="
        comm -13 <(sort "$OUTDIR/funcs1.txt") <(sort "$OUTDIR/funcs2.txt") | head -20 || true
        echo ""
        echo "=== Removed functions (in 1, not in 2) ==="
        comm -23 <(sort "$OUTDIR/funcs1.txt") <(sort "$OUTDIR/funcs2.txt") | head -20 || true
    fi
    
    # rizin binary diff
    echo ""
    echo "=== rizin binary diff (first 50 lines) ==="
    rizin -q -c "radiff2 -C $F1 $F2" 2>/dev/null | head -50 || echo "  (radiff2 not available or failed)"
fi

# ── 3. Ghidra diff (if both are native binaries) ───────────────────────────
if file "$F1" 2>/dev/null | grep -qi "ELF\|Mach-O\|PE32"; then
    echo ""
    echo "=== Ghidra decompilation diff ==="
    bash /storage/emulated/0/Rea\ V5/ghidra-decompile.sh "$F1" "$OUTDIR/$(basename "$F1")_decompiled.txt" 2>/dev/null || true
    bash /storage/emulated/0/Rea\ V5/ghidra-decompile.sh "$F2" "$OUTDIR/$(basename "$F2")_decompiled.txt" 2>/dev/null || true
    if [ -f "$OUTDIR/$(basename "$F1")_decompiled.txt" ] && [ -f "$OUTDIR/$(basename "$F2")_decompiled.txt" ]; then
        python3 - "$OUTDIR/$(basename "$F1")_decompiled.txt" "$OUTDIR/$(basename "$F2")_decompiled.txt" <<'PY'
import sys, re
f1, f2 = sys.argv[1], sys.argv[2]
c1 = open(f1).read()
c2 = open(f2).read()
# Extract function names
funcs1 = set(re.findall(r'===== (\S+) @', c1))
funcs2 = set(re.findall(r'===== (\S+) @', c2))
print(f"Functions in 1: {len(funcs1)}")
print(f"Functions in 2: {len(funcs2)}")
print(f"Added: {len(funcs2 - funcs1)}")
print(f"Removed: {len(funcs1 - funcs2)}")
print(f"Common: {len(funcs1 & funcs2)}")
if funcs2 - funcs1:
    print("\nAdded functions:")
    for f in sorted(funcs2 - funcs1)[:20]:
        print(f"  + {f}")
if funcs1 - funcs2:
    print("\nRemoved functions:")
    for f in sorted(funcs1 - funcs2)[:20]:
        print(f"  - {f}")
PY
    fi
fi

# ── 4. APK diff (if both are APKs) ──────────────────────────────────────────
if file "$F1" 2>/dev/null | grep -qi "zip archive" && file "$F2" 2>/dev/null | grep -qi "zip archive"; then
    echo ""
    echo "=== APK comparison ==="
    # Compare manifests
    python3 - "$F1" "$F2" <<'PY'
import zipfile, sys
z1 = zipfile.ZipFile(sys.argv[1])
z2 = zipfile.ZipFile(sys.argv[2])
f1 = set(z1.namelist())
f2 = set(z2.namelist())
print(f"Files in 1: {len(f1)}, Files in 2: {len(f2)}")
print(f"Added: {len(f2 - f1)}, Removed: {len(f1 - f2)}, Common: {len(f1 & f2)}")
# Compare DEX files
for name in sorted(f1 & f2):
    if name.endswith('.dex'):
        s1 = z1.getinfo(name).file_size
        s2 = z2.getinfo(name).file_size
        if s1 != s2:
            print(f"  CHANGED: {name} ({s1} → {s2} bytes)")
PY
fi

echo ""
echo "=== Diff complete ==="
echo "Output: $OUTDIR/"
