#!/usr/bin/env bash
# Remote analysis bridge: send a file to a remote server for heavy analysis
# Usage: bash remote-analyze.sh <file> <remote_host> [remote_port]
# The remote server must accept POST /analyze with the file and return results.
# Set REMOTE_ANALYZE_URL env var to override the endpoint.
set -euo pipefail

FILE="$1"
HOST="${2:-}"
PORT="${3:-8080}"

[ -f "$FILE" ] || { echo "File not found: $FILE"; exit 1; }

URL="${REMOTE_ANALYZE_URL:-http://$HOST:$PORT/analyze}"
echo "Sending $FILE to $URL..."

# Use curl to POST the file
RESPONSE=$(curl -s -X POST -F "file=@$FILE" "$URL" 2>&1)
RC=$?

if [ $RC -ne 0 ]; then
    echo "ERROR: Failed to connect to remote server"
    echo "$RESPONSE"
    exit 1
fi

echo "Remote analysis complete."
echo "$RESPONSE" | python3 -m json.tool 2>/dev/null || echo "$RESPONSE"

# Save response
OUTFILE="${FILE}.remote_result.json"
echo "$RESPONSE" > "$OUTFILE"
echo "Saved: $OUTFILE"
