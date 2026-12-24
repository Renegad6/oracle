#!/usr/bin/env bash
set -euo pipefail

# oradata lives in the Codespace filesystem
ORADATA_DIR="${ORADATA_DIR:-${PWD}/oradata}"
mkdir -p "$ORADATA_DIR"
chmod 777 "$ORADATA_DIR"
echo "oradata ready at $ORADATA_DIR"