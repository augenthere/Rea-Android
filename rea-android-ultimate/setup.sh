#!/system/bin/sh
# REA Android V6 — one-shot setup (offline, no network, no pkg install)
# Usage: unzip Rea-Android-V6.zip && cd rea-android-ultimate && sh setup.sh
# (Use sh, not bash, because /bin/bash may not exist on Android.)
#
# NOTE: This delegates to scripts/setup.sh which has the full setup including Ghidra.

ROOT="$(cd "$(dirname "$0")" && pwd)"
SCRIPT_SETUP="$ROOT/../scripts/setup.sh"

if [ -f "$SCRIPT_SETUP" ]; then
    exec sh "$SCRIPT_SETUP" "$@"
else
    echo "ERROR: Could not find scripts/setup.sh"
    echo "  Make sure you unzipped Rea-Android-V6.zip correctly."
    exit 1
fi
