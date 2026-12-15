#!/usr/bin/env bash
# Runs a command with a hard RAM cap (default 6G) so a runaway job is killed
# by the kernel instead of freezing the machine. Usage: scripts/capped.sh [6G] cmd...
set -euo pipefail
limit=6G
if [[ "${1:-}" =~ ^[0-9]+[GM]$ ]]; then
    limit=$1
    shift
fi
exec systemd-run --user --scope --quiet -p MemoryMax="$limit" -p MemorySwapMax=0 "$@"
