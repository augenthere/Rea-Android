#!/usr/bin/env bash
# Fission wrapper for REA Android - handles environment setup automatically

set -euo pipefail

FISSION_HOME="/data/local/tmp/androidharness-scratch/fission/fission-aarch64-linux-android"
FISSION_RESOURCE_ROOT="$FISSION_HOME/share/fission"

if [[ ! -f "$FISSION_HOME/bin/fission_cli" ]]; then
    echo "ERROR: Fission not found at $FISSION_HOME" >&2
    exit 1
fi

export FISSION_HOME
export FISSION_RESOURCE_ROOT

exec "$FISSION_HOME/bin/fission_cli" --resource-root "$FISSION_RESOURCE_ROOT" "$@"
