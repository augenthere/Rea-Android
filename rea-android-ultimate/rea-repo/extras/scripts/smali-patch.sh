#!/usr/bin/env bash
# Smali patch helper: apply sed-like replacements to a decoded APK smali tree, then rebuild+sign+install
# Usage: smali-patch.sh <decoded_dir> <patch_file> <output_apk>
set -euo pipefail
if [ "$#" -lt 3 ]; then echo "Usage: $0 <decoded_dir> <patch_file> <output_apk> [--dry-run]"; exit 1; fi
DRY=0
if [ "${4:-}" = "--dry-run" ]; then DRY=1; fi
DEC="$1"; PATCH="$2"; OUT="$3"
if [ "$DRY" -eq 1 ]; then echo "[DRY RUN] Would apply $PATCH to $DEC"; echo "[DRY RUN] Would rebuild, sign, install"; exit 0; fi
echo "[1/4] Applying patch $PATCH to $DEC"
while IFS= read -r line; do
  [ -z "$line" ] && continue
  file="${line%%::*}"; expr="${line#*::}"
  target="$DEC/$file"
  if [ -f "$target" ]; then
    python3 - "$target" "$expr" <<'PY'
import sys,re
p,expr=sys.argv[1],sys.argv[2]
old,new=expr.split('=>',1)
s=open(p).read()
s=s.replace(old,new)
open(p,'w').write(s)
PY
  fi
done < "$PATCH"
echo "[2/4] Rebuilding APK"
rea-rebuild-full "$DEC" >/tmp/rebuild.log 2>&1 || { cat /tmp/rebuild.log; exit 1; }
BUILT=$(ls -t "$DEC"/../unsigned*.apk "$DEC"/dist/*.apk 2>/dev/null | head -1)
echo "[3/4] Signing"
apksigner sign --ks "${KEYSTORE:-$HOME/.android/debug.keystore}" --ks-pass pass:android --out "$OUT" "$BUILT"
echo "[4/4] Installing"
adb install -r "$OUT"
echo "Done: $OUT"
