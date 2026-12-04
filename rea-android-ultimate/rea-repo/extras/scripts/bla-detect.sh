#!/usr/bin/env bash
# BLA detection shell wrapper.
set -euo pipefail

usage() {
  cat <<'EOF'
Usage: bla-detect.sh <file> [--sidecars file1,file2]
EOF
}

if [[ $# -lt 1 ]]; then
  usage
  exit 2
fi

TARGET="$1"
shift
SIDECARS=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --sidecars)
      SIDECARS="${2:-}"
      shift 2
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 2
      ;;
  esac
done

if [[ ! -f "$TARGET" ]]; then
  echo "ERROR: target file not found: $TARGET" >&2
  exit 1
fi

echo "[bla-detect] scanning: $TARGET"
grep -nE 'BLA_CANARY|__BLA_CANARY__|sourceMappingURL|BLA[_-]?BUDGET|BLA[_-]?SEAL|PROTECTED_CANARY|canary_' "$TARGET" || true
# Also scan inside the APK for bla-shield assets
if file "$TARGET" 2>/dev/null | grep -qi "zip archive"; then
  unzip -l "$TARGET" 2>/dev/null | grep -i "bla-shield" && echo "[bla-detect] BLA shield assets found inside APK" || true
fi
if [[ -n "$SIDECARS" ]]; then
  echo "[bla-detect] sidecars: $SIDECARS"
fi
echo "[bla-detect] done"
