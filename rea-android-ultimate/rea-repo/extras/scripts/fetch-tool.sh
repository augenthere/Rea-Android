#!/usr/bin/env bash
# Download an optional tool on first use (requires network)
set -euo pipefail
if [ "$#" -lt 2 ]; then echo "Usage: $0 <name> <url> [dest]"; exit 1; fi
NAME="$1"; URL="$2"; DEST="${3:-$HOME/.rea_tools/$NAME}"
mkdir -p "$(dirname "$DEST")"
if [ -f "$DEST" ]; then echo "$NAME already present at $DEST"; exit 0; fi
echo "Downloading $NAME from $URL..."
curl -L -o "$DEST" "$URL"
chmod +x "$DEST" 2>/dev/null || true
echo "Installed: $DEST"
