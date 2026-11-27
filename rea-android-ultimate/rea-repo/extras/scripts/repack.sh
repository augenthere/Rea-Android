#!/usr/bin/env bash
# Full APK repackaging pipeline: rebuild + align + sign + install
set -euo pipefail
if [ "$#" -lt 2 ]; then
  echo "Usage: $0 <decoded_dir> <output_apk> [--patch-dir <dir>] [--keystore <ks>] [--install]"
  exit 1
fi
DEC="$1"; OUT="$2"; shift 2
PATCHDIR=""; KS=; DRY=0; KS="${KEYSTORE:-$HOME/.android/debug.keystore}"; INSTALL=0
while [ "$#" -gt 0 ]; do
  case "$1" in
    --patch-dir) PATCHDIR="$2"; shift 2;;
    --keystore) KS="$2"; shift 2;;
    --install) INSTALL=1; shift;;
  --dry-run) DRY=1; shift;;
    *) echo "Unknown arg: $1"; exit 1;;
  esac
done

# Apply patches if provided
if [ -n "$PATCHDIR" ] && [ -d "$PATCHDIR" ]; then
  echo "[1/5] Applying patches from $PATCHDIR"
  cp -r "$PATCHDIR"/* "$DEC/" 2>/dev/null || true
fi

if [ "${DRY:-0}" -eq 1 ]; then echo "[DRY RUN] Would rebuild, align, sign, install"; exit 0; fi
echo "[2/5] Rebuilding APK"
rea-rebuild-full "$DEC" >/tmp/rebuild.log 2>&1 || { cat /tmp/rebuild.log; exit 1; }
BUILT=$(ls -t "$DEC"/../unsigned*.apk "$DEC"/dist/*.apk 2>/dev/null | head -1)
[ -z "$BUILT" ] && { echo "Build failed: no output APK"; exit 1; }

echo "[3/5] Aligning"
if command -v zipalign >/dev/null 2>&1; then
  zipalign -p 4 "$BUILT" "${OUT}.aligned" 2>/dev/null && BUILT="${OUT}.aligned"
else
  echo "zipalign not found; skipping"
fi

echo "[4/5] Signing"
apksigner sign --ks "$KS" --ks-pass pass:android --out "$OUT" "$BUILT"

echo "[5/5] Done: $OUT"
if [ "$INSTALL" -eq 1 ]; then
  adb install -r "$OUT"
fi
